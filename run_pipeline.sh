#!/usr/bin/env bash
# Rebuild everything for one or more models:  ./run_pipeline.sh ecorche_head skull
# Needs: blender (4.2+; tested 5.0.1) on PATH, and the Z-Anatomy template extracted
# to data/raw/z-anatomy/extracted (see README "Getting the source data").
set -euo pipefail
cd "$(dirname "$0")"
ZA=data/raw/z-anatomy/extracted/Z-Anatomy/Startup.blend
B() { blender -b --factory-startup "$@" 2>&1 | grep -E '^\[ |^\||^#|MISSING|Error|Traceback|sheet|saved|canvas|trial mask|skipped' || true; }

[ $# -eq 0 ] && set -- ecorche_head skull
for M in "$@"; do
  echo "=== $M"
  python3 -I scripts/make_colour_key.py "config/$M.json"
  B --disable-autoexec "$ZA" --python scripts/01_extract_parts.py -- "$M"
  B --python scripts/02_build_model.py -- "$M"
  B --python scripts/03_label_map.py -- "$M" --variant reference
  B --python scripts/03_label_map.py -- "$M" --variant rough
  B --python scripts/04_paint_scene.py -- "$M"
  for V in reference rough; do
    B --python scripts/05_validate.py -- "$M" "deliverables/$M/${M}_idmap_$V.png"
  done
  mkdir -p "deliverables/$M/previews"
  for V in reference rough; do
    B --python scripts/06_render_views.py -- "$M" "deliverables/$M/previews/$V" "deliverables/$M/${M}_idmap_$V.png"
  done
  B --python scripts/07_compose_portfolio.py -- "$M"
done
