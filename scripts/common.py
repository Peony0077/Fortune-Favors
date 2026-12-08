"""Helpers shared by the Blender scripts (run inside Blender's Python)."""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def script_args():
    """Arguments after the `--` separator on Blender's command line."""
    return sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []


def load_config(model):
    cfg = json.loads((ROOT / "config" / f"{model}.json").read_text())
    for i, s in enumerate(cfg["structures"], start=1):
        s["index"] = i  # 0 is reserved for "no structure"
    return cfg


def expand_sources(structure):
    out = []
    for src in structure["sources"]:
        if "{lr}" in src:
            out += [src.replace("{lr}", "l"), src.replace("{lr}", "r")]
        else:
            out.append(src)
    return out


def hex_to_rgb8(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def work_dir(model):
    d = ROOT / "data" / "work" / model
    d.mkdir(parents=True, exist_ok=True)
    return d


def deliver_dir(model):
    d = ROOT / "deliverables" / model
    d.mkdir(parents=True, exist_ok=True)
    return d


def read_obj(path):
    """Minimal OBJ reader for the part files written by write_obj (v/f only).
    Returns verts (N,3) float array and a list of polygons (tuples of indices)."""
    import numpy as np
    vs, fs = [], []
    with open(path) as f:
        for line in f:
            if line.startswith("v "):
                vs.append(line.split()[1:4])
            elif line.startswith("f "):
                fs.append(tuple(int(t.split("/")[0]) - 1 for t in line.split()[1:]))
    return np.array(vs, dtype=np.float64), fs


def mesh_from_arrays(name, verts, faces):
    import bpy
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(v) for v in verts], [], faces)
    me.validate()
    return me


def write_obj(path, verts, faces, name="mesh", uvs=None, face_uvs=None):
    """Minimal fast OBJ writer. verts (N,3), faces list of index tuples."""
    lines = [f"o {name}"]
    lines += ["v %.6f %.6f %.6f" % tuple(v) for v in verts]
    if uvs is not None:
        lines += ["vt %.6f %.6f" % tuple(t) for t in uvs]
        lines += ["f " + " ".join(f"{a + 1}/{b + 1}" for a, b in zip(f, fu))
                  for f, fu in zip(faces, face_uvs)]
    else:
        lines += ["f " + " ".join(str(i + 1) for i in f) for f in faces]
    Path(path).write_text("\n".join(lines) + "\n")


def load_delivery_mesh(model):
    """Import deliverables/<model>/<model>.obj exactly as the client would get it.
    Returns dict with P (nt,3,3) world positions, T (nt,3,2) UVs, V (nt,3) vertex ids."""
    import bpy
    import numpy as np
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.wm.obj_import(filepath=str(deliver_dir(model) / f"{model}.obj"),
                          forward_axis="NEGATIVE_Z", up_axis="Y")
    ob = bpy.context.selected_objects[0]
    me = ob.data
    me.calc_loop_triangles()
    nt = len(me.loop_triangles)
    tri_v = np.empty(nt * 3, int); me.loop_triangles.foreach_get("vertices", tri_v)
    tri_l = np.empty(nt * 3, int); me.loop_triangles.foreach_get("loops", tri_l)
    co = np.empty(len(me.vertices) * 3); me.vertices.foreach_get("co", co)
    uv = np.empty(len(me.loops) * 2); me.uv_layers.active.data.foreach_get("uv", uv)
    M = np.array(ob.matrix_world)  # OBJ importer keeps the Y-up -> Z-up conversion here
    co = co.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3]
    V = tri_v.reshape(-1, 3)
    return {"object": ob, "P": co[V], "T": uv.reshape(-1, 2)[tri_l.reshape(-1, 3)], "V": V}


def rasterize(T, res):
    """Texel centres covered by each UV triangle -> (ys, xs, tri_index, barycentrics).
    A texel on a shared edge is returned once per triangle that touches it."""
    import numpy as np
    ys, xs, ts, bs = [], [], [], []
    Tp = T * res - 0.5
    for i in range(len(T)):
        a, b, c = Tp[i]
        x0 = max(int(np.floor(min(a[0], b[0], c[0]))), 0)
        x1 = min(int(np.ceil(max(a[0], b[0], c[0]))), res - 1)
        y0 = max(int(np.floor(min(a[1], b[1], c[1]))), 0)
        y1 = min(int(np.ceil(max(a[1], b[1], c[1]))), res - 1)
        if x1 < x0 or y1 < y0:
            continue
        v0, v1 = b - a, c - a
        d = v0[0] * v1[1] - v1[0] * v0[1]
        if abs(d) < 1e-12:
            continue
        gx, gy = np.meshgrid(np.arange(x0, x1 + 1), np.arange(y0, y1 + 1))
        gx, gy = gx.ravel(), gy.ravel()
        px, py = gx - a[0], gy - a[1]
        l1 = (px * v1[1] - v1[0] * py) / d
        l2 = (v0[0] * py - px * v0[1]) / d
        l0 = 1 - l1 - l2
        ok = (l0 >= -1e-6) & (l1 >= -1e-6) & (l2 >= -1e-6)
        if ok.any():
            ys.append(gy[ok]); xs.append(gx[ok]); ts.append(np.full(ok.sum(), i))
            bs.append(np.stack([l0[ok], l1[ok], l2[ok]], 1))
    return np.concatenate(ys), np.concatenate(xs), np.concatenate(ts), np.concatenate(bs)


def key_arrays(cfg):
    """(codes sorted, index per code) for exact colour -> structure lookup."""
    import numpy as np
    codes, idx = [], []
    for s in cfg["structures"]:
        r, g, b = hex_to_rgb8(s["colour"])
        codes.append((r << 16) | (g << 8) | b)
        idx.append(s["index"])
    order = np.argsort(codes)
    return np.array(codes)[order], np.array(idx)[order]


def load_png_rgb8(path):
    """PNG -> (H,W,3) uint8, rows bottom-up (Blender / UV convention)."""
    import bpy
    import numpy as np
    img = bpy.data.images.load(str(path), check_existing=False)
    img.colorspace_settings.name = "sRGB"
    w, h = img.size
    px = np.empty(w * h * 4, np.float32)
    img.pixels.foreach_get(px)
    bpy.data.images.remove(img)
    return np.round(px.reshape(h, w, 4)[..., :3] * 255).astype(np.uint8)


def save_png_rgb8(path, rgb8):
    import bpy
    import numpy as np
    h, w = rgb8.shape[:2]
    img = bpy.data.images.new("out", w, h, alpha=False)
    px = np.ones((h, w, 4), np.float32)
    px[..., :3] = rgb8.astype(np.float32) / 255
    img.pixels.foreach_set(px.ravel())
    img.filepath_raw = str(path)
    img.file_format = "PNG"
    img.save()
    bpy.data.images.remove(img)


NEIGH8 = [(-1, -1), (-1, 0), (-1, 1), (0, -1), (0, 1), (1, -1), (1, 0), (1, 1)]


def despeckle(lab, valid, rounds=3):
    """Replace isolated texels (<=1 of 8 neighbours share their label, >=6 neighbours
    painted) by the most common neighbouring label. Works in place on a copy."""
    import numpy as np
    lab = lab.copy()
    for _ in range(rounds):
        same = np.zeros(lab.shape, np.int8)
        ncov = np.zeros(lab.shape, np.int8)
        stack = []
        for dy, dx in NEIGH8:
            sl, sv = np.roll(lab, (dy, dx), (0, 1)), np.roll(valid, (dy, dx), (0, 1))
            same += (sv & (sl == lab)).astype(np.int8)
            ncov += sv.astype(np.int8)
            stack.append(np.where(sv, sl, 0))
        sp = valid & (ncov >= 6) & (same <= 1)
        if not sp.any():
            break
        yy, xx = np.nonzero(sp)
        c = np.stack([s[yy, xx] for s in stack], 1)
        best, bestn = np.zeros(len(yy), lab.dtype), np.zeros(len(yy), int)
        for k in range(8):
            n = (c == c[:, k:k + 1]).sum(1) * (c[:, k] > 0)
            upd = n > bestn
            best[upd], bestn[upd] = c[upd, k], n[upd]
        lab[yy, xx] = np.where(best > 0, best, lab[yy, xx])
    return lab
