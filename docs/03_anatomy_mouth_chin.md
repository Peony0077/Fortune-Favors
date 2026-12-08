# Anatomy notes for the trial area: mouth and chin

Where each border runs on an écorché head, and the mistakes rough maps usually
make there. "Superficial" = what you see on the sculpt; paint what is visible.

## Structures in the trial area (key ids in brackets)

| Structure | Origin → insertion | Visible as | Border rules |
|---|---|---|---|
| Orbicularis oris `orb_oris` | Sphincter around the mouth; fibres from modiolus and other lip muscles | The thick oval "lips" form, up to the base of the nose, down to the **mentolabial sulcus** | Outer border is the edge of the oval mass. Laterally it ends ~1 cm beyond the mouth corner at the **modiolus**, not in a fan. Midline (philtrum) is not a border – one structure. |
| Modiolus (not a separate ID) | Knot where 6–8 muscles meet, lateral to the mouth corner | Small dense node | All the converging borders (zyg. major, risorius, LAO, DAO, buccinator, orb. oris) should meet in a **point/small area** here, not cross each other. |
| Zygomaticus major `zyg_major` | Zygomatic bone (in front of the zygomaticotemporal suture) → modiolus | Diagonal band cheekbone → mouth corner | Parallel borders; narrows toward the modiolus. |
| Zygomaticus minor `zyg_minor` | Zygomatic bone (medial to major) → upper lip lateral part | Thin band medial to zyg. major | Ends in the upper lip, *above* the mouth corner. |
| Levator labii superioris `lls` | Infra-orbital margin (above the infraorbital foramen) → upper lip | Flat sheet below the eye | Lower border dives into orb. oris at the upper lip, between zyg. minor and LLSAN. |
| Levator labii sup. alaeque nasi `llsan` | Frontal process of maxilla → ala of nose + upper lip | Strip along the side of the nose | Splits: medial slip to the ala, lateral slip to the lip. |
| Levator anguli oris `lao` | Canine fossa of maxilla (below infraorbital foramen) → modiolus | Mostly deep; visible between LLS and zyg. major | Small visible patch; don't extend it over LLS. |
| Depressor septi nasi `depressor_septi` | Incisive fossa of maxilla → nasal septum | Small, under the columella | Tiny, paired, meets at the midline. |
| Risorius `risorius` | Parotid/masseteric fascia → modiolus | Thin horizontal band across the cheek | Very thin; often merged into the platysma in references. |
| Buccinator `buccinator` | Pterygomandibular raphe + alveolar processes at the molars → modiolus/orb. oris | Deep cheek wall, visible between masseter and the mouth corner muscles | Its anterior border disappears under orb. oris; posterior border at the anterior edge of masseter. |
| Depressor anguli oris `dao` | Oblique line of mandible (mental tubercle → below 1st molar) → modiolus | Triangle, broad base on the jaw line, apex at the mouth corner | **Superficial to** the lateral part of DLI – where they overlap, DAO wins. |
| Depressor labii inferioris `dli` | Oblique line of mandible, medial to DAO → lower lip | Quadrilateral between DAO and the midline | Medial borders of left and right DLI meet/diverge below the lip; the gap between them shows mentalis. |
| Mentalis `mentalis` | Incisive fossa of the mandible (below the lower incisors) → skin of the chin | Paired cones in the chin, between the DLIs | Deep but visible in the gap; borders converge downward. |
| Mandible `mandible` | — | Exposed bone below/around the mentalis and along the base | Mental protuberance and tubercles; border with DAO/DLI follows the oblique line. |
| Digastric (anterior belly) `digastric` | Digastric fossa of mandible → intermediate tendon at hyoid | Paired bands under the chin | Seen from below; border to mylohyoid between them. |
| Mylohyoid `mylohyoid` | Mylohyoid line → median raphe / hyoid | Floor of the mouth between the anterior bellies | Fill between the digastric bellies. |
| Masseter `masseter` | Zygomatic arch → angle/ramus of mandible | Thick block at the back of the cheek | Anterior border is a clear groove – easy, but must be symmetric. |
| Upper/lower teeth, maxilla | — | Visible in the open mouth / alveolar bone | Tooth/gum line follows the crowns; don't let lip colour spill onto teeth. |

(Platysma is omitted from this écorché, as in many art references; if the client's
model has it, it covers the DAO and the jaw line from below and must be painted
over them.)

## Typical errors in rough maps of this area

1. **Stair-stepped lip outline** – the orb. oris oval is the most-looked-at border
   on the head. It must be a smooth curve, mirrored exactly.
2. **Smeared modiolus** – each muscle's colour runs into the corner at its own
   angle and they overlap. Fix: decide the convergence point first, then draw
   each muscle to it.
3. **Wrong overlap order** – DLI painted over DAO, or LAO over LLS/zyg. major.
4. **Asymmetric mentalis/DLI** – easy to get unequal by a few texels; use
   Mirror X and check with the validator's symmetry list.
5. **Lip colour on teeth/gum** and **teeth colour inside the lip roll** – rotate
   into the mouth and repaint the inner lip edge.
6. **Specks** inside crevices (nasolabial region, under the chin) – a stray
   texel is a wrong ID; the speckle check finds them.

## Reference reading (open, artist-oriented)

* Wikipedia articles on each muscle (origins/insertions, used by Z-Anatomy).
* Z-Anatomy atlas (CC BY-SA 4.0) – the same 3D data this project is built on.
