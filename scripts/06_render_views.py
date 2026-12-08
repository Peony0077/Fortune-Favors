"""Render orthographic preview views of a model with an ID map (or just AO).

    blender -b --python scripts/06_render_views.py -- MODEL OUT_PREFIX [MAP.png] [--views front,left,...]

Shading = ID colour x AO x a facing term from the normal map, emission only,
so the colours in the render stay close to the key and the forms still read.
Saves one PNG per view and a contact sheet OUT_PREFIX_sheet.png.
"""
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import deliver_dir, script_args, work_dir  # noqa: E402

args = script_args()
model, prefix = args[0], Path(args[1])
map_path = args[2] if len(args) > 2 and not args[2].startswith("--") else None
views = ["front", "three_quarter", "left", "back", "below", "top", "mouth_chin"]
if "--views" in args:
    views = args[args.index("--views") + 1].split(",")
res = 800
if "--res" in args:
    res = int(args[args.index("--res") + 1])

dd = deliver_dir(model)
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
bpy.ops.wm.obj_import(filepath=str(dd / f"{model}.obj"), forward_axis="NEGATIVE_Z", up_axis="Y")
ob = bpy.context.selected_objects[0]
for p in ob.data.polygons:
    p.use_smooth = True

mat = bpy.data.materials.new("preview")
ob.data.materials.clear()
ob.data.materials.append(mat)
nt = mat.node_tree
for n in list(nt.nodes):
    nt.nodes.remove(n)
N, L = nt.nodes, nt.links
out = N.new("ShaderNodeOutputMaterial")
emit = N.new("ShaderNodeEmission")
L.new(emit.outputs[0], out.inputs["Surface"])


def img_node(path, noncolor=False, closest=False):
    t = N.new("ShaderNodeTexImage")
    t.image = bpy.data.images.load(str(path))
    if noncolor:
        t.image.colorspace_settings.name = "Non-Color"
    t.interpolation = "Closest" if closest else "Linear"
    return t


ao = img_node(dd / f"{model}_ao.png")
nrm_t = img_node(dd / f"{model}_normal.png", noncolor=True)
nmap = N.new("ShaderNodeNormalMap")
L.new(nrm_t.outputs[0], nmap.inputs["Color"])
lw = N.new("ShaderNodeLayerWeight")
lw.inputs["Blend"].default_value = 0.35
L.new(nmap.outputs[0], lw.inputs["Normal"])
# shade = (0.45 + 0.55*AO) * (1 - 0.45*facing)
m1 = N.new("ShaderNodeMath"); m1.operation = "MULTIPLY_ADD"
m1.inputs[1].default_value = 0.55; m1.inputs[2].default_value = 0.45
L.new(ao.outputs[0], m1.inputs[0])
m2 = N.new("ShaderNodeMath"); m2.operation = "MULTIPLY_ADD"
m2.inputs[1].default_value = -0.45; m2.inputs[2].default_value = 1.0
L.new(lw.outputs["Facing"], m2.inputs[0])
shade = N.new("ShaderNodeMath"); shade.operation = "MULTIPLY"
L.new(m1.outputs[0], shade.inputs[0]); L.new(m2.outputs[0], shade.inputs[1])
mix = N.new("ShaderNodeMix"); mix.data_type = "RGBA"; mix.blend_type = "MULTIPLY"
mix.inputs["Factor"].default_value = 1.0
if map_path:
    idt = img_node(map_path, closest=True)
    L.new(idt.outputs[0], mix.inputs["A"])
else:
    mix.inputs["A"].default_value = (0.8, 0.8, 0.8, 1)
L.new(shade.outputs[0], mix.inputs["B"])
L.new(mix.outputs["Result"], emit.inputs["Color"])

scene.render.engine = "CYCLES"
scene.cycles.device = "CPU"
scene.cycles.samples = 8
scene.cycles.use_denoising = False
scene.view_settings.view_transform = "Standard"
scene.render.resolution_x = scene.render.resolution_y = res
scene.render.film_transparent = False
scene.world = bpy.data.worlds.new("w")
scene.world.color = (0.18, 0.18, 0.18)

# bounds in Blender space (Z up, subject faces -Y)
co = np.empty(len(ob.data.vertices) * 3)
ob.data.vertices.foreach_get("co", co)
co = co.reshape(-1, 3) @ np.array(ob.matrix_world)[:3, :3].T + np.array(ob.matrix_world)[:3, 3]
lo, hi = co.min(0), co.max(0)
c = Vector((lo + hi) / 2)
ext = float((hi - lo).max()) * 1.08

# mouth/chin focus: centre of the lip/chin source parts (trial area)
from common import read_obj, work_dir  # noqa: E402
focus = []
for sid in ("orb_oris", "mentalis", "dli", "dao", "upper_teeth", "lower_teeth"):
    p = work_dir(model) / "parts" / f"{sid}.obj"
    if p.exists():
        focus.append(read_obj(p)[0])
    if sid == "dao" and focus:
        break  # soft-tissue parts found: ignore the teeth
fv = np.concatenate(focus)
fc = (fv.min(0) + fv.max(0)) / 2
mouth_c = Vector((0.0, float(fc[1]), float(fc[2]) - 0.004))

VIEWS = {
    "front": (Vector((0, -1, 0)), c, ext),
    "three_quarter": (Vector((0.75, -1, 0.1)), c, ext),
    "left": (Vector((1, 0, 0)), c, ext),
    "right": (Vector((-1, 0, 0)), c, ext),
    "back": (Vector((0, 1, 0)), c, ext),
    "below": (Vector((0, -0.35, -1)), c, ext),
    "top": (Vector((0, -0.01, 1)), c, ext),
    "mouth_chin": (Vector((0.35, -1, -0.15)), mouth_c, ext * 0.36),
    "mouth_chin_front": (Vector((0, -1, 0)), mouth_c, ext * 0.36),
}

cam_data = bpy.data.cameras.new("cam")
cam_data.type = "ORTHO"
cam = bpy.data.objects.new("cam", cam_data)
scene.collection.objects.link(cam)
scene.camera = cam
written = []
for v in views:
    d, target, scale = VIEWS[v]
    d = d.normalized()
    cam.location = target + d * 2.0
    cam.rotation_euler = (-d).to_track_quat("-Z", "Y").to_euler()
    cam_data.ortho_scale = scale
    cam_data.clip_end = 10
    fp = f"{prefix}_{v}.png"
    scene.render.filepath = fp
    bpy.ops.render.render(write_still=True)
    written.append(fp)
    print("rendered", fp)

# contact sheet
imgs = []
for fp in written:
    im = bpy.data.images.load(fp)
    a = np.array(im.pixels[:], dtype=np.float32).reshape(im.size[1], im.size[0], 4)
    imgs.append(a)
cols = min(4, len(imgs))
rows = (len(imgs) + cols - 1) // cols
sheet = np.ones((rows * res, cols * res, 4), np.float32)
sheet[..., :3] = 0.18
for i, a in enumerate(imgs):
    r, cc = divmod(i, cols)
    sheet[(rows - 1 - r) * res:(rows - r) * res, cc * res:(cc + 1) * res] = a
out_img = bpy.data.images.new("sheet", cols * res, rows * res, alpha=True)
out_img.pixels.foreach_set(sheet.ravel())
out_img.filepath_raw = f"{prefix}_sheet.png"
out_img.file_format = "PNG"
out_img.save()
print("sheet", f"{prefix}_sheet.png")
