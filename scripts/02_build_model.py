"""Stage 2: turn the separate anatomical parts into ONE sculpt-like model.

    blender -b --python scripts/02_build_model.py -- ecorche_head

This recreates the kind of asset the client supplies: a single continuous,
symmetric surface with UVs, plus a tangent-space normal map and an AO map.

  1. join all parts and voxel-remesh them into one watertight surface ("high")
  2. drop enclosed interior shells (loose parts nobody can see from outside)
  3. optional neck cut: bisect at neck_cut_z and cap the hole
  4. make it exactly symmetric: keep +X (subject's left) and mirror it
  5. decimate (symmetric) to the delivery mesh ("low"), smart-UV unwrap
  6. bake normal (high -> low) and AO (low) with Cycles
  7. export deliverables/<model>/<model>.obj, *_normal.png, *_ao.png
"""
import json
import math
import random
import sys
import time
from pathlib import Path

import bmesh
import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import (deliver_dir, load_config, mesh_from_arrays, rasterize,  # noqa: E402
                    read_obj, script_args, work_dir)

model = script_args()[0]
cfg = load_config(model)
wd, dd = work_dir(model), deliver_dir(model)
t0 = time.time()


def log(*a):
    print(f"[{time.time() - t0:6.1f}s]", *a, flush=True)


bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene

# --- 1. join parts + voxel remesh -------------------------------------------
verts_all, faces_all, off = [], [], 0
for s in cfg["structures"]:
    p = wd / "parts" / f"{s['id']}.obj"
    if not p.exists():
        continue
    v, f = read_obj(p)
    verts_all.append(v)
    faces_all += [tuple(i + off for i in poly) for poly in f]
    off += len(v)
src_me = mesh_from_arrays("parts_joined", np.concatenate(verts_all), faces_all)
src = bpy.data.objects.new("parts_joined", src_me)
scene.collection.objects.link(src)
log("joined parts:", len(src_me.vertices), "verts")

rm = src.modifiers.new("remesh", "REMESH")
rm.mode = "VOXEL"
rm.voxel_size = cfg["voxel_size"]
rm.adaptivity = 0.0
deps = bpy.context.evaluated_depsgraph_get()
bm = bmesh.new()
bm.from_object(src, deps)
src.modifiers.clear()
log("voxel remesh:", len(bm.faces), "faces")

# --- 2. keep only shells that are visible from outside ------------------------
bm.faces.ensure_lookup_table()
tree = BVHTree.FromBMesh(bm)
rng = random.Random(1)
DIRS = []
while len(DIRS) < 24:  # fixed set of directions on the sphere
    d = Vector((rng.gauss(0, 1), rng.gauss(0, 1), rng.gauss(0, 1)))
    if d.length > 1e-6:
        DIRS.append(d.normalized())


def visible(face):
    c, n = face.calc_center_median(), face.normal
    for d in DIRS:
        if d.dot(n) <= 0.05:
            continue
        if tree.ray_cast(c + n * 1e-5, d, 10.0)[0] is None:
            return True
    return False


# loose parts via flood fill
comp = {}
cid = 0
for f in bm.faces:
    if f.index in comp:
        continue
    stack = [f]
    comp[f.index] = cid
    while stack:
        g = stack.pop()
        for e in g.edges:
            for h in e.link_faces:
                if h.index not in comp:
                    comp[h.index] = cid
                    stack.append(h)
    cid += 1
sizes = np.bincount(np.fromiter((comp[f.index] for f in bm.faces), int), minlength=cid)
vis_count = np.zeros(cid, int)
sample_count = np.zeros(cid, int)
for f in bm.faces:
    c = comp[f.index]
    # sample every face of small parts, every 7th face of big ones
    if sizes[c] < 5000 or f.index % 7 == 0:
        sample_count[c] += 1
        vis_count[c] += visible(f)
keep = {c for c in range(cid) if sizes[c] >= 200 and vis_count[c] / max(sample_count[c], 1) > 0.02}
dead = [f for f in bm.faces if comp[f.index] not in keep]
bmesh.ops.delete(bm, geom=dead, context="FACES")
log(f"shells: {cid} found, {len(keep)} kept ->", len(bm.faces), "faces")

# --- 3. neck cut + cap ---------------------------------------------------------
cut_z = cfg.get("neck_cut_z")
if cut_z is not None:
    geom = bm.verts[:] + bm.edges[:] + bm.faces[:]
    bmesh.ops.bisect_plane(bm, geom=geom, plane_co=(0, 0, cut_z), plane_no=(0, 0, 1),
                           clear_inner=True, dist=1e-6)
    boundary = [e for e in bm.edges if e.is_boundary and all(abs(v.co.z - cut_z) < 1e-5 for v in e.verts)]
    res = bmesh.ops.triangle_fill(bm, use_beauty=True, use_dissolve=False, edges=boundary, normal=(0, 0, -1))
    capf = [g for g in res["geom"] if isinstance(g, bmesh.types.BMFace)]
    for f in capf:
        if f.normal.z > 0:
            f.normal_flip()
    log("neck cut at z=", cut_z, "cap faces:", len(capf))
    # drop fragments that ended up disconnected below/at the cut
    bm.faces.ensure_lookup_table()

# --- 4. exact symmetry -----------------------------------------------------
geom = bm.verts[:] + bm.edges[:] + bm.faces[:]
bmesh.ops.bisect_plane(bm, geom=geom, plane_co=(0, 0, 0), plane_no=(1, 0, 0), clear_inner=True, dist=1e-7)
for v in bm.verts:
    if abs(v.co.x) < 1e-6:
        v.co.x = 0.0
bmesh.ops.mirror(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], axis="X", merge_dist=1e-6)
bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
nonman = sum(1 for e in bm.edges if not e.is_manifold)
log("symmetrised:", len(bm.faces), "faces, non-manifold edges:", nonman)

high_me = bpy.data.meshes.new(f"{model}_high")
bm.to_mesh(high_me)
bm.free()
high = bpy.data.objects.new(f"{model}_high", high_me)
scene.collection.objects.link(high)
for p in high_me.polygons:
    p.use_smooth = True
bpy.data.objects.remove(src)

# --- 5. low poly: coarse voxel remesh (even quads) + mirror + shrinkwrap ------
# Collapse-decimation leaves sliver triangles, which Smart UV shatters into
# thousands of one-triangle islands.  An even quad mesh unwraps far better.
# Quad count scales with 1/voxel^2, so estimate the voxel size from the high.
area = sum(p.area for p in high_me.polygons)
target_quads = cfg["low_poly_tris"] / 2
low_voxel = math.sqrt(area / target_quads)
rm = high.modifiers.new("remesh_low", "REMESH")
rm.mode = "VOXEL"
rm.voxel_size = low_voxel
rm.adaptivity = 0.0
deps = bpy.context.evaluated_depsgraph_get()
bm = bmesh.new()
bm.from_object(high, deps)
high.modifiers.clear()
# keep the largest shells only (tiny bits come from thin features at this size)
bm.faces.ensure_lookup_table()
seen, parts = set(), []
for f in bm.faces:
    if f in seen:
        continue
    stack, part = [f], []
    seen.add(f)
    while stack:
        g = stack.pop()
        part.append(g)
        for e in g.edges:
            for h in e.link_faces:
                if h not in seen:
                    seen.add(h)
                    stack.append(h)
    parts.append(part)
small = [f for p in parts if len(p) < 100 for f in p]
bmesh.ops.delete(bm, geom=small, context="FACES")
# Work on the +X half only: shrinkwrap + triangulate it, THEN mirror.  That makes
# the delivery mesh exactly symmetric - vertex for vertex, triangle for triangle -
# so symmetric painting and the symmetry check are exact.
geom = bm.verts[:] + bm.edges[:] + bm.faces[:]
bmesh.ops.bisect_plane(bm, geom=geom, plane_co=(0, 0, 0), plane_no=(1, 0, 0), clear_inner=True, dist=1e-7)
for v in bm.verts:
    if abs(v.co.x) < 1e-6:
        v.co.x = 0.0
half_me = bpy.data.meshes.new("half")
bm.to_mesh(half_me)
bm.free()
half = bpy.data.objects.new("half", half_me)
scene.collection.objects.link(half)
# pull the coarse surface back onto the detailed one
sw = half.modifiers.new("shrinkwrap", "SHRINKWRAP")
sw.target = high
sw.wrap_method = "NEAREST_SURFACEPOINT"
deps = bpy.context.evaluated_depsgraph_get()
ev = half.evaluated_get(deps)
co = np.empty(len(ev.data.vertices) * 3)
ev.data.vertices.foreach_get("co", co)
co = co.reshape(-1, 3)
orig = np.empty(len(half_me.vertices) * 3)
half_me.vertices.foreach_get("co", orig)
on_seam = np.abs(orig.reshape(-1, 3)[:, 0]) < 1e-9
co[on_seam, 0] = 0.0          # midline stays on the midline
co[~on_seam, 0] = np.maximum(co[~on_seam, 0], 1e-6)  # nothing crosses it
bm = bmesh.new()
bm.from_mesh(half_me)
for v, c in zip(bm.verts, co):
    v.co = c
bpy.data.objects.remove(half)
bmesh.ops.triangulate(bm, faces=bm.faces[:], quad_method="BEAUTY", ngon_method="BEAUTY")
bmesh.ops.mirror(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], axis="X", merge_dist=1e-7)
bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
low_me = bpy.data.meshes.new(model)
bm.to_mesh(low_me)
bm.free()
low = bpy.data.objects.new(model, low_me)
scene.collection.objects.link(low)
log(f"low: voxel {low_voxel * 1000:.2f} mm ->", len(low_me.polygons), "tris (exactly symmetric)")

for o in scene.objects:
    o.select_set(False)
bpy.context.view_layer.objects.active = low
low.select_set(True)
bpy.ops.object.mode_set(mode="EDIT")
bpy.ops.mesh.select_all(action="SELECT")
bpy.ops.uv.smart_project(angle_limit=math.radians(70), island_margin=0.003, area_weight=0.0,
                         correct_aspect=True, scale_to_bounds=False)
bpy.ops.object.mode_set(mode="OBJECT")

# Smart UV leaves thousands of 1-3 triangle islands in crevices (teeth, nostrils),
# and the packing margin around each one wastes most of the texture.  Merge every
# small island into the neighbour it shares most edges with, then cut seams only
# on the remaining island borders and unwrap those charts properly (ABF).
from bpy_extras import mesh_utils  # noqa: E402
isl = mesh_utils.mesh_linked_uv_islands(low_me)
fi = np.empty(len(low_me.polygons), int)
for k, faces in enumerate(isl):
    fi[faces] = k
bm = bmesh.new()
bm.from_mesh(low_me)
bm.faces.ensure_lookup_table()
# connected component of every face (an island must never swallow a whole closed shell)
compo = np.full(len(bm.faces), -1)
for f in bm.faces:
    if compo[f.index] >= 0:
        continue
    stack = [f]; compo[f.index] = f.index
    while stack:
        g = stack.pop()
        for e in g.edges:
            for h in e.link_faces:
                if compo[h.index] < 0:
                    compo[h.index] = f.index; stack.append(h)
comp_size = np.bincount(compo, minlength=len(bm.faces))
edge_faces = [(e.link_faces[0].index, e.link_faces[1].index) for e in bm.edges if len(e.link_faces) == 2]
ef = np.array(edge_faces)
MIN_FACES = 60
for _ in range(30):
    sizes = np.bincount(fi)
    a, b = fi[ef[:, 0]], fi[ef[:, 1]]
    cross = a != b
    pairs = {}
    for x, y in zip(a[cross], b[cross]):
        for s_, t_ in ((x, y), (y, x)):
            if sizes[s_] < MIN_FACES:
                pairs.setdefault(s_, {}).setdefault(t_, 0)
                pairs[s_][t_] += 1
    merged = 0
    remap = np.arange(fi.max() + 1)
    for s_, nb in sorted(pairs.items(), key=lambda kv: np.bincount(fi)[kv[0]]):
        if remap[s_] != s_:
            continue
        t_ = max(nb, key=nb.get)
        t_ = remap[t_]
        if t_ == s_:
            continue
        rep_face = np.flatnonzero(fi == s_)[0]
        if sizes[s_] + sizes[t_] >= comp_size[compo[rep_face]]:
            continue  # would close the shell
        remap[remap == s_] = t_
        merged += 1
    fi = remap[fi]
    if not merged:
        break
_, fi = np.unique(fi, return_inverse=True)
for e in bm.edges:
    lf = e.link_faces
    e.seam = bool(len(lf) != 2 or fi[lf[0].index] != fi[lf[1].index])
bm.to_mesh(low_me)
bm.free()
log("UV charts after merging small islands:", int(fi.max()) + 1)
bpy.ops.object.mode_set(mode="EDIT")
bpy.ops.mesh.select_all(action="SELECT")
bpy.ops.uv.unwrap(method="ANGLE_BASED", fill_holes=True, correct_aspect=True, margin=0.002)
bpy.ops.uv.average_islands_scale()
bpy.ops.uv.pack_islands(margin=0.002, rotate=True, shape_method="CONCAVE")
bpy.ops.object.mode_set(mode="OBJECT")


def overlapping_polys(me, res=1024):
    """Polygons whose UVs land on texels also used by a far-away part of the mesh."""
    me.calc_loop_triangles()
    nt_ = len(me.loop_triangles)
    tv = np.empty(nt_ * 3, int); me.loop_triangles.foreach_get("vertices", tv)
    tl = np.empty(nt_ * 3, int); me.loop_triangles.foreach_get("loops", tl)
    tp = np.empty(nt_, int); me.loop_triangles.foreach_get("polygon_index", tp)
    c_ = np.empty(len(me.vertices) * 3); me.vertices.foreach_get("co", c_)
    u_ = np.empty(len(me.loops) * 2); me.uv_layers.active.data.foreach_get("uv", u_)
    Pp = c_.reshape(-1, 3)[tv.reshape(-1, 3)]
    Tt = u_.reshape(-1, 2)[tl.reshape(-1, 3)]
    ys_, xs_, ts_, bs_ = rasterize(Tt, res)
    pts_ = np.einsum("nk,nkj->nj", bs_, Pp[ts_])
    pid = ys_.astype(np.int64) * res + xs_
    o = np.argsort(pid, kind="stable")
    bad = (pid[o][1:] == pid[o][:-1]) & (np.linalg.norm(pts_[o][1:] - pts_[o][:-1], axis=1) > 0.002)
    tris = np.union1d(ts_[o][1:][bad], ts_[o][:-1][bad])
    return np.unique(tp[tris])


def uv_area(me):
    uvs = np.empty(len(me.loops) * 2); me.uv_layers.active.data.foreach_get("uv", uvs)
    t = uvs.reshape(-1, 3, 2)  # mesh is all triangles
    return float(np.abs(np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0])).sum() / 2)


bpy.context.scene.tool_settings.mesh_select_mode = (False, False, True)
for attempt in range(4):
    bad_polys = overlapping_polys(low_me)
    log(f"UV overlap check {attempt}: {len(bad_polys)} faces overlap, UV area {uv_area(low_me):.3f}")
    if len(bad_polys) == 0:
        break
    saved_uv = np.empty(len(low_me.loops) * 2); low_me.uv_layers.active.data.foreach_get("uv", saved_uv)
    # select exactly those faces (verts/edges too, so edit mode keeps the selection)
    psel = np.zeros(len(low_me.polygons), bool); psel[bad_polys] = True
    vsel = np.zeros(len(low_me.vertices), bool)
    for pi in bad_polys:
        vsel[list(low_me.polygons[pi].vertices)] = True
    low_me.vertices.foreach_set("select", vsel)
    low_me.edges.foreach_set("select", np.array([vsel[e.vertices[0]] and vsel[e.vertices[1]] for e in low_me.edges]))
    low_me.polygons.foreach_set("select", psel)
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_more()
    # Smart UV only re-projects the selected faces; they become separate islands
    bpy.ops.uv.smart_project(angle_limit=math.radians(70), island_margin=0.002, area_weight=0.0,
                             correct_aspect=True, scale_to_bounds=False)
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.average_islands_scale()
    bpy.ops.uv.pack_islands(margin=0.002, rotate=True, shape_method="CONCAVE")
    bpy.ops.object.mode_set(mode="OBJECT")
    if uv_area(low_me) < 0.3:  # something went wrong: keep the previous layout
        low_me.uv_layers.active.data.foreach_set("uv", saved_uv)
        log("UV repair collapsed the layout - reverted")
        break
for p in low_me.polygons:
    p.use_smooth = True
log("UV unwrapped:", len(low_me.uv_layers[0].data), "loops")

# --- 6. bake normal + AO -------------------------------------------------------
scene.render.engine = "CYCLES"
scene.cycles.device = "CPU"
scene.render.bake.margin = 16
scene.render.bake.margin_type = "EXTEND"
size = cfg["map_size"]


def bake_target(name, noncolor):
    img = bpy.data.images.new(name, size, size, alpha=False, float_buffer=False)
    img.colorspace_settings.name = "Non-Color" if noncolor else "sRGB"
    return img


mat = bpy.data.materials.new(f"{model}_bake")
mat.use_nodes = True
low_me.materials.append(mat)
nt = mat.node_tree
tex = nt.nodes.new("ShaderNodeTexImage")
nt.nodes.active = tex

img_n = bake_target(f"{model}_normal", True)
tex.image = img_n
high.select_set(True)
low.select_set(True)
bpy.context.view_layer.objects.active = low
scene.cycles.samples = 1
bpy.ops.object.bake(type="NORMAL", use_selected_to_active=True, cage_extrusion=0.0015,
                    max_ray_distance=0.004, normal_space="TANGENT")
img_n.filepath_raw = str(dd / f"{model}_normal.png")
img_n.file_format = "PNG"
img_n.save()
log("normal map baked")

img_ao = bake_target(f"{model}_ao", False)
tex.image = img_ao
high.select_set(False)
high.hide_render = True  # coincident with the low mesh: would occlude every AO ray
scene.cycles.samples = 64
scene.world = bpy.data.worlds.new("w")
bpy.ops.object.bake(type="AO", use_selected_to_active=False)
img_ao.filepath_raw = str(dd / f"{model}_ao.png")
img_ao.file_format = "PNG"
img_ao.save()
log("AO baked")

# --- 7. export -----------------------------------------------------------------
for o in scene.objects:
    o.select_set(o == low)
bpy.ops.wm.obj_export(filepath=str(dd / f"{model}.obj"), export_selected_objects=True,
                      export_materials=False, export_uv=True, export_normals=True,
                      apply_modifiers=True, forward_axis="NEGATIVE_Z", up_axis="Y")
info = {
    "model": model,
    "high_faces": len(high_me.polygons),
    "low_tris": len(low_me.polygons),
    "low_verts": len(low_me.vertices),
    "uv_islands_note": "smart UV 70deg -> small islands merged (<60 faces) -> seams on chart borders -> ABF unwrap -> concave pack, margin 0.002",
    "coordinate_note": "Exported OBJ is Y-up (Blender Z-up -> OBJ Y-up). Units: metres. Body coordinates kept (head sits ~1.5 m above origin).",
    "neck_cut_z": cut_z,
}
(wd / "build_info.json").write_text(json.dumps(info, indent=1))
bpy.ops.wm.save_as_mainfile(filepath=str(wd / "build.blend"))
log("done", info)
