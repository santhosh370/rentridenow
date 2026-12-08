"""Draws a side-view illustration for every demo vehicle into static/vehicles/.

Run once: python generate_images.py
Vehicles added later through the owner form use real uploaded photos instead.
"""
import os

from seed_data import VEHICLES, slug

ROOT = os.path.dirname(os.path.abspath(__file__))
DARK, STEEL, GLASS, LIGHT = "#1b1e23", "#8d949e", "#cfe3f2", "#ffe9a8"


def shade(hex_color, factor):
    h = hex_color.lstrip("#")
    r, g, b = (int(h[i:i + 2], 16) for i in (0, 2, 4))
    if factor < 1:
        r, g, b = (int(c * factor) for c in (r, g, b))
    else:
        r, g, b = (int(c + (255 - c) * (factor - 1)) for c in (r, g, b))
    return f"#{r:02x}{g:02x}{b:02x}"


def wheel(cx, cy, r):
    return (f'<path d="M{cx - r - 6},{cy} A{r + 6},{r + 6} 0 0 1 {cx + r + 6},{cy} Z" fill="{DARK}"/>'
            f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="#262a31"/>'
            f'<circle cx="{cx}" cy="{cy}" r="{r * 0.62:.1f}" fill="#d5d9de"/>'
            f'<circle cx="{cx}" cy="{cy}" r="{r * 0.46:.1f}" fill="#9aa1ab"/>'
            f'<circle cx="{cx}" cy="{cy}" r="{r * 0.14:.1f}" fill="#4b5058"/>')


def bike_wheel(cx, cy, r):
    return (f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="none" stroke="#262a31" stroke-width="9"/>'
            f'<circle cx="{cx}" cy="{cy}" r="{r - 7}" fill="none" stroke="#c4c9d0" stroke-width="2.5"/>'
            f'<circle cx="{cx}" cy="{cy}" r="{r * 0.6:.1f}" fill="none" stroke="#c4c9d0" stroke-width="1.5" stroke-dasharray="3 5"/>'
            f'<circle cx="{cx}" cy="{cy}" r="5" fill="#4b5058"/>')


CARS = {
    "sedan": dict(
        body="M36,168 L36,138 Q36,124 54,120 L112,110 L152,80 Q160,72 174,72 L248,72 Q262,72 272,82 L304,110 L352,118 Q372,122 372,140 L372,168 Z",
        glass=["M120,108 L154,84 L206,84 L206,108 Z", "M214,84 L248,84 Q256,84 262,90 L284,108 L214,108 Z"],
        wheels=(110, 298, 168, 30), door="M210,84 L210,160"),
    "suv": dict(
        body="M34,168 L34,126 Q34,112 52,108 L96,100 L112,64 Q116,56 128,56 L290,56 Q302,56 308,66 L328,100 L358,108 Q376,112 376,130 L376,168 Z",
        glass=["M122,98 L132,70 L196,70 L196,98 Z", "M204,70 L286,70 L300,98 L204,98 Z"],
        wheels=(110, 300, 168, 32), door="M200,70 L200,160"),
    "hatch": dict(
        body="M44,168 L44,100 Q44,86 62,82 L120,72 Q130,70 140,70 L252,70 Q266,70 276,80 L306,110 L350,118 Q368,122 368,140 L368,168 Z",
        glass=["M64,106 L70,88 L170,80 L170,106 Z", "M178,80 L250,80 Q258,80 264,86 L284,106 L178,106 Z"],
        wheels=(105, 298, 168, 29), door="M174,80 L174,160"),
}


def car(kind, color, bg=True):
    c = CARS[kind]
    w1, w2, cy, r = c["wheels"]
    parts = []
    if bg:
        parts.append('<rect width="400" height="240" fill="#eceff3"/>')
        parts.append(f'<circle cx="300" cy="90" r="120" fill="{color}" opacity=".10"/>')
        parts.append('<line x1="0" y1="212" x2="400" y2="212" stroke="#c9ced6" stroke-width="3" stroke-dasharray="26 18"/>')
    parts.append(f'<ellipse cx="205" cy="200" rx="165" ry="7" fill="#000" opacity="{.12 if bg else .35}"/>')
    parts.append(f'<path d="{c["body"]}" fill="{color}" stroke="{shade(color, .7)}" stroke-width="2" stroke-linejoin="round"/>')
    parts.extend(f'<path d="{g}" fill="{GLASS}" stroke="{shade(color, .7)}" stroke-width="2"/>' for g in c["glass"])
    parts.append(f'<path d="{c["door"]}" stroke="{shade(color, .7)}" stroke-width="2" fill="none"/>')
    parts.append(f'<rect x="40" y="156" width="330" height="12" fill="{shade(color, .62)}"/>')
    parts.append(f'<path d="M350,128 L368,131 L368,141 L350,138 Z" fill="{LIGHT}"/>')
    parts.append('<rect x="36" y="130" width="8" height="12" rx="2" fill="#d6453a"/>')
    parts.append(wheel(w1, cy, r) + wheel(w2, cy, r))
    return "".join(parts)


def bike(kind, color, bg=True):
    p = []
    if bg:
        p.append('<rect width="400" height="240" fill="#eceff3"/>')
        p.append(f'<circle cx="300" cy="90" r="120" fill="{color}" opacity=".10"/>')
        p.append('<line x1="0" y1="212" x2="400" y2="212" stroke="#c9ced6" stroke-width="3" stroke-dasharray="26 18"/>')
    p.append(f'<ellipse cx="200" cy="200" rx="150" ry="7" fill="#000" opacity="{.12 if bg else .35}"/>')
    dk = shade(color, .7)
    if kind == "scooter":
        p.append(bike_wheel(100, 170, 28) + bike_wheel(292, 170, 28))
        p.append(f'<path d="M56,164 L56,120 Q58,96 98,94 L184,98 L200,150 L196,164 Z" fill="{color}" stroke="{dk}" stroke-width="2"/>')
        p.append(f'<path d="M80,96 L176,98 L172,84 Q124,78 80,88 Z" fill="{DARK}"/>')
        p.append(f'<path d="M196,150 L240,150 L244,164 L196,164 Z" fill="{dk}"/>')
        p.append(f'<path d="M240,164 L252,98 L272,62 L288,66 L274,112 L266,164 Z" fill="{color}" stroke="{dk}" stroke-width="2"/>')
        p.append(f'<path d="M268,62 L292,54" stroke="{DARK}" stroke-width="6" stroke-linecap="round"/>')
        p.append(f'<path d="M278,70 L292,74 L284,84 Z" fill="{LIGHT}"/>')
        return "".join(p)

    p.append(bike_wheel(95, 164, 34) + bike_wheel(305, 164, 34))
    p.append(f'<path d="M95,164 L172,146" stroke="{DARK}" stroke-width="7" stroke-linecap="round"/>')
    p.append(f'<rect x="170" y="136" width="64" height="30" rx="6" fill="#2a2e35"/>')
    p.append(f'<path d="M122,160 L214,163 L238,156" stroke="{STEEL}" stroke-width="7" fill="none" stroke-linecap="round"/>')
    if kind == "sport":
        p.append(f'<path d="M70,126 L150,108 L196,104 L206,116 L120,134 Z" fill="{color}" stroke="{dk}" stroke-width="2"/>')
        p.append(f'<path d="M104,118 L178,100 L182,108 L112,126 Z" fill="{DARK}"/>')
        p.append(f'<path d="M150,112 L214,92 Q238,88 254,104 L282,128 L270,138 L226,138 L170,138 Z" fill="{color}" stroke="{dk}" stroke-width="2"/>')
        p.append(f'<path d="M246,98 L262,76 L274,84 L262,104 Z" fill="{GLASS}" opacity=".9"/>')
        p.append(f'<path d="M262,104 L305,164" stroke="{STEEL}" stroke-width="7" stroke-linecap="round"/>')
        p.append(f'<path d="M252,92 L270,88" stroke="{DARK}" stroke-width="6" stroke-linecap="round"/>')
        p.append(f'<path d="M278,104 L292,112 L282,118 Z" fill="{LIGHT}"/>')
    else:  # cruiser / standard
        p.append(f'<path d="M58,152 Q95,104 132,152" stroke="{color}" stroke-width="7" fill="none"/>')
        p.append(f'<path d="M96,126 Q124,114 156,122 L152,132 L100,136 Z" fill="{DARK}"/>')
        p.append(f'<path d="M150,110 Q186,86 232,104 Q246,112 240,128 L156,130 Z" fill="{color}" stroke="{dk}" stroke-width="2"/>')
        p.append(f'<path d="M244,112 L305,164" stroke="{STEEL}" stroke-width="7" stroke-linecap="round"/>')
        p.append(f'<path d="M272,142 Q305,118 338,152" stroke="{color}" stroke-width="6" fill="none"/>')
        p.append(f'<path d="M240,96 L258,84 L272,86" stroke="{DARK}" stroke-width="5" fill="none" stroke-linecap="round"/>')
        p.append(f'<circle cx="268" cy="108" r="13" fill="{LIGHT}" stroke="{STEEL}" stroke-width="3"/>')
    return "".join(p)


def sport_hero(color):
    """Side-profile sport bike used in hero carousel SVGs."""
    dk = shade(color, .68)
    p = [
        '<ellipse cx="200" cy="200" rx="150" ry="7" fill="#000" opacity=".35"/>',
        bike_wheel(95, 164, 34) + bike_wheel(305, 164, 34),
        '<path d="M95,164 L168,142" stroke="#1b1e23" stroke-width="8" stroke-linecap="round"/>',
        '<path d="M262,102 L305,164" stroke="#8d949e" stroke-width="7" stroke-linecap="round"/>'
        '<path d="M270,104 L312,160" stroke="#6b7280" stroke-width="3" stroke-linecap="round"/>',
        '<rect x="160" y="128" width="84" height="40" rx="8" fill="#2a2e35"/>'
        '<rect x="176" y="136" width="14" height="22" rx="3" fill="#3a3f48"/>'
        '<rect x="198" y="136" width="14" height="22" rx="3" fill="#3a3f48"/>',
        '<path d="M112,160 L206,166 L236,158" stroke="#aab0b9" stroke-width="8" fill="none" stroke-linecap="round"/>'
        '<path d="M206,166 L236,158" stroke="#6b7280" stroke-width="3" fill="none"/>',
        f'<path d="M58,124 Q60,116 74,114 L128,104 L176,98 Q204,86 236,92 L262,98 Q288,106 304,128 L296,136 L248,134 L196,138 L150,138 L100,134 L66,134 Q56,132 58,124 Z" fill="{color}" stroke="{dk}" stroke-width="2.5" stroke-linejoin="round"/>',
        '<path d="M104,114 L170,98 Q176,96 180,100 L182,106 L112,122 Z" fill="#1b1e23"/>',
        f'<path d="M196,112 Q222,104 252,112 Q262,120 250,128 L200,128 Z" fill="{shade(color, .85)}" opacity=".9"/>',
        '<path d="M248,92 L266,68 L282,76 L270,100 Z" fill="#cfe3f2" opacity=".92" stroke="#8aa6bd" stroke-width="1.5"/>',
        '<path d="M252,86 L276,80" stroke="#1b1e23" stroke-width="6" stroke-linecap="round"/>',
        '<path d="M286,112 Q302,114 306,126 L292,128 Z" fill="#ffe9a8" stroke="#c9a94a" stroke-width="1.5"/>',
        '<path d="M64,118 L52,122" stroke="#d6453a" stroke-width="6" stroke-linecap="round"/>',
    ]
    return "".join(p)


HERO_SLIDES = {
    ("Mahindra", "XUV700"),
    ("Mahindra", "Thar"),
    ("Kawasaki", "Ninja 400"),
    ("KTM", "Duke 390"),
}


def svg(inner):
    return f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 400 240" role="img">{inner}</svg>'


def write(path, inner):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w") as f:
        f.write(svg(inner))


if __name__ == "__main__":
    for v in VEHICLES:
        vtype, brand, model, color, kind = v[0], v[1], v[2], v[10], v[11]
        art = car(kind, color) if vtype == "Car" else bike(kind, color)
        write(os.path.join(ROOT, "static", "vehicles", f"{slug(brand, model)}.svg"), art)
        if (brand, model) in HERO_SLIDES:
            hero_art = car(kind, color, bg=False) if vtype == "Car" else sport_hero(color)
            write(os.path.join(ROOT, "static", "hero", f"{slug(brand, model)}.svg"), hero_art)
    write(os.path.join(ROOT, "static", "img", "hero-car.svg"), car("suv", "#e9ecef", bg=False))
    write(os.path.join(ROOT, "static", "img", "hero-bike.svg"), bike("sport", "#f5b301", bg=False))
    print("images written")
