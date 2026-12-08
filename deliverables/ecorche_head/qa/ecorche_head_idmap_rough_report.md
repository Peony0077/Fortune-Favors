# QA report: `ecorche_head_idmap_rough.png` (ecorche_head, 2048px)

| Check | Result | Status |
|---|---|---|
| Exact key colours | 195055 off-key texels (8.978%) | FAIL |
| Coverage | 827 unpainted texels | FAIL |
| Padding (4 px) | 77.3% of band filled | FAIL |
| Speckles | 0 isolated texels | PASS |
| UV seams | 754/32845 seam samples wrong (2.30%) | FAIL |
| L/R symmetry (3D) | 99.49% of surface agrees (strict 99.49%) | FAIL |
| UV overlap (mesh) | 1 texels | PASS |
| vs reference | 90.10% texels match, mean IoU 0.734; mouth_chin: 82.81% | info |

Details: {"palette": {"off_key_texels": 195055, "off_key_pct": 8.978456858941724, "off_key_in_padding": 109207, "top_off_key_colours": [["#a09155", 488], ["#a03773", 487], ["#a0735f", 486], ["#a05569", 484], ["#913c41", 460], ["#7d8c2d", 459], ["#876437", 459], ["#9b144b", 458]]}, "seams": {"samples": 32845, "disagree": 1480, "seam_errors": 754, "seam_error_pct": 2.2956309940630235, "note": "seam_errors excludes borders that the reference also places on the seam", "worst_pairs": [[["neck_cut", "trapezius"], 51], [["splenius_capitis", "trapezius"], 38], [["frontal_bone", "sphenoid_bone"], 27], [["sphenoid_bone", "temporal_bone"], 26], [["lateral_nasal_cartilage", "septal_cartilage"], 24], [["splenius_capitis", "splenius_cervicis"], 22]]}, "symmetry": {"agreement_pct": 99.48876969365013, "strict_agreement_pct": 99.48876969365013, "note": "agreement_pct allows 1 texel of tolerance (sub-texel sampling); strict compares single texels", "exact_mirror_pairs_pct": 99.8522979037664, "least_symmetric": [["nasal_bone", 21.7], ["llsan", 19.3], ["lls", 19.1], ["septal_cartilage", 18.7], ["mentalis", 15.5], ["lateral_nasal_cartilage", 13.6], ["stylohyoid", 12.2], ["sphenoid_bone", 10.0]]}}

Lowest IoU vs reference: corrugator 0.0, llsan 0.319, sphenoid_bone 0.35, depressor_septi 0.365, buccinator 0.444, mentalis 0.447, lls 0.504, nasal_bone 0.523

Fixed copy written to `deliverables/ecorche_head/qa/ecorche_head_idmap_rough_autofixed.png`: 26095 texels snapped to key, 169787 filled from neighbours.
