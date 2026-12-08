"""Stage 4: build a ready-to-paint Blender file for hand-repainting the ID map.

    blender -b --python scripts/04_paint_scene.py -- MODEL [--start rough|reference|PATH.png]

Creates deliverables/<model>/<model>_paint.blend containing
  * the delivery mesh, with material:  ID map (Closest) x AO  (Material Preview)
  * <model>_idmap_paint.png - the canvas, a copy of the starting map
  * the colour key as a palette (Texture Paint > Color Palette)
  * paint settings for flat ID work: mirror X, occlude, backface culling,
    no normal falloff, seam bleed 8 px
  * vertex group + face selection "trial_mouth_chin"; paint mask enabled, so
    strokes only land in the trial area until you turn the mask off
  * hidden collection "Anatomy reference": every source structure as its own
    object in its key colour - toggle it on (or isolate one) to check where a
    border should run

Brush settings that Blender 4.3+ keeps in brush *assets* (falloff, anti-aliasing)
are set when possible; docs/blender_painting_workflow.md lists them for checking.
"""
import shutil
import sys
from pathlib import Path

import bpy
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import (deliver_dir, hex_to_rgb8, key_arrays, load_config,  # noqa: E402
                    load_png_rgb8, mesh_from_arrays, read_obj, script_args, work_dir)

args = script_args()
model = args[0]
start = args[args.index("--start") + 1] if "--start" in args else "rough"
cfg = load_config(model)
dd, wd = deliver_dir(model), work_dir(model)
src = Path(start) if start.endswith(".png") else dd / f"{model}_idmap_{start}.png"
canvas_path = dd / f"{model}_idmap_paint.png"
if not canvas_path.exists():
    shutil.copyfile(src, canvas_path)
    print("canvas: copied", src.name, "->", canvas_path.name)
else:
    print("canvas: keeping existing", canvas_path.name, "(delete it to restart from", src.name + ")")

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
bpy.ops.wm.obj_import(filepath=str(dd / f"{model}.obj"), forward_axis="NEGATIVE_Z", up_axis="Y")
ob = bpy.context.selected_objects[0]
ob.name = model
me = ob.data
for p in me.polygons:
    p.use_smooth = True


def load(path, noncolor=False):
    img = bpy.data.images.load(str(path))
    if noncolor:
        img.colorspace_settings.name = "Non-Color"
    return img


canvas = load(canvas_path)
ao = load(dd / f"{model}_ao.png")
nrm = load(dd / f"{model}_normal.png", noncolor=True)
ref = load(dd / f"{model}_idmap_reference.png")

# --- material: Solid/Texture view shows the raw canvas; Material Preview shows ID x AO
mat = bpy.data.materials.new(f"{model}_id")
me.materials.clear()
me.materials.append(mat)
nt = mat.node_tree
N, L = nt.nodes, nt.links
for n in list(N):
    N.remove(n)
out = N.new("ShaderNodeOutputMaterial"); out.location = (900, 0)
emit = N.new("ShaderNodeEmission"); emit.location = (700, 0)
mix = N.new("ShaderNodeMix"); mix.data_type = "RGBA"; mix.blend_type = "MULTIPLY"; mix.location = (450, 0)
mix.inputs["Factor"].default_value = 0.85
t_id = N.new("ShaderNodeTexImage"); t_id.image = canvas; t_id.interpolation = "Closest"
t_id.location = (0, 150); t_id.label = "PAINT CANVAS (ID map)"
t_ao = N.new("ShaderNodeTexImage"); t_ao.image = ao; t_ao.location = (0, -150); t_ao.label = "AO"
t_ref = N.new("ShaderNodeTexImage"); t_ref.image = ref; t_ref.interpolation = "Closest"
t_ref.location = (0, -450); t_ref.label = "reference (plug into Mix A to compare)"
t_n = N.new("ShaderNodeTexImage"); t_n.image = nrm; t_n.location = (0, -750); t_n.label = "normal map"
L.new(t_id.outputs[0], mix.inputs["A"])
L.new(t_ao.outputs[0], mix.inputs["B"])
L.new(mix.outputs["Result"], emit.inputs["Color"])
L.new(emit.outputs[0], out.inputs["Surface"])
N.active = t_id  # texture paint slot = the canvas

# --- palette from the key
pal = bpy.data.palettes.new(f"{model}_key")
for s in cfg["structures"]:
    c = pal.colors.new()
    c.color = [v / 255 for v in hex_to_rgb8(s["colour"])]  # palette colours are display (sRGB) values

ts = scene.tool_settings
ip = ts.image_paint
ip.mode = "IMAGE"
ip.canvas = canvas
ip.palette = pal
ip.seam_bleed = 8
ip.use_occlude = True
ip.use_backface_culling = True
ip.use_normal_falloff = False
ip.dither = 0.0
for attr in ("use_mirror_x",):
    if hasattr(me, attr):
        setattr(me, attr, True)
brush = getattr(ip, "brush", None)
if brush is not None:
    for k, v in (("strength", 1.0), ("blend", "MIX"), ("curve_preset", "CONSTANT"),
                 ("use_paint_antialiasing", False), ("use_alpha", False)):
        try:
            setattr(brush, k, v)
        except Exception as e:  # asset brushes can be read-only in background mode
            print("brush setting skipped:", k, e)

# --- trial-area mask: faces whose reference structure is in the trial region
codes, idx = key_arrays(cfg)
refl = load_png_rgb8(dd / f"{model}_idmap_reference.png")
res = refl.shape[0]
region_ids = {s["index"] for s in cfg["structures"] if s.get("region") == "mouth_chin"}
uv = np.empty(len(me.loops) * 2)
me.uv_layers.active.data.foreach_get("uv", uv)
uv = uv.reshape(-1, 2)
px = np.clip((uv * res).astype(int), 0, res - 1)
cols = refl[px[:, 1], px[:, 0]].astype(np.int64)
code = (cols[:, 0] << 16) | (cols[:, 1] << 8) | cols[:, 2]
pos = np.clip(np.searchsorted(codes, code), 0, len(codes) - 1)
loop_lab = np.where(codes[pos] == code, idx[pos], 0)
co = np.empty(len(me.vertices) * 3); me.vertices.foreach_get("co", co)
co = co.reshape(-1, 3) @ np.array(ob.matrix_world)[:3, :3].T
# front of the face only (ignore e.g. masseter/maxilla far back), below the nose
front = co[:, 1] < np.percentile(co[:, 1], 30)
loop_v = np.empty(len(me.loops), int); me.loops.foreach_get("vertex_index", loop_v)
in_region = np.isin(loop_lab, list(region_ids)) & front[loop_v]
poly_start = np.empty(len(me.polygons), int); me.polygons.foreach_get("loop_start", poly_start)
poly_sel = np.logical_or.reduceat(in_region, poly_start)
me.polygons.foreach_set("select", poly_sel)
me.use_paint_mask = True
vg = ob.vertex_groups.new(name="trial_mouth_chin")
vg.add(sorted(set(loop_v[in_region].tolist())), 1.0, "REPLACE")
print("trial mask:", int(poly_sel.sum()), "faces")

# --- hidden anatomy reference collection
coll = bpy.data.collections.new("Anatomy reference")
scene.collection.children.link(coll)
for s in cfg["structures"]:
    p = wd / "parts" / f"{s['id']}.obj"
    if not p.exists():
        continue
    v, f = read_obj(p)
    o = bpy.data.objects.new(f"{s['index']:02d} {s['name']}", mesh_from_arrays(s["id"], v, f))
    o.color = [c / 255 for c in hex_to_rgb8(s["colour"])] + [1.0]
    m2 = bpy.data.materials.new(s["id"])
    m2.diffuse_color = o.color
    o.data.materials.append(m2)
    coll.objects.link(o)
coll.hide_viewport = False
for lc in bpy.context.view_layer.layer_collection.children:
    if lc.collection == coll:
        lc.hide_viewport = True  # eye icon off; click it to show

scene.render.engine = "BLENDER_EEVEE_NEXT" if "BLENDER_EEVEE_NEXT" in {e.identifier for e in bpy.types.RenderSettings.bl_rna.properties["engine"].enum_items} else "BLENDER_EEVEE"
scene.view_settings.view_transform = "Standard"  # show key colours as they are
bpy.context.view_layer.objects.active = ob
ob.select_set(True)
blend = dd / f"{model}_paint.blend"
bpy.ops.wm.save_as_mainfile(filepath=str(blend), relative_remap=True)
bpy.ops.file.make_paths_relative()
bpy.ops.wm.save_mainfile()
print("saved", blend)
