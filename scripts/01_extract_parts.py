"""Stage 1: pull the source meshes for every structure out of Z-Anatomy.

    blender -b --disable-autoexec data/raw/z-anatomy/extracted/Z-Anatomy/Startup.blend \
        --python scripts/01_extract_parts.py -- ecorche_head

Writes data/work/<model>/parts/<structure_id>.obj (world space, metres; both
sides merged) and parts_manifest.json recording which source objects were
found, so missing anatomy is visible rather than silent.
"""
import json
import sys
from pathlib import Path

import bpy
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import expand_sources, load_config, script_args, work_dir, write_obj  # noqa: E402

model = script_args()[0]
cfg = load_config(model)
out = work_dir(model) / "parts"
out.mkdir(exist_ok=True)
deps = bpy.context.evaluated_depsgraph_get()
manifest = {"model": model, "source": bpy.data.filepath, "structures": []}

for s in cfg["structures"]:
    names = expand_sources(s)
    found, missing = [], []
    all_v, all_f, off = [], [], 0
    for n in names:
        ob = bpy.data.objects.get(n)
        if ob is None or ob.type != "MESH":
            missing.append(n)
            continue
        ev = ob.evaluated_get(deps)
        me = ev.to_mesh()
        me.transform(ob.matrix_world)
        v = np.empty(len(me.vertices) * 3, dtype=np.float64)
        me.vertices.foreach_get("co", v)
        all_v.append(v.reshape(-1, 3))
        all_f += [tuple(i + off for i in p.vertices) for p in me.polygons]
        off += len(me.vertices)
        ev.to_mesh_clear()
        found.append(n)
    rec = {"id": s["id"], "found": found, "missing": missing}
    if found:
        verts = np.concatenate(all_v)
        write_obj(out / f"{s['id']}.obj", verts, all_f, name=s["id"])
        rec.update(verts=int(len(verts)), faces=len(all_f))
    manifest["structures"].append(rec)
    print(f"{s['id']:28s} found {len(found):2d} missing {len(missing)}")

(work_dir(model) / "parts_manifest.json").write_text(json.dumps(manifest, indent=1))
miss = [m for r in manifest["structures"] for m in r["missing"]]
print("MISSING SOURCES:", miss if miss else "none")
