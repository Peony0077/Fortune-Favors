"""Stage 7: side-by-side "before / after" images for the portfolio.

    blender -b --python scripts/07_compose_portfolio.py -- MODEL [AFTER_PREFIX]

Combines deliverables/<model>/previews/rough_<view>.png (before) with
<AFTER_PREFIX>_<view>.png (default: previews/reference) for the trial views, and
writes deliverables/<model>/previews/before_after_<view>.png.
Render your own hand-painted map with 06_render_views.py (prefix e.g.
previews/painted) and pass that prefix to show YOUR result as "after".
"""
import sys
from pathlib import Path

import bpy
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import deliver_dir, script_args  # noqa: E402

args = script_args()
model = args[0]
pv = deliver_dir(model) / "previews"
after = Path(args[1]) if len(args) > 1 else pv / "reference"


def load(p):
    im = bpy.data.images.load(str(p))
    a = np.array(im.pixels[:], np.float32).reshape(im.size[1], im.size[0], 4)
    return a


for view in ("mouth_chin", "front", "three_quarter"):
    b, a = pv / f"rough_{view}.png", Path(f"{after}_{view}.png")
    if not (b.exists() and a.exists()):
        continue
    A, B = load(b), load(a)
    h, w = A.shape[:2]
    gap = 12
    out = np.ones((h, 2 * w + gap, 4), np.float32)
    out[..., :3] = 1.0
    out[:, :w] = A
    out[:, w + gap:] = B
    img = bpy.data.images.new("ba", out.shape[1], out.shape[0], alpha=True)
    img.pixels.foreach_set(out.ravel())
    img.filepath_raw = str(pv / f"before_after_{view}.png")
    img.file_format = "PNG"
    img.save()
    print("saved", img.filepath_raw)
