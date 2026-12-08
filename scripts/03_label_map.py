"""Stage 3: compute an ID map for the delivery mesh from the anatomical parts.

    blender -b --python scripts/03_label_map.py -- MODEL [--variant reference|rough] [--size N]

For every texel inside the UV layout: texel -> triangle + barycentrics -> 3D
point on the delivery mesh -> nearest anatomical source surface -> structure.
Points on the right half (x < 0) are looked up at their mirror image, so left
and right borders are exactly symmetric.

reference : the "answer key" used to score hand-painted maps.
rough     : imitates the client's current maps - computed at 1/4 resolution with
            wobbly, asymmetric borders and bilinear upscaling (soft, off-key edge
            pixels).  This is the starting point to paint over.

Outputs (deliverables/<model>/):
    <model>_idmap_<variant>.png      flat-colour map, sRGB 8-bit, padded
    data/work/<model>/labels_<variant>.npy   structure index per texel (0 = none)
"""
import sys
import time
from pathlib import Path

import bpy  # noqa: F401
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import (deliver_dir, despeckle, hex_to_rgb8, load_config, load_delivery_mesh,  # noqa: E402
                    rasterize, read_obj, script_args, work_dir)

args = script_args()
model = args[0]
variant = args[args.index("--variant") + 1] if "--variant" in args else "reference"
cfg = load_config(model)
size = int(args[args.index("--size") + 1]) if "--size" in args else cfg["map_size"]
wd, dd = work_dir(model), deliver_dir(model)
t0 = time.time()
log = lambda *a: print(f"[{time.time() - t0:6.1f}s]", *a, flush=True)  # noqa: E731
assert not cfg.get("split_sides"), "split_sides=true needs an L/R index map (not implemented)"

# --- source parts -> one BVH with a per-face structure index ---------------------
verts, polys, face_label, off = [], [], [], 0
for s in cfg["structures"]:
    p = wd / "parts" / f"{s['id']}.obj"
    if not p.exists():
        continue
    v, f = read_obj(p)
    verts.append(v)
    polys += [tuple(i + off for i in q) for q in f]
    face_label += [s["index"]] * len(f)
    off += len(v)
verts = np.concatenate(verts)
tree = BVHTree.FromPolygons([tuple(v) for v in verts], polys, all_triangles=False, epsilon=0.0)
face_label = np.array(face_label, dtype=np.uint8)
log("parts BVH:", len(polys), "faces")

# --- delivery mesh (exactly what the client receives) -----------------------------
mesh = load_delivery_mesh(model)
P, T = mesh["P"], mesh["T"]
nt = len(P)

# neck cap triangles: flat, facing straight down, at the cut height
cap = np.zeros(nt, bool)
cut = cfg.get("neck_cut_z")
cap_index = next((s["index"] for s in cfg["structures"] if s["id"] == "neck_cut"), 0)
if cut is not None and cap_index:
    n = np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0])
    n /= np.linalg.norm(n, axis=1, keepdims=True) + 1e-20
    cap = (np.abs(P[:, :, 2] - cut).max(1) < 2e-4) & (n[:, 2] < -0.95)
log("delivery mesh:", nt, "tris,", int(cap.sum()), "cap tris")


def smooth_noise(pts, amp, seed):
    """Low-frequency 3D displacement field (sum of random sinusoids)."""
    rng = np.random.default_rng(seed)
    disp = np.zeros_like(pts)
    for _ in range(6):
        k = rng.normal(size=3); k *= rng.uniform(60, 160) / np.linalg.norm(k)  # wavelength 4-10 cm
        ph = rng.uniform(0, 2 * np.pi)
        disp += np.sin(pts @ k + ph)[:, None] * rng.normal(size=3)[None, :]
    return disp * (amp / 2.5)


# Majority vote over a fixed probe pattern (centre + 6 axis offsets). The
# pattern is symmetric under x -> -x, so the vote keeps exact L/R symmetry,
# and it removes single-texel speckles where two parts are almost equally near.
PROBE_R = 0.0008
PROBES = np.array([[0, 0, 0], [1, 0, 0], [-1, 0, 0], [0, 1, 0], [0, -1, 0], [0, 0, 1], [0, 0, -1]]) * PROBE_R


def label_points(pts, mirror=True, probes=PROBES):
    q = pts.copy()
    if mirror:
        q[:, 0] = np.abs(q[:, 0])
    fn = tree.find_nearest
    votes = np.zeros((len(q), len(probes)), np.uint8)
    for j, off in enumerate(probes):
        for i, p in enumerate(q + off):
            r = fn(Vector(p))
            if r[2] is not None:
                votes[i, j] = face_label[r[2]]
    if len(probes) == 1:
        return votes[:, 0]
    # mode per row; ties go to the centre probe
    out = votes[:, 0].copy()
    best = (votes == votes[:, :1]).sum(1)
    for j in range(1, len(probes)):
        c = (votes == votes[:, j:j + 1]).sum(1)
        better = c > best
        out[better] = votes[better, j]
        best = np.maximum(best, c)
    return out


def dilate(lab, covered, px):
    """Pad: grow labels outward into uncovered texels (avoids seam bleeding)."""
    lab, cov = lab.copy(), covered.copy()
    for _ in range(px):
        grow = np.zeros_like(lab)
        for dy, dx in ((0, 1), (0, -1), (1, 0), (-1, 0)):
            sh = np.roll(np.roll(lab, dy, 0), dx, 1)
            shc = np.roll(np.roll(cov, dy, 0), dx, 1)
            take = (~cov) & shc & (grow == 0)
            grow[take] = sh[take]
        newc = grow > 0
        lab[newc] = grow[newc]
        cov |= newc
    return lab


res = size if variant == "reference" else size // 4
ys, xs, ts, bs = rasterize(T, res)
pts = np.einsum("nk,nkj->nj", bs, P[ts])
log(f"rasterised {len(ys)} texels at {res}px ({len(ys) / res / res:.1%} UV coverage)")

lab_t = np.zeros(len(ys), np.uint8)
is_cap = cap[ts]
lab_t[is_cap] = cap_index
if variant == "reference":
    lab_t[~is_cap] = label_points(pts[~is_cap], mirror=True)
else:
    # wobble borders sideways (tangent to the surface), never into the head
    tn = np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0])
    tn /= np.linalg.norm(tn, axis=1, keepdims=True) + 1e-20
    nrm = tn[ts[~is_cap]]
    jitter = smooth_noise(pts[~is_cap], amp=0.0015, seed=7)
    jitter -= (jitter * nrm).sum(1, keepdims=True) * nrm
    lab_t[~is_cap] = label_points(pts[~is_cap] + jitter, mirror=False, probes=PROBES[:1])
log("labelled")

lab = np.zeros((res, res), np.uint8)
cov = np.zeros((res, res), bool)
lab[ys, xs] = lab_t
cov[ys, xs] = True
if variant == "reference":
    lab = despeckle(lab, cov)
lab = dilate(lab, cov, 8 if variant == "reference" else 2)

palette = np.zeros((256, 3), np.float32)
palette[0] = np.array(hex_to_rgb8(cfg["background"])) / 255
for s in cfg["structures"]:
    palette[s["index"]] = np.array(hex_to_rgb8(s["colour"])) / 255
rgb = palette[lab]
if variant == "rough":
    # bilinear upscale x4 -> soft, off-key border pixels, like a blurry repaint
    f = size // res
    y = (np.arange(size) + 0.5) / f - 0.5
    y0 = np.clip(np.floor(y).astype(int), 0, res - 1); y1 = np.clip(y0 + 1, 0, res - 1)
    wy = np.clip(y - y0, 0, 1)[:, None, None]
    rows = rgb[y0] * (1 - wy) + rgb[y1] * wy
    x0, x1, wx = y0, y1, np.clip(y - y0, 0, 1)[None, :, None]
    rgb = rows[:, x0] * (1 - wx) + rows[:, x1] * wx
    rgb = np.round(rgb * 255) / 255
    lab = np.repeat(np.repeat(lab, f, 0), f, 1)
else:
    np.save(wd / f"labels_{variant}.npy", lab)

img = bpy.data.images.new(f"{model}_idmap_{variant}", size, size, alpha=False)
px = np.ones((size, size, 4), np.float32)
px[..., :3] = rgb
img.pixels.foreach_set(px.ravel())
img.filepath_raw = str(dd / f"{model}_idmap_{variant}.png")
img.file_format = "PNG"
img.save()
counts = np.bincount(lab[cov] if variant == "reference" else lab.ravel(), minlength=len(cfg["structures"]) + 1)
missing = [s["id"] for s in cfg["structures"] if counts[s["index"]] == 0]
log("saved", img.filepath_raw, "| structures with no texels:", missing or "none")
