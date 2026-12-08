# QA report: `ecorche_head_idmap_rough_autofixed.png` (ecorche_head, 2048px)

| Check | Result | Status |
|---|---|---|
| Exact key colours | 0 off-key texels (0.000%) | PASS |
| Coverage | 831 unpainted texels | FAIL |
| Padding (4 px) | 98.8% of band filled | FAIL |
| Speckles | 7 isolated texels | PASS |
| UV seams | 3129/40769 seam samples wrong (7.67%) | FAIL |
| L/R symmetry (3D) | 97.74% of surface agrees (strict 93.78%) | FAIL |
| UV overlap (mesh) | 1 texels | PASS |
| vs reference | 96.12% texels match, mean IoU 0.813; mouth_chin: 91.29% | info |

Details: {"palette": {"off_key_texels": 0, "off_key_pct": 0.0, "off_key_in_padding": 0}, "seams": {"samples": 40769, "disagree": 4537, "seam_errors": 3129, "seam_error_pct": 7.674949103485491, "note": "seam_errors excludes borders that the reference also places on the seam", "worst_pairs": [[["neck_cut", "trapezius"], 158], [["frontal_bone", "sphenoid_bone"], 111], [["splenius_capitis", "trapezius"], 101], [["sphenoid_bone", "temporal_bone"], 86], [["cervical_vertebrae", "prevertebral"], 77], [["mandible", "mylohyoid"], 67]]}, "symmetry": {"agreement_pct": 97.73666620341837, "strict_agreement_pct": 93.77992159866817, "note": "agreement_pct allows 1 texel of tolerance (sub-texel sampling); strict compares single texels", "exact_mirror_pairs_pct": 99.8522979037664, "least_symmetric": [["llsan", 47.3], ["mentalis", 29.9], ["lls", 29.9], ["lateral_nasal_cartilage", 23.4], ["septal_cartilage", 23.0], ["omohyoid", 18.9], ["stylohyoid", 17.8], ["buccinator", 17.1]]}}

Lowest IoU vs reference: corrugator 0.0, llsan 0.498, sphenoid_bone 0.544, depressor_septi 0.553, buccinator 0.568, lls 0.609, mentalis 0.623, lateral_nasal_cartilage 0.663
