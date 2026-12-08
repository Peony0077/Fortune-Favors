"""Stage 8: export the models + maps as small web files for the showcase page.

    blender -b --factory-startup --python scripts/08_export_showcase.py -- ecorche_head skull [--with-painted]

--with-painted also publishes deliverables/<model>/<model>_idmap_paint.png as the
"Hand-painted" map. Only pass it once that canvas really has been painted by hand
(it starts as a copy of the rough map) and validated with 05_validate.py, whose
report is required. Without the flag the page shows no hand-painted option.

Writes showcase/models/<model>_geo.json (geometry, base64) + <model>.json, _ref.png, _rough.png, _ao.jpg.
Binary layout (little endian): Float32 position[n*3] (Y-up, centred),
Float32 normal[n*3], Float32 uv[n*2], Uint32 index[m*3].
Vertices are split wherever a UV seam needs it, so UVs are per vertex.
"""
import json
import shutil
import sys
from pathlib import Path

import bpy
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import ROOT, deliver_dir, load_config, load_delivery_mesh, script_args  # noqa: E402

out = ROOT / "showcase" / "models"
out.mkdir(parents=True, exist_ok=True)


def qa(model, variant):
    p = deliver_dir(model) / "qa" / f"{model}_idmap_{variant}_report.json"
    r = json.loads(p.read_text())
    d = {"off_key_pct": r["palette"]["off_key_pct"], "unpainted": r["coverage"]["unpainted_texels"],
         "padded_pct": r["padding"]["padded_pct"], "speckles": r["speckles"]["isolated_texels"],
         "seam_error_pct": r["seams"]["seam_error_pct"] if variant != "reference" else None,
         "symmetry_pct": r["symmetry"]["agreement_pct"]}
    if "reference" in r:
        d["match_pct"] = r["reference"]["texel_accuracy_pct"]
        d["match_region_pct"] = r["reference"]["mouth_chin_accuracy_pct"]
    return d


args = script_args()
with_painted = "--with-painted" in args
for model in [a for a in args if not a.startswith("--")]:
    cfg = load_config(model)
    m = load_delivery_mesh(model)
    P, T, V = m["P"], m["T"], m["V"]
    nv = V.max() + 1
    # smooth (area-weighted) vertex normals on the welded mesh
    fn = np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0])
    vn = np.zeros((nv, 3))
    for k in range(3):
        np.add.at(vn, V[:, k], fn)
    vn /= np.linalg.norm(vn, axis=1, keepdims=True) + 1e-20
    vpos = np.zeros((nv, 3))
    vpos[V.ravel()] = P.reshape(-1, 3)
    # split at UV seams: one output vertex per unique (vertex, uv)
    corner_v = V.ravel()
    corner_uv = T.reshape(-1, 2)
    keys = np.stack([corner_v, np.round(corner_uv[:, 0] * 1e6), np.round(corner_uv[:, 1] * 1e6)], 1).astype(np.int64)
    uniq, first, inv = np.unique(keys, axis=0, return_index=True, return_inverse=True)
    inv = inv.ravel()
    ov = corner_v[first]
    pos = vpos[ov]
    pos = np.stack([pos[:, 0], pos[:, 2], -pos[:, 1]], 1)  # Blender Z-up -> Y-up
    pos -= (pos.min(0) + pos.max(0)) / 2
    nrm = vn[ov]
    nrm = np.stack([nrm[:, 0], nrm[:, 2], -nrm[:, 1]], 1)
    uv = corner_uv[first]
    idx = inv.reshape(-1, 3).astype(np.uint32)
    blob = (pos.astype("<f4").tobytes() + nrm.astype("<f4").tobytes() +
            uv.astype("<f4").tobytes() + idx.astype("<u4").tobytes())
    # served as JSON (the host serves no .bin): {"b64": base64 of the layout above}
    import base64
    (out / f"{model}_geo.json").write_text(json.dumps({"b64": base64.b64encode(blob).decode("ascii")}))

    dd = deliver_dir(model)
    shutil.copyfile(dd / f"{model}_idmap_reference.png", out / f"{model}_ref.png")
    shutil.copyfile(dd / f"{model}_idmap_rough.png", out / f"{model}_rough.png")
    img = bpy.data.images.load(str(dd / f"{model}_ao.png"))
    img.scale(1024, 1024)
    img.filepath_raw = str(out / f"{model}_ao.jpg")
    img.file_format = "JPEG"
    bpy.context.scene.render.image_settings.quality = 85
    img.save()

    painted = False
    if with_painted:
        src = dd / f"{model}_idmap_paint.png"
        rep = dd / "qa" / f"{model}_idmap_paint_report.json"
        if not (src.exists() and rep.exists()):
            sys.exit(f"--with-painted: need {src.name} and its QA report (run 05_validate.py first)")
        shutil.copyfile(src, out / f"{model}_painted.png")
        painted = True

    meta = {
        "model": model, "title": cfg["title"], "verts": int(len(pos)), "tris": int(len(idx)),
        "map_size": cfg["map_size"], "bytes": len(blob),
        "key": [{"id": s["id"], "name": s["name"], "group": s["group"], "hex": s["colour"],
                 "trial": s.get("region") == "mouth_chin"} for s in cfg["structures"]],
        "painted": painted,
        "qa": {"reference": qa(model, "reference"), "rough": qa(model, "rough"),
               **({"painted": qa(model, "paint")} if painted else {})},
    }
    (out / f"{model}.json").write_text(json.dumps(meta, indent=1, ensure_ascii=False))
    print("exported", model, meta["verts"], "verts", meta["tris"], "tris", f"{len(blob) / 1e6:.1f} MB")

# static before/after image for the page (JPEG keeps it small)
ba = deliver_dir("ecorche_head") / "previews" / "before_after_mouth_chin.png"
if ba.exists():
    img = bpy.data.images.load(str(ba))
    _ = img.pixels[0]  # force the lazy load before re-saving
    img.filepath_raw = str(out.parent / "before_after_mouth_chin.jpg")
    img.file_format = "JPEG"
    img.save()
    print("exported before/after")
