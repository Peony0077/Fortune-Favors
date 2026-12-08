#!/bin/sh
# Vercel "build": the site is static and pre-built by scripts/08_export_showcase.py,
# so this only fails the deploy if a file the page needs is missing.
set -e
for f in index.html before_after_mouth_chin.jpg; do test -s "$f" || { echo "missing $f"; exit 1; }; done
for m in ecorche_head skull; do
  for s in .json _geo.json _ref.png _rough.png _ao.jpg; do
    test -s "models/$m$s" || { echo "missing models/$m$s"; exit 1; }
  done
done
echo "Static site OK: $(du -sh models | cut -f1) of model files"
