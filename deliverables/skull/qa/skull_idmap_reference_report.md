# QA report: `skull_idmap_reference.png` (skull, 2048px)

| Check | Result | Status |
|---|---|---|
| Exact key colours | 0 off-key texels (0.000%) | PASS |
| Coverage | 0 unpainted texels | PASS |
| Padding (4 px) | 100.0% of band filled | PASS |
| Speckles | 25 isolated texels | PASS |
| UV seams | 730/31392 seam samples wrong (2.33%) | info (no reference: includes borders that lie on seams) |
| L/R symmetry (3D) | 99.99% of surface agrees (strict 99.61%) | PASS |
| UV overlap (mesh) | 5 texels | PASS |

Details: {"palette": {"off_key_texels": 0, "off_key_pct": 0.0, "off_key_in_padding": 0}, "seams": {"samples": 31392, "disagree": 730, "seam_errors": 730, "seam_error_pct": 2.3254332313965342, "note": "no reference: every disagreement counted (borders that lie on a seam included)", "worst_pairs": [[["sphenoid_bone", "temporal_bone"], 111], [["frontal_bone", "sphenoid_bone"], 109], [["occipital_bone", "temporal_bone"], 56], [["frontal_bone", "parietal_bone"], 43], [["lower_teeth", "upper_teeth"], 32], [["inferior_concha", "maxilla"], 30]]}, "symmetry": {"agreement_pct": 99.98653573963368, "strict_agreement_pct": 99.6122011767249, "note": "agreement_pct allows 1 texel of tolerance (sub-texel sampling); strict compares single texels", "exact_mirror_pairs_pct": 99.98419522063472, "least_symmetric": [["inferior_concha", 1.9], ["maxilla", 0.2], ["occipital_bone", 0.0], ["upper_teeth", 0.0], ["lower_teeth", 0.0], ["nasal_bone", 0.0], ["mandible", 0.0], ["vomer", 0.0]]}}
