"""Vue de présentation orthographique dérivée de l'implantation et des dentures."""
from pathlib import Path
import json
import math
import sys

from PIL import Image, ImageDraw, ImageFont

base = Path(__file__).resolve().parent / "kit"
sys.path.insert(0, str(base))
from generer import gear_data, polar, phase_axis, M_LOW, M_HIGH

data = json.loads((base / "implantation.json").read_text(encoding="utf8"))
scale = 2
image = Image.new("RGB", (1620 * scale, 1040 * scale), "#171b1e")
d = ImageDraw.Draw(image)
fonts = Path("C:/Windows/Fonts")


def point(p):
    return tuple(round(x * scale, 2) for x in p)


def txt(x, y, text, size, color, face="arial.ttf", anchor=None):
    d.text(point((x, y)), text, font=ImageFont.truetype(fonts / face, round(size * scale)), fill=color, anchor=anchor)


def poly(p, color, outline=None):
    d.polygon(list(map(point, p)), fill=color, outline=outline)


def line(p, color, width=1):
    d.line(list(map(point, p)), fill=color, width=round(width * scale))


def rect(bounds, **kw):
    d.rounded_rectangle(tuple(round(x * scale) for x in bounds), radius=14 * scale, **kw)


def paint(config, view, small=False):
    ox, oy, m = view
    def project(x, y, z=0):
        return (ox + m * (x + .34 * y), oy + m * (.13 * x + .65 * y - .90 * z))

    def shape_at(outline, x, y, z, color, shadow, thickness=2., outline_color=None):
        top = [project(x + a, y + b, z) for a, b in outline]
        under = [project(x + a, y + b, z - thickness) for a, b in outline]
        poly(under, shadow)
        for i in range(len(top)):
            j = (i + 1) % len(top)
            if top[i][0] > top[j][0]:
                poly((top[i], top[j], under[j], under[i]), shadow)
        poly(top, color, outline_color)

    def box(tile, z=PCB, tone="#303940"):
        x, y, w, h = (tile[k] for k in ("x", "y", "l", "p"))
        ring = ((0, 0), (w, 0), (w, h), (0, h))
        shape_at(ring, x, y, z, tone, "#1c2328", z, "#5a666d")

    cd = lambda r, n=54: [polar(r, math.tau * j / n) for j in range(n)]
    for tile in config["socles"]:
        box(tile)
    orientations, mids = phase_axis(config["stages"])
    circles = {(18, 0): gear_data(18, M_LOW), (45, 0): gear_data(45, M_LOW),
               (18, 1): gear_data(18, M_HIGH), (72, 1): gear_data(72, M_HIGH)}
    gear = []
    for i, a, b, c in config["stages"]:
        low, high = (9.2, 14) if i % 2 else (19, 23.8)
        gear.extend(((low, a, 18, 0, orientations[i-1]), (low, b, 45, 0, mids[i-1]),
                     (high, b, 18, 1, mids[i-1]), (high, c, 72, 1, orientations[i])))
    for z, (x, y), n, pair, bearing in sorted(gear, key=lambda g: (g[0], g[1][1], g[1][0])):
        teeth = [polar(r, a + bearing) for a, r in circles[n, pair]]
        colors = ("#738998", "#435561", "#899ba0") if pair == 0 else ("#c0beb0", "#727369", "#d4d1c2")
        shape_at(teeth, x, y, z+2.8, colors[0], colors[1], 2.8, colors[2])

    for i, _, (x, y), _ in config["stages"]:
        shape_at(cd(4.7, 24), x, y, 32.8, "#778d99", "#38464e")
        shape_at(cd(2.5, 24), x, y, 35.7, "#242a2e", "#141719")
    for i, (x, y) in enumerate(config["axes"]):
        if i == 0:
            arm = ((-5.7, -5.2), (23, -5.2), (23, 5.2), (-5.7, 5.2))
            shape_at(arm, x, y, 32.8, "#d1a574", "#7c5739", 3.3, "#dab38c")
            shape_at(cd(4.6), x + 18, y, 46.1, "#dbb282", "#9b6c45", 13.3, "#f2c491")
            shape_at(cd(2.8,24), x, y, 35.7, "#30383d", "#161d21")
            continue
        gold = i % 10 == 0 or small
        top, side, edge = ("#d3a674", "#84603f", "#f1c693") if gold else ("#d5d1c0", "#79766e", "#e8e3d5")
        shape_at(cd(14), x, y, 32.4, top, side, 2.9, edge)
        shape_at(cd(13.3), x, y, 32.8, top, side, .4, edge)
        p, angle = config["reperes"][i-1]
        for j in range(10):
            t = math.tau * j / 10 + angle
            u = polar(10.7 if j else 9.4, t)
            v = polar(13., t)
            line((project(x+u[0], y+u[1], 32.84), project(x+v[0], y+v[1], 32.84)),
                 "#6d573f" if gold else "#79766c", 1.2 if j == 0 else .75)
        shape_at(cd(2.8, 24), x, y, 35.7, "#252c30", "#151b1f")
        px, py = p
        ux, uy = polar(1, angle)
        tx, ty = -uy, ux
        flat = [(px + tx*t, py + ty*t) for t in (-.9, .9)]
        poly([project(*flat[0], 6.4), project(*flat[1], 6.4),
              project(*flat[1], 35.4), project(*flat[0], 35.4)], "#737370")
        poly([project(px-12.25*ux, py-12.25*uy, 33.35),
              project(px+1.1*tx, py+1.1*ty, 36.15),
              project(px-1.1*tx, py-1.1*ty, 36.15)], "#eee4cf")


PCB = 6.4
txt(66, 53, "G O G O L", 18, "#d9ae7d", "arialbd.ttf")
txt(64, 78, "Cent étages", 76, "#eee9de", "georgia.ttf")
txt(68, 180, "Réduction mécanique décimale", 23, "#b8bcc0")
txt(1550, 64, "10¹⁰⁰", 60, "#d9ae7d", "georgia.ttf", anchor="ra")
txt(1550, 136, "TOURS DE MANIVELLE", 15, "#b5babc", "arialbd.ttf", anchor="ra")
line(((65, 219), (1555, 219)), "#4d5355")
rect((63, 249, 1108, 938), fill="#1d2225", outline="#3c454b", width=scale)
rect((1135, 249, 1556, 938), fill="#1d2225", outline="#3c454b", width=scale)
txt(83, 270, "ASSEMBLAGE COMPLET", 14, "#e7be91", "arialbd.ttf")
txt(1155, 270, "PROTOTYPE · 2 ÉTAGES", 14, "#e7be91", "arialbd.ttf")
paint(data["100"], (238, 405, 1.18))
paint(data["2"], (1330, 450, 2.0), small=True)
line(((1155, 570), (1535, 570)), "#414a4e")
txt(1155, 602, "Deux engrènements", 27, "#eee9de", "georgia.ttf")
txt(1155, 650, "18 / 45  ×  18 / 72  =  1 / 10", 23, "#e5bb8a", "consola.ttf")
txt(1155, 710, "Cadrans ivoire et dizaines champagne", 17, "#b9bec0")
txt(1155, 745, "Manivelle, axes lisses et index fixes", 17, "#b9bec0")
txt(1155, 780, "Impression d’essai sur un plateau de 180 mm", 16, "#b9bec0")
txt(65, 966, "Vue de présentation d’après le modèle 3D", 17, "#aab0b1")
txt(1554, 966, "597 × 555 × 47 mm", 17, "#e2be99", "consola.ttf", anchor="ra")
image.resize((1620, 1040), Image.Resampling.LANCZOS).save(base / "Apercu_3D.png", optimize=True)
