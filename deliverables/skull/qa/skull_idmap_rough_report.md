# QA report: `skull_idmap_rough.png` (skull, 2048px)

| Check | Result | Status |
|---|---|---|
| Exact key colours | 100152 off-key texels (3.732%) | FAIL |
| Coverage | 285 unpainted texels | FAIL |
| Padding (4 px) | 83.0% of band filled | FAIL |
| Speckles | 0 isolated texels | PASS |
| UV seams | 321/27674 seam samples wrong (1.16%) | FAIL |
| L/R symmetry (3D) | 99.51% of surface agrees (strict 99.51%) | PASS |
| UV overlap (mesh) | 5 texels | PASS |
| vs reference | 95.62% texels match, mean IoU 0.849; mouth_chin: 92.84% | info |

Details: {"palette": {"off_key_texels": 100152, "off_key_pct": 3.7318446495582798, "off_key_in_padding": 62768, "top_off_key_colours": [["#001ed2", 1057], ["#005a96", 1051], ["#00965a", 1044], ["#00d21e", 1038], ["#1e00d2", 858], ["#5a0096", 858], ["#96005a", 849], ["#d2001e", 845]]}, "seams": {"samples": 27674, "disagree": 381, "seam_errors": 321, "seam_error_pct": 1.1599335115993352, "note": "seam_errors excludes borders that the reference also places on the seam", "worst_pairs": [[["sphenoid_bone", "temporal_bone"], 47], [["inferior_concha", "palatine_bone"], 41], [["lower_teeth", "upper_teeth"], 27], [["frontal_bone", "sphenoid_bone"], 26], [["occipital_bone", "parietal_bone"], 25], [["lacrimal_bone", "maxilla"], 23]]}, "symmetry": {"agreement_pct": 99.51407666825523, "strict_agreement_pct": 99.51407666825523, "note": "agreement_pct allows 1 texel of tolerance (sub-texel sampling); strict compares single texels", "exact_mirror_pairs_pct": 99.98419522063472, "least_symmetric": [["sphenoid_bone", 33.9], ["inferior_concha", 11.7], ["palatine_bone", 8.5], ["lacrimal_bone", 7.7], ["maxilla", 3.1], ["zygomatic_bone", 3.0], ["ethmoid_bone", 2.8], ["upper_teeth", 0.9]]}}

Lowest IoU vs reference: sphenoid_bone 0.252, lacrimal_bone 0.795, lower_teeth 0.802, ethmoid_bone 0.825, palatine_bone 0.829, upper_teeth 0.832, inferior_concha 0.853, nasal_bone 0.87
