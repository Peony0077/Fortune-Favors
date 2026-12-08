# Repainting an ID map by hand in Blender (5.0)

This is the part of the job that is **skill, not scripts**. The pipeline gives you
a realistic starting point (`*_idmap_rough.png`) and a way to measure the result;
the borders themselves are yours to paint.

## 0. Open the paint file

```
blender deliverables/ecorche_head/ecorche_head_paint.blend
```

It contains the delivery mesh, the canvas (`ecorche_head_idmap_paint.png`, a copy
of the rough map), AO/normal maps, the colour key as a palette, and a hidden
**Anatomy reference** collection (every source muscle/bone in its key colour).
To restart from scratch, delete `*_idmap_paint.png` and re-run
`scripts/04_paint_scene.py`.

## 1. Viewport set-up (do this once)

| Setting | Where | Why |
|---|---|---|
| Texture Paint mode | Mode menu (Ctrl+Tab) | |
| Solid shading → **Color: Texture**, Lighting: **Flat** | Viewport Shading popover | You see the raw canvas; colour pickers sample exact values |
| (alternative) Solid → Studio + **Cavity** on | same | See the grooves of the sculpt while painting |
| Material Preview | Z pie | Shows ID × AO – best for judging borders against forms |
| Color Management → View Transform **Standard** | Render Properties | Already set. AgX/Filmic changes how colours *look*, which misleads the eye-dropper |

## 2. Brush set-up (Blender 4.3+ stores brushes as assets – set by hand)

* Brush: **Paint Hard** (Essentials) or any paint brush with
  **Falloff → Constant** (hard edge).
* **Strength 1.0**, Blend **Mix**.
* Brush ▸ Advanced: **Anti-Aliasing off** (if present in your build).
* Options: **Occlude ✔, Backface Culling ✔, Normal Falloff ✗**, Bleed **8 px**,
  Dither **0** (already saved in the file).
* Symmetry: **Mirror X ✔** (header ▸ symmetry). The mesh is exactly symmetric,
  so a stroke on the left lands on the same anatomy on the right.
* Colour: click a swatch in **Color Palette** (`*_key`). Never mix colours, never
  use the colour wheel. Eye-dropper (S) is safe only in Solid/Texture/Flat view.
* Paint mask: **Face Selection Masking ✔** – the trial area faces are pre-selected,
  so you cannot accidentally paint outside the mouth/chin region.

## 3. Order of work (per region)

1. **Read the forms first.** Material Preview + rotate. Find the grooves where one
   belly meets another. Where there is no groove, decide the border from anatomy
   (see `03_anatomy_mouth_chin.md`) and the Anatomy reference objects.
2. **Check the reference anatomy.** Un-hide *Anatomy reference*, set the
   collection to **Wire** or object X-ray, or isolate one structure with
   Local View (Numpad /). This shows where the muscle really is under/over its
   neighbours.
3. **Draw the borders, not the areas.** Small radius (5–15 px), hard brush, follow
   the groove. Use **Stroke Method → Line** (straight borders) or **Curve**
   (Bézier strokes) for long smooth borders – much cleaner than freehand.
4. **Fill the interiors** with a big radius; occlusion protects the other side.
5. **Corners and crevices** (mouth corners, nostrils, under the chin): rotate so
   you look straight into them; if needed temporarily turn **Occlude** off with a
   tight face mask, or hide geometry (H / Alt+H).
6. **Midline:** paint paired structures to the midline with Mirror X on – the two
   halves meet exactly at x = 0.
7. **Save often:** Image ▸ Save (Alt+S in the Image Editor). PNG, RGB, 8-bit,
   **no alpha**. Saving the .blend does *not* save the image.

## 4. Check, fix, repeat

```
blender -b --factory-startup --python scripts/05_validate.py -- \
    ecorche_head deliverables/ecorche_head/ecorche_head_idmap_paint.png
```

Report: `deliverables/ecorche_head/qa/ecorche_head_idmap_paint_report.md`,
diff image `..._diff.png` (red = differs from the reference, magenta = off-key or
unpainted).

* **Off-key texels** – brush AA, a soft brush, or colour management. Run with
  `--fix OUT.png` to snap near-key colours (±8) and fill stray texels from their
  neighbours, then *look* at what it changed. `--fix` never moves a border.
* **Seams** – a seam error means one side of a UV seam was painted differently:
  repaint across the seam in 3D (not in the 2D image editor).
* **Symmetry** – usually a stroke made with Mirror X off. Repaint with it on.
* **vs reference** – the reference is computed from segmented anatomy; it is a
  strong guide, not gospel. If your border follows the sculpt better than the
  reference, keep yours and note why.

## 5. Render your result for the portfolio

```
blender -b --factory-startup --python scripts/06_render_views.py -- \
    ecorche_head deliverables/ecorche_head/previews/painted \
    deliverables/ecorche_head/ecorche_head_idmap_paint.png
blender -b --factory-startup --python scripts/07_compose_portfolio.py -- \
    ecorche_head deliverables/ecorche_head/previews/painted
```

## 6. Pitfalls that cost real jobs

* Painting with a soft brush "because it looks nicer" → thousands of invalid IDs.
* Viewing the map with Linear interpolation and judging the border from the
  blur. Use **Closest** (the paint material already does).
* Using the eye-dropper in Material Preview: you pick the *shaded* colour.
* Forgetting padding: the app shows thin background lines along seams.
* Editing in the 2D image editor across islands → seam mismatches.
* Re-exporting the OBJ "to fix something" – never deliver a changed mesh/UVs.

## Substance 3D Painter (if a client prefers it)

Same principles: one **fill layer per structure** with a black mask, paint the
mask with a hard brush (Hardness 1, no spacing jitter), polygon fill for big
areas, symmetry on, export the merged colour channel as 8-bit PNG with
**dilation** and without any filtering. Check the exported PNG with
`05_validate.py` exactly the same way.
