# QA report: `ecorche_head_idmap_reference.png` (ecorche_head, 2048px)

| Check | Result | Status |
|---|---|---|
| Exact key colours | 0 off-key texels (0.000%) | PASS |
| Coverage | 0 unpainted texels | PASS |
| Padding (4 px) | 100.0% of band filled | PASS |
| Speckles | 7 isolated texels | PASS |
| UV seams | 2089/41524 seam samples wrong (5.03%) | info (no reference: includes borders that lie on seams) |
| L/R symmetry (3D) | 99.98% of surface agrees (strict 99.09%) | PASS |
| UV overlap (mesh) | 1 texels | PASS |

Details: {"palette": {"off_key_texels": 0, "off_key_pct": 0.0, "off_key_in_padding": 0}, "seams": {"samples": 41524, "disagree": 2089, "seam_errors": 2089, "seam_error_pct": 5.030825546671804, "note": "no reference: every disagreement counted (borders that lie on a seam included)", "worst_pairs": [[["neck_cut", "trapezius"], 351], [["neck_cut", "scm"], 116], [["frontal_bone", "sphenoid_bone"], 108], [["levator_scapulae", "neck_cut"], 61], [["neck_cut", "splenius_capitis"], 56], [["sphenoid_bone", "temporal_bone"], 49]]}, "symmetry": {"agreement_pct": 99.98487973835987, "strict_agreement_pct": 99.0945276655672, "note": "agreement_pct allows 1 texel of tolerance (sub-texel sampling); strict compares single texels", "exact_mirror_pairs_pct": 99.8522979037664, "least_symmetric": [["hyoid", 1.6], ["mylohyoid", 0.7], ["neck_cut", 0.3], ["occipital_bone", 0.1], ["trapezius", 0.1], ["galea", 0.0], ["cervical_vertebrae", 0.0], ["septal_cartilage", 0.0]]}}
