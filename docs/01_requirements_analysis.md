# Requirements analysis – "Paint muscle and bone maps on two 3D anatomy models"

Every sentence of the job post, what it actually requires, and where this
project covers it.

## 1. What the client has and wants

| # | Phrase in the post | What it means in practice | Covered here by |
|---|---|---|---|
| R1 | *two anatomy models, an écorché head and a skull* | Two separate assets, two separate maps, two separate keys. The head is muscles **plus** exposed bone/cartilage; the skull is individual bones. | `config/ecorche_head.json` (62 structures), `config/skull.json` (16 bones) |
| R2 | *used in an app for artists* | Art-anatomy level, not surgical: the structures an artist draws (muscles of expression, masticatory, neck muscles, landmarks of bone). The map is presumably used to look up "what did the user tap/hover" → exact colours matter more than looks. | Structure list chosen at artist level; exact-colour QA check |
| R3 | *a flat colour map on its UVs* | An **ID map**: each texel holds one colour = one structure. No shading, no gradients, no anti-aliasing, no texture. Painted in the model's **existing UVs** – the mesh and UVs must not be changed. | All maps are flat; validator check 1 (exact key colours); painting is done on the client's OBJ as delivered |
| R4 | *says which muscle or bone every point of the surface belongs to* | **Complete coverage**: no unpainted texels anywhere inside the UV layout, including crevices (nostrils, between lips, behind the ear, under the jaw), plus padding past island edges so mip-maps don't pull in background at seams. | Validator checks 2 (coverage) and 3 (padding) |
| R5 | *The maps exist, but the borders are rough* | You start from their map, not from zero. Most of the work is **border correction**: stair-stepping, blur/AA pixels, wobble, wrong placement, asymmetry. | `*_idmap_rough.png` imitates this; `04_paint_scene.py` starts the canvas from it |
| R6 | *repainted cleanly in 3D* | Paint **on the model** (projection painting), not in the 2D UV layout – so borders are continuous across UV seams. | Blender Texture Paint setup; validator check 5 (seams) |
| R7 | *every border follows the sculpted forms* | Borders sit in the **grooves/edges of the sculpt** (where one muscle belly meets the next), not floating across a form. The normal and AO maps exist exactly so you can see those grooves. | Normal + AO maps baked and shown in the paint material; previews show AO |
| R8 | *… and the anatomy* | Where the sculpt has no groove (e.g. orbicularis oris → depressor labii inferioris), the border comes from **anatomical knowledge**: origins, insertions, fibre direction, overlap order. | `docs/03_anatomy_mouth_chin.md`; hidden "Anatomy reference" collection in the paint file |
| R9 | *the models (OBJ with normal and AO maps)* | Expect: OBJ (probably Y-up, maybe not centred), tangent-space normal map, AO map. Load them in Blender, check UVs/normals, don't re-export the mesh. | This project's deliverables have exactly that shape: `<model>.obj`, `_normal.png`, `_ao.png` |
| R10 | *today's maps to start from* | Use their map as the canvas; preserve what is already correct. | Canvas = copy of rough map |
| R11 | *a colour key with one exact colour per structure* | Colours are **IDs, not suggestions**. Off-by-one RGB (e.g. from colour management or brush AA) is a bug. Never introduce a colour that is not in the key. | `config/*_key.csv/.svg/.gpl`; palette in paint file; validator check 1 + `--fix` snapping |
| R12 | *You paint in Substance 3D Painter or Blender* | Either is accepted; you must say which. | Blender 5.0 (see `02_blender_painting_workflow.md`) |
| R13 | *send back one flat-colour PNG per model* | Deliverable = **PNG only**, same resolution as theirs, 8-bit RGB, sRGB, no alpha (unless their map has it), same UV layout. Not a .blend, not a .spp. | Saved as 8-bit RGB PNG; validator reads it as the client would |
| R14 | *good knowledge of head and neck anatomy* | Muscles of facial expression, mastication, suprahyoid/infrahyoid, SCM, trapezius, splenius, scalenes, levator scapulae; skull bones and sutures. | 62-structure head key, 16-bone skull key; anatomy notes |
| R15 | *experience painting on 3D models* | Projection painting, symmetry, masking, seam handling, colour management. | Paint scene + workflow doc |
| R16 | *patience with clean, symmetrical borders* | Borders smooth (no jaggies/specks), **left = right** mirrored, consistent across seams. | Validator checks 4 (speckles), 5 (seams), 6 (3D symmetry) |
| R17 | *paid trial on the mouth and chin* | The trial is scored on a **small, dense region**: orbicularis oris, modiolus convergence, DAO/DLI/mentalis, levators of the upper lip, buccinator, mandible/teeth. Quality there decides the rest. | `region: mouth_chin` tags, face mask `trial_mouth_chin`, region accuracy in reports, close-up renders |
| R18 | *If that goes well, the rest of the head, then the skull* | Three milestones: trial → full head → skull. Plan time accordingly; the skull is easier (bone borders = sutures, which are visible in the sculpt). | Both models built; skull map shows suture-following borders |
| R19 | *tell me which program you'd use and show me any anatomy work* | The application must contain: program choice + reasoning, and visible anatomy work. | `04_application_notes.md`, `deliverables/*/previews/` |

## 2. Implicit requirements (not written, but they will be checked)

* **Don't touch the mesh or UVs.** The app's lookups depend on the UV layout.
* **Exact colours survive saving.** Blender colour management (Filmic/AgX view
  transform, sRGB conversion of brush colours, dithering) can shift values by
  ±1. Always verify the saved PNG, not the viewport.
* **No anti-aliasing at borders.** A blended pixel between two IDs is a third,
  non-existent ID. Hard brush, AA off, Closest interpolation for viewing.
* **Padding / dilation** past UV island edges (8 px here) – otherwise texture
  filtering in the app shows background-coloured lines along seams.
* **Overlap rule**: where muscles overlap, paint the one that is visible on the
  sculpted surface (the most superficial), not the deeper one.
* **Midline handling**: paired structures meet at the midline (orbicularis oris,
  mentalis, frontalis) – that border must sit exactly on x = 0.

## 3. Questions to ask the client before the trial

1. Map resolution and bit depth of the delivered PNG – keep theirs exactly?
2. Are left and right sides the **same** colour (one ID per structure) or
   separate IDs? (This project assumes one colour per structure; the configs have
   a `split_sides` switch reserved for the other case.)
3. What colour is "no structure" (background/padding), and how many pixels of
   padding do they want?
4. Exact boundary of the trial area (e.g. from the base of the nose to the hyoid,
   back to the anterior border of masseter?).
5. Are tendons / aponeuroses / fascia separate structures or part of their muscle?
6. Inside of the mouth, nostrils, eyelid margins: painted as the nearest
   structure, or a dedicated colour?
7. Is the mesh exactly symmetric? (If not, symmetry is judged visually, and
   Blender's X-mirror painting is only approximate.)
8. Preferred file naming and whether they want a short change log per delivery.

## 4. What this practice project produces

| Item | Head | Skull |
|---|---|---|
| Delivery-style mesh (OBJ, UVs) | 106,488 tris, symmetric | 128,200 tris, symmetric |
| Normal + AO maps (2048²) | ✔ | ✔ |
| Colour key (CSV, SVG, GIMP palette) | 62 structures | 16 bones |
| "Today's map" (rough) to start from | ✔ | ✔ |
| Reference map (answer key) | ✔ | ✔ |
| Ready-to-paint Blender file | ✔ (trial mask on mouth/chin) | ✔ |
| QA validator + reports + diff images | ✔ | ✔ |
| Preview renders, before/after | ✔ | ✔ |
