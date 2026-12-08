"""Assign one exact, maximally distinct 8-bit sRGB colour to every structure.

Pure Python (no dependencies) so it runs with any python3:

    python3 scripts/make_colour_key.py config/ecorche_head.json

Colours already present in the config ("colour": "#rrggbb") are kept, so a
key, once issued, stays stable when structures are added.  New structures get
the candidate colour that is farthest (CIELAB ΔE76) from every colour already
in use, the background, and each other.  Also writes, next to the config:

    <model>_key.csv   id,name,group,hex,r,g,b   (hand to painters / the app)
    <model>.gpl       GIMP/Krita/Blender-importable palette
"""
import csv
import json
import sys
from pathlib import Path

FIXED = {"neck_cut": "#808080"}  # neutral grey for a non-anatomical cap


def srgb_to_lab(rgb):
    def lin(c):
        c /= 255.0
        return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4
    r, g, b = (lin(float(c)) for c in rgb)
    x = (0.4124 * r + 0.3576 * g + 0.1805 * b) / 0.95047
    y = 0.2126 * r + 0.7152 * g + 0.0722 * b
    z = (0.0193 * r + 0.1192 * g + 0.9505 * b) / 1.08883
    f = lambda t: t ** (1 / 3) if t > 0.008856 else 7.787 * t + 16 / 116
    fx, fy, fz = f(x), f(y), f(z)
    return 116 * fy - 16, 500 * (fx - fy), 200 * (fy - fz)


def dist(a, b):
    return sum((p - q) ** 2 for p, q in zip(a, b)) ** 0.5


def hex_to_rgb(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def main(cfg_path):
    cfg_path = Path(cfg_path)
    cfg = json.loads(cfg_path.read_text())
    structures = cfg["structures"]

    # Candidates: a 0..255 lattice, avoiding very dark colours (they read as
    # background/AO in the viewport) and greys (reserved for non-anatomy).
    levels = [0, 40, 80, 120, 160, 200, 240]
    cands = []
    for r in levels:
        for g in levels:
            for b in levels:
                if max(r, g, b) < 120:
                    continue
                if max(r, g, b) - min(r, g, b) < 60:
                    continue
                cands.append((r, g, b))

    used = [hex_to_rgb(cfg.get("background", "#000000"))]
    for s in structures:
        if s["id"] in FIXED:
            s["colour"] = FIXED[s["id"]]
        if "colour" in s:
            used.append(hex_to_rgb(s["colour"]))
    used_lab = [srgb_to_lab(c) for c in used]

    for s in structures:
        if "colour" in s:
            continue
        best = max(cands, key=lambda c: min(dist(srgb_to_lab(c), u) for u in used_lab))
        s["colour"] = "#%02x%02x%02x" % best
        used_lab.append(srgb_to_lab(best))
        cands.remove(best)

    # Sanity: unique colours.
    hexes = [s["colour"].lower() for s in structures]
    assert len(set(hexes)) == len(hexes), "duplicate colours in key"
    labs = [srgb_to_lab(hex_to_rgb(h)) for h in hexes]
    mind = min(dist(a, b) for i, a in enumerate(labs) for b in labs[i + 1:])

    cfg_path.write_text(json.dumps(cfg, indent=1, ensure_ascii=False) + "\n")
    stem = cfg_path.with_name(cfg["model"])
    with open(f"{stem}_key.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["id", "name", "group", "hex", "r", "g", "b"])
        for s in structures:
            w.writerow([s["id"], s["name"], s["group"], s["colour"], *hex_to_rgb(s["colour"])])
    with open(f"{stem}.gpl", "w") as f:
        f.write(f"GIMP Palette\nName: {cfg['model']}\nColumns: 8\n#\n")
        for s in structures:
            r, g, b = hex_to_rgb(s["colour"])
            f.write(f"{r:3d} {g:3d} {b:3d}\t{s['name']}\n")
    # SVG swatch sheet (renders on GitHub, prints cleanly)
    cols, cw, rh = 2, 360, 26
    rows = (len(structures) + cols - 1) // cols
    svg = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{cols * cw + 20}" height="{rows * rh + 50}" '
           f'font-family="Helvetica,Arial,sans-serif" font-size="13">',
           f'<rect width="100%" height="100%" fill="#fff"/>',
           f'<text x="10" y="24" font-size="16" font-weight="bold">Colour key – {cfg["title"]}</text>']
    for i, s in enumerate(structures):
        c, r = divmod(i, rows)
        x, y = 10 + c * cw, 40 + r * rh
        svg.append(f'<rect x="{x}" y="{y}" width="44" height="20" fill="{s["colour"]}" stroke="#333" stroke-width="0.5"/>')
        name = s["name"].replace("&", "&amp;")
        svg.append(f'<text x="{x + 52}" y="{y + 15}">{s["colour"]}  {name}</text>')
    svg.append("</svg>")
    Path(f"{stem}_key.svg").write_text("\n".join(svg))
    print(f"{cfg['model']}: {len(structures)} colours, min ΔE76 between any two = {mind:.1f}")


if __name__ == "__main__":
    for p in sys.argv[1:]:
        main(p)
