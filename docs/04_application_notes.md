# Using this project in your application

## Be precise about what is yours

This project has two kinds of work in it, and the client will ask:

| Part | Who/what did it | How to describe it |
|---|---|---|
| Source anatomy (separate muscle/bone meshes) | Z-Anatomy / BodyParts3D (open data, CC BY-SA 4.0 / CC BY 4.0) | "built from the open Z-Anatomy atlas" |
| Single sculpt-style meshes, UVs, normal/AO bakes | Pipeline scripts in this repo | "I prepared test assets in the same format as yours" |
| Colour keys, rough "before" maps, reference maps | Pipeline scripts | "generated a reference/answer key from segmented anatomy" |
| QA validator (exact colours, coverage, seams, symmetry) | Scripts in this repo | "I check every delivery automatically before sending" |
| **Hand-repainted mouth & chin** | **You – only once you have done it** | "repainted the mouth and chin by hand in Blender, starting from the rough map" |

Do the hand painting of the trial area (`docs/02_blender_painting_workflow.md`)
before you apply, render it (`06_render_views.py` → `07_compose_portfolio.py`
with your `painted` prefix), and attach **your** before/after – not the
reference-map image. The reference renders are fine to show as "how I check
borders", but don't present them as painted by hand.

## Draft answer (edit to fit; keep it short)

> Program: **Blender** (Texture Paint, projection painting on the model with X
> symmetry, a hard constant brush with anti-aliasing off, and your key loaded as
> a palette). I'm also comfortable doing it in Substance Painter if you prefer.
>
> Before every delivery I run a validation script on the PNG: every texel is an
> exact key colour, nothing inside the UVs is left unpainted, padding past the
> island edges, both sides of every UV seam match, and left/right borders are
> symmetric (checked in 3D on the mesh).
>
> Anatomy work: I set up the same task on an open-source écorché head (62
> structures) and skull (16 bones) – OBJ + normal + AO maps, a colour key, and a
> rough starting map – and repainted the mouth and chin by hand.
> Before/after and QA report attached: [images], [report].
>
> For the trial I'd want to confirm: map resolution, whether left/right share a
> colour, the background/padding colour, and where exactly the mouth/chin area
> ends.

## What to attach

* `deliverables/ecorche_head/previews/before_after_mouth_chin.png` (your painted version)
* `deliverables/ecorche_head/previews/<yours>_sheet.png`
* `deliverables/skull/previews/reference_sheet.png` (bones follow the sutures)
* `deliverables/ecorche_head/qa/<your map>_report.md` (shows you check your own work)
* `config/ecorche_head_key.svg` (shows how you organise a key)

Credit the data source in the images or the message:
"Anatomy data: Z-Anatomy (CC BY-SA 4.0), based on BodyParts3D © DBCLS (CC BY 4.0)."
