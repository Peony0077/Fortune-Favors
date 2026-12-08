# Anatomy ID maps – écorché head & skull (Blender practice project)

A full rehearsal of a real freelance task: **repaint the flat-colour "which
muscle / which bone" maps of an écorché head and a skull so every border follows
the sculpted forms and the anatomy**, delivered as one flat-colour PNG per model
against a fixed colour key.

Built entirely from open anatomy data (Z-Anatomy / BodyParts3D) in Blender 5.0.

![Écorché head – reference ID map](deliverables/ecorche_head/previews/reference_sheet.png)
![Skull – reference ID map](deliverables/skull/previews/reference_sheet.png)

Trial area (mouth & chin): the rough starting map (left) vs. the computed reference map (right).
The reference is generated from segmented anatomy, not hand-painted – it is the target the hand-painted map is measured against:

![Mouth and chin before/after](deliverables/ecorche_head/previews/before_after_mouth_chin.png)

## What is in here

| | Écorché head | Skull |
|---|---|---|
| Structures in the key | 62 (muscles, aponeurosis, cartilage, bone, teeth, eyes) | 16 bones (+ teeth) |
| Delivery mesh | `deliverables/ecorche_head/ecorche_head.obj` – 106k tris, UVs, exactly symmetric | `deliverables/skull/skull.obj` – 128k tris |
| Normal / AO maps | `*_normal.png`, `*_ao.png` (2048²) | same |
| Colour key | `config/ecorche_head_key.{csv,svg}`, `.gpl` palette | `config/skull_key.*` |
| "Today's map" (rough, to start from) | `*_idmap_rough.png` | same |
| Reference map (answer key) | `*_idmap_reference.png` | same |
| Ready-to-paint Blender file | `*_paint.blend` (palette, mirror X, trial-area mask, hidden anatomy reference) | same |
| QA reports | `deliverables/*/qa/` | same |

Docs:

1. [Requirements analysis of the job post](docs/01_requirements_analysis.md) –
   every requirement, implicit ones, and questions for the client.
2. [Blender hand-painting workflow](docs/02_blender_painting_workflow.md)
3. [Anatomy notes: mouth & chin](docs/03_anatomy_mouth_chin.md)
4. [Application notes](docs/04_application_notes.md)

## Pipeline

```
Z-Anatomy .blend ──01 extract──▶ one OBJ per structure (world space)
                 ──02 build────▶ voxel-remesh to ONE sculpt-like surface, drop hidden
                                 inner shells, cut + cap the neck, make it exactly
                                 symmetric, low-poly + UVs, bake normal & AO, export OBJ
                 ──03 label────▶ per texel: 3D point → nearest anatomical part
                                 (mirrored query = exact L/R symmetry, 7-probe vote,
                                 despeckle, 8 px padding)   → reference ID map
                                 + a deliberately rough version (low-res, wobbly,
                                 blurred, asymmetric)       → "today's map"
                 ──04 paint────▶ ready-to-paint .blend
                 ──05 validate─▶ QA report + diff image (+ optional --fix)
                 ──06 render───▶ preview views / contact sheets
                 ──07 compose──▶ before/after images
```

Run everything (≈5 min on 8 CPU cores, no GPU needed):

```bash
./run_pipeline.sh                 # both models
./run_pipeline.sh ecorche_head    # one model
```

Validate any map (yours, the client's, a Substance export):

```bash
blender -b --factory-startup --python scripts/05_validate.py -- \
    ecorche_head path/to/map.png [--fix cleaned.png]
```

### QA results (2048² maps)

| Check | Head reference | Head rough | Skull reference | Skull rough |
|---|---|---|---|---|
| Exact key colours | ✅ 0 off-key | ❌ 9.0 % off-key | ✅ 0 | ❌ 3.7 % |
| Coverage (no unpainted texels) | ✅ | ❌ 827 | ✅ | ❌ 285 |
| Padding | ✅ 100 % | ❌ 77 % | ✅ 100 % | ❌ 83 % |
| Speckles | ✅ 7 | ✅ 0 | ✅ 25 | ✅ 0 |
| Seam errors vs. reference | – | ❌ 2.3 % | – | ❌ 1.2 % |
| L/R symmetry in 3D (1-texel tol.) | ✅ 99.98 % | ❌ 99.49 % | ✅ 99.99 % | ✅ 99.51 % |
| Match with reference (mouth & chin) | – | 82.8 % | – | 92.8 % |

The automatic `--fix` repairs the *technical* faults of the rough head map
(off-key pixels → 0) but symmetry falls to 97.7 % and seam errors rise to 7.7 %,
because filling blurred zones from neighbours places borders arbitrarily.
**Moving borders to the right place is the hand-painting job.**

## Interactive showcase (`showcase/`)

A static web page with a 3D viewer: rotate both models, compare the rough and
clean maps with a divider, inspect the flat UV map texel by texel, isolate the
mouth and chin, read the colour key and the QA results. Rebuild its files with
`scripts/08_export_showcase.py` (run by `run_pipeline.sh`).

* **Local preview / temporary link:** `showcase/serve_tunnel.sh` (Cloudflare
  quick tunnel; the address changes on every start).
* **Vercel:** import this repository and set

  | Setting | Value |
  |---|---|
  | Root Directory | `showcase` |
  | Framework Preset | Other |
  | Install Command | `echo 'Static site: no dependencies to install'` |
  | Build Command | `sh check_site.sh` (only checks the files are present) |
  | Output Directory | `.` |

  The same values are in `showcase/vercel.json`, so the defaults work once the
  Root Directory is set. Nothing is built on Vercel: Blender runs locally and
  the exported files are committed.
* A hand-painted map appears as an extra "Hand-painted" option once it exists:
  paint `deliverables/<model>/<model>_idmap_paint.png`, validate it with
  `05_validate.py`, then run `08_export_showcase.py -- <models> --with-painted`.

## Getting the source data

`data/raw/` is not in the repository (≈650 MB). To recreate it:

```bash
mkdir -p data/raw/z-anatomy && cd data/raw/z-anatomy
curl -L -o Z-Anatomy.zip https://github.com/Z-Anatomy/Models-of-human-anatomy/raw/master/Z-Anatomy.zip
python3 -c "import zipfile; zipfile.ZipFile('Z-Anatomy.zip').extractall('extracted')"
```

(BodyParts3D, which Z-Anatomy is based on, was also evaluated – see
`ATTRIBUTION.md` – but it has no facial or masticatory muscles.)

The .blend is opened with `--disable-autoexec`, so its embedded scripts never run.

## Design decisions worth knowing

* **One colour per structure, left = right.** Mirror painting stays usable; a
  `split_sides` switch is reserved in the configs if a client wants separate IDs.
* **Keys are stable.** `make_colour_key.py` keeps existing colours and gives new
  structures the colour farthest (CIELAB) from all others (min ΔE 19.9 head, 41 skull).
* **Symmetry is built into the mesh**: the low-poly half is shrink-wrapped and
  triangulated *before* mirroring, so every triangle has an exact mirror twin and
  the symmetry check is exact rather than approximate.
* **UVs**: Smart UV alone gave 3,000+ islands (26 % texture use). Small islands
  are merged into neighbours, re-unwrapped with ABF, overlaps detected by
  rasterisation and re-projected → ~125–190 charts, 52–64 % use, no overlaps.
* **Platysma, temporoparietalis and fasciae are left out** of the écorché so the
  muscles an artist studies (DAO, SCM, temporalis) are visible.
* Coordinates are kept in body space (metres, the head ~1.5 m above the origin);
  the OBJ is Y-up.

## Credits

Anatomy data: **Z-Anatomy** (CC BY-SA 4.0), based on **BodyParts3D**, © The
Database Center for Life Science, licensed under CC BY 4.0. All derived meshes,
maps and renders are CC BY-SA 4.0. See [ATTRIBUTION.md](ATTRIBUTION.md).
