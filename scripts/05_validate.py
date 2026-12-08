"""Stage 5: QA an ID map the way the client will judge it.

    blender -b --python scripts/05_validate.py -- MODEL MAP.png [--reference REF.png]
                                                    [--fix OUT.png] [--region mouth_chin]

Checks (all on the delivery mesh's own UVs):
  1. palette      every painted texel is EXACTLY a key colour (no AA / blur / rounding)
  2. coverage     no texel inside the UV layout is left as background
  3. padding      colour is extended past island edges (no dark seams when mip-mapped)
  4. speckles     isolated single texels of another colour
  5. seams        both sides of every UV seam carry the same structure
  6. symmetry     structure at P equals structure at mirror(P), measured in 3D
  7. uv overlap   texels shared by two different places on the model
  8. reference    per-structure IoU against a reference map (optional)

--fix writes a cleaned copy: near-key colours snapped, remaining stray/AA texels
filled from their neighbours, padding rebuilt.  It never moves a border - that is
the painter's job - it only removes the technical errors.
"""
import json
import sys
import time
from pathlib import Path

import bpy  # noqa: F401
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import (deliver_dir, hex_to_rgb8, key_arrays, load_config,  # noqa: E402
                    load_delivery_mesh, load_png_rgb8, rasterize, save_png_rgb8,
                    script_args)

args = script_args()
model, map_path = args[0], Path(args[1])
opt = lambda k, d=None: args[args.index(k) + 1] if k in args else d  # noqa: E731
cfg = load_config(model)
dd = deliver_dir(model)
qa_dir = dd / "qa"
qa_dir.mkdir(exist_ok=True)
ref_path = opt("--reference", str(dd / f"{model}_idmap_reference.png"))
ref_path = Path(ref_path) if ref_path and Path(ref_path).resolve() != map_path.resolve() else None
region = opt("--region", "mouth_chin")
fix_out = opt("--fix")
t0 = time.time()
log = lambda *a: print(f"[{time.time() - t0:6.1f}s]", *a, flush=True)  # noqa: E731
S = {s["index"]: s for s in cfg["structures"]}
OFF, BG = 255, 0

# --- load -----------------------------------------------------------------------
mesh = load_delivery_mesh(model)
P, T, V = mesh["P"], mesh["T"], mesh["V"]
rgb = load_png_rgb8(map_path)
res = rgb.shape[0]
assert rgb.shape[0] == rgb.shape[1], "map must be square"
codes, idx = key_arrays(cfg)
bg_code = int.from_bytes(bytes(hex_to_rgb8(cfg["background"])), "big")


def to_labels(img):
    c = (img[..., 0].astype(np.int64) << 16) | (img[..., 1].astype(np.int64) << 8) | img[..., 2]
    pos = np.clip(np.searchsorted(codes, c), 0, len(codes) - 1)
    lab = np.where(codes[pos] == c, idx[pos], OFF).astype(np.uint8)
    lab[c == bg_code] = BG
    return lab


lab = to_labels(rgb)
ys, xs, ts, bs = rasterize(T, res)
cov = np.zeros((res, res), bool)
cov[ys, xs] = True
pts = np.einsum("nk,nkj->nj", bs, P[ts])
log(f"map {res}px, {cov.sum()} covered texels")
R = {"model": model, "map": str(map_path), "resolution": res}

# --- 1-3 palette / coverage / padding -------------------------------------------
n_cov = int(cov.sum())
off_in = cov & (lab == OFF)
bg_in = cov & (lab == BG)
band = cov.copy()
for _ in range(4):
    band = band | np.roll(band, 1, 0) | np.roll(band, -1, 0) | np.roll(band, 1, 1) | np.roll(band, -1, 1)
band &= ~cov
R["palette"] = {"off_key_texels": int(off_in.sum()), "off_key_pct": 100 * off_in.sum() / n_cov,
                "off_key_in_padding": int((band & (lab == OFF)).sum())}
R["coverage"] = {"unpainted_texels": int(bg_in.sum()), "unpainted_pct": 100 * bg_in.sum() / n_cov}
R["padding"] = {"band_px": 4, "padded_pct": 100 * (band & (lab != BG) & (lab != OFF)).sum() / max(band.sum(), 1)}
off_cols = rgb[off_in]
if len(off_cols):
    u, c = np.unique(off_cols, axis=0, return_counts=True)
    top = np.argsort(-c)[:8]
    R["palette"]["top_off_key_colours"] = [("#%02x%02x%02x" % tuple(u[i]), int(c[i])) for i in top]

# --- 4 speckles --------------------------------------------------------------------
valid = cov & (lab != OFF) & (lab != BG)
same = np.zeros((res, res), np.int8)
ncov = np.zeros((res, res), np.int8)
for dy in (-1, 0, 1):
    for dx in (-1, 0, 1):
        if dy == dx == 0:
            continue
        sl, sc = np.roll(lab, (dy, dx), (0, 1)), np.roll(valid, (dy, dx), (0, 1))
        same += (sc & (sl == lab)).astype(np.int8)
        ncov += sc.astype(np.int8)
speck = valid & (ncov >= 6) & (same <= 1)
R["speckles"] = {"isolated_texels": int(speck.sum())}

ref = None
if ref_path and ref_path.exists():
    ref = to_labels(load_png_rgb8(ref_path))

# --- 5 seams -------------------------------------------------------------------------
edges = {}
for t in range(len(V)):
    for k in range(3):
        a, b = V[t, k], V[t, (k + 1) % 3]
        key = (a, b) if a < b else (b, a)
        edges.setdefault(key, []).append((t, k if a < b else (k + 1) % 3, (k + 1) % 3 if a < b else k))
checked = mism = mism_excess = 0
mism_pairs = {}


def read(img, u):
    p_ = np.clip((u * res).astype(int), 0, res - 1)
    return img[p_[1], p_[0]]


for key, lst in edges.items():
    if len(lst) != 2:
        continue
    (ta, ia, ja), (tb, ib, jb) = lst
    if np.allclose(T[ta, ia], T[tb, ib], atol=1e-7) and np.allclose(T[ta, ja], T[tb, jb], atol=1e-7):
        continue  # not a seam
    ca, cb = T[ta].mean(0), T[tb].mean(0)
    for f in (0.2, 0.4, 0.6, 0.8):
        ua = T[ta, ia] * (1 - f) + T[ta, ja] * f
        ub = T[tb, ib] * (1 - f) + T[tb, jb] * f
        # step 1 texel into each triangle so we read its own side of the seam
        ua = ua + (ca - ua) / max(np.linalg.norm((ca - ua) * res), 1e-9)
        ub = ub + (cb - ub) / max(np.linalg.norm((cb - ub) * res), 1e-9)
        la, lb = read(lab, ua), read(lab, ub)
        if la in (OFF, BG) or lb in (OFF, BG):
            continue
        checked += 1
        if la != lb:
            mism += 1
            # a border that runs exactly along a seam is legitimate: the reference
            # disagrees there too.  Only count what the reference does not.
            if ref is None or read(ref, ua) == read(ref, ub):
                mism_excess += 1
                pair = tuple(sorted((S[la]["id"], S[lb]["id"])))
                mism_pairs[pair] = mism_pairs.get(pair, 0) + 1
R["seams"] = {"samples": checked, "disagree": mism,
              "seam_errors": mism_excess, "seam_error_pct": 100 * mism_excess / max(checked, 1),
              "note": "seam_errors excludes borders that the reference also places on the seam" if ref is not None
              else "no reference: every disagreement counted (borders that lie on a seam included)",
              "worst_pairs": sorted(mism_pairs.items(), key=lambda kv: -kv[1])[:6]}
log("seams checked")

# --- 6 symmetry (3D) --------------------------------------------------------------------
flat = P.reshape(-1, 3)
tree = BVHTree.FromPolygons([tuple(v) for v in flat], [(3 * i, 3 * i + 1, 3 * i + 2) for i in range(len(P))])


def uv_label(t, w):
    u = w @ T[t]
    p = np.clip((u * res).astype(int), 0, res - 1)
    return lab[p[1], p[0]]


def bary(p, tri):
    a, b, c = tri
    v0, v1, v2 = b - a, c - a, p - a
    d00, d01, d11 = v0 @ v0, v0 @ v1, v1 @ v1
    d20, d21 = v2 @ v0, v2 @ v1
    den = d00 * d11 - d01 * d01
    if abs(den) < 1e-30:
        return np.array([1 / 3, 1 / 3, 1 / 3])
    v = (d11 * d20 - d01 * d21) / den
    w = (d00 * d21 - d01 * d20) / den
    return np.clip(np.array([1 - v - w, v, w]), 0, 1)


area = 0.5 * np.linalg.norm(np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0]), axis=1)
nrm = np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0])
nrm /= np.linalg.norm(nrm, axis=1, keepdims=True) + 1e-20
cen = P.mean(1)
left = np.flatnonzero(cen[:, 0] > 0.0005)

# exact mirror pairing: vertex -> vertex at (-x, y, z), triangle -> triangle
vco = {}
nv = V.max() + 1
vpos = np.zeros((nv, 3))
vpos[V.ravel()] = P.reshape(-1, 3)
keyf = lambda p: (round(p[0], 6), round(p[1], 6), round(p[2], 6))  # noqa: E731
for vi in range(nv):
    vco[keyf(vpos[vi])] = vi
vmirror = np.array([vco.get(keyf(vpos[vi] * np.array([-1, 1, 1])), -1) for vi in range(nv)])
tri_of = {frozenset(map(int, V[t])): t for t in range(len(V))}
exact = 0


def mirror_sample(t, w):
    """Triangle + barycentrics of the mirror image of point (t, w)."""
    global exact
    mv = vmirror[V[t]]
    if (mv >= 0).all():
        j = tri_of.get(frozenset(map(int, mv)))
        if j is not None:
            order = [list(V[j]).index(m_) for m_ in mv]
            w2 = np.zeros(3)
            w2[order] = w
            exact += 1
            return j, w2
    p = (w @ P[t]) * np.array([-1, 1, 1])
    n = nrm[t] * np.array([-1, 1, 1])
    hit = tree.ray_cast(Vector(p + n * 0.0005), Vector(-n), 0.001)
    if hit[2] is None:
        hit = tree.find_nearest(Vector(p))
    if hit[2] is None:
        return None, None
    return hit[2], bary(np.array(hit[0]), P[hit[2]])


def near_labels(t, w):
    """Labels in the 3x3 texels around a surface sample (1-texel tolerance)."""
    u = w @ T[t]
    p = np.clip((u * res).astype(int), 1, res - 2)
    return set(lab[p[1] - 1:p[1] + 2, p[0] - 1:p[0] + 2].ravel().tolist())


w3 = np.array([1 / 3, 1 / 3, 1 / 3])
agree_tol_area = 0.0
agree_area = tot_area = 0.0
per = {}
for t in left:
    la = uv_label(t, w3)
    j, wj = mirror_sample(t, w3)
    if j is None:
        continue
    lb = uv_label(j, wj)
    if la in (OFF, BG) or lb in (OFF, BG):
        continue
    tot_area += area[t]
    ok = la == lb
    agree_area += area[t] * ok
    ok_tol = ok or (lb in near_labels(t, w3)) or (la in near_labels(j, wj))
    agree_tol_area += area[t] * ok_tol
    ok = ok_tol  # per-structure list below uses the tolerant result
    for l_ in {la, lb}:
        e = per.setdefault(S[l_]["id"], [0.0, 0.0])
        e[0] += area[t]
        e[1] += area[t] * (not ok)
R["symmetry"] = {"agreement_pct": 100 * agree_tol_area / max(tot_area, 1e-12),
                 "strict_agreement_pct": 100 * agree_area / max(tot_area, 1e-12),
                 "note": "agreement_pct allows 1 texel of tolerance (sub-texel sampling); strict compares single texels",
                 "exact_mirror_pairs_pct": 100 * exact / max(len(left), 1),
                 "least_symmetric": sorted(((k, round(100 * v[1] / v[0], 1)) for k, v in per.items() if v[0] > 0),
                                           key=lambda kv: -kv[1])[:8]}
log("symmetry checked")

# --- 7 UV overlap ----------------------------------------------------------------------
pid = ys.astype(np.int64) * res + xs
o = np.argsort(pid, kind="stable")
dup = pid[o][1:] == pid[o][:-1]
far = np.linalg.norm(pts[o][1:] - pts[o][:-1], axis=1) > 0.002
R["uv_overlap"] = {"overlapping_texels": int((dup & far).sum())}

# --- 8 reference comparison ----------------------------------------------------------------
diff = None
if ref is not None:
    m = cov & (ref != OFF) & (ref != BG)
    acc = (lab[m] == ref[m]).mean()
    reg_ids = {s["index"] for s in cfg["structures"] if s.get("region") == region}
    rm = m & (np.isin(ref, list(reg_ids)) | np.isin(lab, list(reg_ids)))
    ious = {}
    for i, s in S.items():
        a_, b_ = (lab == i) & m, (ref == i) & m
        u_ = (a_ | b_).sum()
        if u_:
            ious[s["id"]] = round(float((a_ & b_).sum() / u_), 3)
    R["reference"] = {"reference": str(ref_path), "texel_accuracy_pct": 100 * acc,
                      f"{region}_accuracy_pct": 100 * (lab[rm] == ref[rm]).mean() if rm.any() else None,
                      "mean_iou": float(np.mean(list(ious.values()))),
                      "lowest_iou": sorted(ious.items(), key=lambda kv: kv[1])[:8]}
    grey = (0.35 * rgb.astype(np.float32) + 0.65 * 60).astype(np.uint8)
    diff = np.where(cov[..., None], grey, 0).astype(np.uint8)
    diff[m & (lab != ref)] = (255, 0, 0)
    diff[off_in | bg_in] = (255, 0, 255)

# --- fix ------------------------------------------------------------------------------------
if fix_out:
    fixed = lab.copy()
    key_rgb = np.array([hex_to_rgb8(S[i]["colour"]) for i in sorted(S)], np.int16)
    key_idx = np.array(sorted(S))
    bad = np.argwhere(off_in)
    d = np.abs(rgb[off_in].astype(np.int16)[:, None, :] - key_rgb[None]).max(2)
    near = d.min(1) <= 8
    fixed[bad[near, 0], bad[near, 1]] = key_idx[d.argmin(1)[near]]
    snapped = int(near.sum())
    hole = cov & ((fixed == OFF) | (fixed == BG))
    filled = int(hole.sum())
    for _ in range(64):  # fill from neighbour majority (mode of 8-neighbourhood)
        if not hole.any():
            break
        cand = np.zeros((res, res, 8), np.uint8)
        for k, (dy, dx) in enumerate([(-1, -1), (-1, 0), (-1, 1), (0, -1), (0, 1), (1, -1), (1, 0), (1, 1)]):
            sh = np.roll(fixed, (dy, dx), (0, 1))
            cand[..., k] = np.where(np.isin(sh, [OFF, BG]), 0, sh)
        hy, hx = np.nonzero(hole)
        c = cand[hy, hx]
        best = np.zeros(len(hy), np.uint8)
        bestn = np.zeros(len(hy), int)
        for k in range(8):
            n = (c == c[:, k:k + 1]).sum(1) * (c[:, k] > 0)
            upd = n > bestn
            best[upd], bestn[upd] = c[upd, k], n[upd]
        ok = best > 0
        fixed[hy[ok], hx[ok]] = best[ok]
        hole[hy[ok], hx[ok]] = False
    # rebuild padding: clear outside coverage, grow 8 px
    fixed[~cov] = BG
    grown = cov.copy()
    for _ in range(8):
        add = np.zeros_like(fixed)
        for dy, dx in ((0, 1), (0, -1), (1, 0), (-1, 0)):
            sh, sg = np.roll(fixed, (dy, dx), (0, 1)), np.roll(grown, (dy, dx), (0, 1))
            take = ~grown & sg & (add == 0) & (sh != BG)
            add[take] = sh[take]
        grown |= add > 0
        fixed[add > 0] = add[add > 0]
    pal = np.zeros((256, 3), np.uint8)
    pal[BG] = hex_to_rgb8(cfg["background"])
    for i, s in S.items():
        pal[i] = hex_to_rgb8(s["colour"])
    save_png_rgb8(fix_out, pal[fixed])
    R["fix"] = {"output": fix_out, "snapped_near_key": snapped, "filled_from_neighbours": filled}

# --- report ---------------------------------------------------------------------------------
stem = map_path.stem
if diff is not None:
    save_png_rgb8(qa_dir / f"{stem}_diff.png", diff)
(qa_dir / f"{stem}_report.json").write_text(json.dumps(R, indent=1, default=float))


def verdict(ok):
    return "PASS" if ok else "FAIL"


lines = [f"# QA report: `{map_path.name}` ({model}, {res}px)", "",
         "| Check | Result | Status |", "|---|---|---|",
         f"| Exact key colours | {R['palette']['off_key_texels']} off-key texels ({R['palette']['off_key_pct']:.3f}%) | {verdict(R['palette']['off_key_texels'] == 0)} |",
         f"| Coverage | {R['coverage']['unpainted_texels']} unpainted texels | {verdict(R['coverage']['unpainted_texels'] == 0)} |",
         f"| Padding (4 px) | {R['padding']['padded_pct']:.1f}% of band filled | {verdict(R['padding']['padded_pct'] > 99)} |",
         f"| Speckles | {R['speckles']['isolated_texels']} isolated texels | {verdict(R['speckles']['isolated_texels'] < 50)} |",
         f"| UV seams | {R['seams']['seam_errors']}/{R['seams']['samples']} seam samples wrong ({R['seams']['seam_error_pct']:.2f}%) | {verdict(R['seams']['seam_error_pct'] < 0.5) if ref is not None else 'info (no reference: includes borders that lie on seams)'} |",
         f"| L/R symmetry (3D) | {R['symmetry']['agreement_pct']:.2f}% of surface agrees (strict {R['symmetry']['strict_agreement_pct']:.2f}%) | {verdict(R['symmetry']['agreement_pct'] > 99.5)} |",
         f"| UV overlap (mesh) | {R['uv_overlap']['overlapping_texels']} texels | {verdict(R['uv_overlap']['overlapping_texels'] < 20)} |"]
if "reference" in R:
    r = R["reference"]
    lines.append(f"| vs reference | {r['texel_accuracy_pct']:.2f}% texels match, mean IoU {r['mean_iou']:.3f}; {region}: {r[f'{region}_accuracy_pct']:.2f}% | info |")
lines += ["", "Details: " + json.dumps({k: R[k] for k in ('palette', 'seams', 'symmetry')}, default=float)[:1500]]
if "reference" in R:
    lines += ["", "Lowest IoU vs reference: " + ", ".join(f"{k} {v}" for k, v in R["reference"]["lowest_iou"])]
if "fix" in R:
    lines += ["", f"Fixed copy written to `{fix_out}`: {R['fix']['snapped_near_key']} texels snapped to key, "
              f"{R['fix']['filled_from_neighbours']} filled from neighbours."]
(qa_dir / f"{stem}_report.md").write_text("\n".join(lines) + "\n")
print("\n".join(lines[:12]))
log("report:", qa_dir / f"{stem}_report.md")
