"""List mesh objects in a .blend whose world bounds lie in a Z window.
Usage: blender -b --disable-autoexec FILE.blend --python inspect_blend.py -- OUT.tsv [zmin]
"""
import bpy, sys
from mathutils import Vector
argv = sys.argv[sys.argv.index("--") + 1:]
out = argv[0]
zmin = float(argv[1]) if len(argv) > 1 else -1e9
rows = []
for ob in bpy.data.objects:
    if ob.type != 'MESH':
        continue
    bb = [ob.matrix_world @ Vector(c) for c in ob.bound_box]
    lo = Vector((min(v.x for v in bb), min(v.y for v in bb), min(v.z for v in bb)))
    hi = Vector((max(v.x for v in bb), max(v.y for v in bb), max(v.z for v in bb)))
    colls = ",".join(c.name for c in ob.users_collection)
    rows.append((ob.name, colls, len(ob.data.vertices), *[round(x, 4) for x in (*lo, *hi)]))
with open(out, "w") as f:
    f.write("name\tcollections\tverts\tx0\ty0\tz0\tx1\ty1\tz1\n")
    for r in rows:
        f.write("\t".join(map(str, r)) + "\n")
print("WROTE", len(rows), "mesh objects")
