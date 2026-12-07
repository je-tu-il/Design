"""GOGOL. Générateur des fichiers d'impression, Python 3 + NumPy."""
from collections import Counter
from fractions import Fraction
from pathlib import Path
import math
import json
import struct
from xml.sax.saxutils import escape
import zipfile

import numpy as np

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "Impression"
TAU = 2 * math.pi
PITCH = 54
OFFSET = 11.25
DIST = 29.25
BORE = 1.56
PCB = 6.4
THICK = 2.8
PLANES = (9.2, 14., 19., 23.8)
ALPHA = math.radians(25)
M_LOW = DIST * 2 / (18 + 45)
M_HIGH = DIST * 2 / (18 + 72)
SLACK = .16
DARK, GRAPHITE, GOLD, IVORY = "#20262D", "#536574", "#C89A63", "#E8E2D4"


def polar(r, a):
    return r * math.cos(a), r * math.sin(a)


def circle(r, n=96):
    return [polar(r, TAU * i / n) for i in range(n)]


def radial_regular(r, theta, n):
    return r * math.cos(math.pi / n) / math.cos((theta % (TAU / n)) - math.pi / n)


def involute(a):
    return math.tan(a) - a


def gear_data(teeth, module):
    pitch = module * teeth / 2
    root = pitch - 1.25 * module
    base = pitch * math.cos(ALPHA)
    tip = pitch + module
    r0 = max(root, base)
    profile = np.linspace(r0, tip, 11)
    flank = [
        (float(r), math.pi / (2 * teeth) - SLACK / 4 / pitch + involute(ALPHA)
         - involute(math.acos(min(1, base / r))))
        for r in profile
    ]
    root_angle = flank[0][1]
    if root < base:
        root_angle += min(.026, (base - root) / root * .36)
        flank.insert(0, (root, root_angle))
    step = TAU / teeth
    outline = []
    for tooth in range(teeth):
        a = step * tooth
        outline += [(a - angle, r) for r, angle in flank]
        outline.append((a, tip))
        outline += [(a + angle, r) for r, angle in reversed(flank)]
        outline += [(a + angle, root) for angle in np.linspace(root_angle, step - root_angle, 7)[1:-1]]
    return outline


class Mesh:
    def __init__(self):
        self.v, self.f, self._index = [], [], {}

    def vertex(self, point):
        key = tuple(round(float(x), 6) for x in point)
        if key not in self._index:
            self._index[key] = len(self.v)
            self.v.append(key)
        return self._index[key]

    def tri(self, a, b, c):
        ia, ib, ic = map(self.vertex, (a, b, c))
        if len({ia, ib, ic}) == 3:
            self.f.append((ia, ib, ic))

    def strip(self, a, b):
        for i in range(len(a)):
            j = (i + 1) % len(a)
            self.tri(a[i], a[j], b[j])
            self.tri(a[i], b[j], b[i])

    def validate(self, name):
        counts = Counter()
        for a, b, c in self.f:
            for i, j in ((a, b), (b, c), (c, a)):
                counts[tuple(sorted((i, j)))] += 1 if i < j else 1000
        v = np.asarray(self.v)
        a, b, c = v[np.asarray(self.f)].transpose(1, 0, 2)
        assert all(n == 1001 for n in counts.values()), (name, Counter(counts.values()))
        assert np.all(np.linalg.norm(np.cross(b - a, c - a), axis=1) > 1e-9), name
        assert np.sum(a * np.cross(b, c)) > 0, name

    def stl(self, filename):
        self.validate(filename.name)
        v = np.asarray(self.v, dtype="<f4")
        with filename.open("wb") as f:
            f.write(b"GOGOL | millimetres".ljust(80, b"\0"))
            f.write(struct.pack("<I", len(self.f)))
            for a, b, c in self.f:
                f.write(b"\0" * 12 + v[[a, b, c]].tobytes() + b"\0\0")


def annulus(mesh, outer, inner, center, height):
    """Perce la plaque en triangulant chaque secteur sans modifier son bord externe."""
    cx, cy = center
    bearing = lambda p: round(math.atan2(p[1] - cy, p[0] - cx) % TAU, 11)
    a, b = ({bearing(p): p for p in loop} for loop in (outer, inner))
    radial = sorted(set(a) | set(b))
    inner_rays = sorted(b)
    chord_index = -1
    for ray in radial:
        if ray in b:
            chord_index += 1
        else:
            p, q = b[inner_rays[chord_index]], b[inner_rays[(chord_index + 1) % len(inner_rays)]]
            vx, vy = q[0] - p[0], q[1] - p[1]
            ux, uy = polar(1, ray)
            distance = ((p[0] - cx) * vy - (p[1] - cy) * vx) / (ux * vy - uy * vx)
            b[ray] = cx + distance * ux, cy + distance * uy
    wall = [b[ray] for ray in radial]
    mesh.strip([(*p, height) for p in wall], [(*p, 0) for p in wall])
    limits = [i for i, ray in enumerate(radial) if ray in a]
    radial += radial + radial[:1]
    for start, stop in zip(limits, limits[1:] + [limits[0] + len(wall)]):
        points = [a[radial[start]], a[radial[stop]]] + [b[ray] for ray in radial[start:stop + 1][::-1]]
        for i, j, k in ears(points):
            mesh.tri(*((*points[n], height) for n in (i, j, k)))
            mesh.tri(*((*points[n], 0) for n in (k, j, i)))


def ring(levels, inner, angles=None, bore=None):
    mesh = Mesh()
    if angles is None:
        angles = [TAU * i / 360 for i in range(360)]
    shell = []
    for z, radius in levels:
        shell.append([(*polar(radius(a) if callable(radius) else radius, a),
                       z(a) if callable(z) else z) for a in angles])
    if bore is None:
        bore = [(levels[0][0], inner), (levels[-1][0], inner)]
    holes = [[(*polar(r(a) if callable(r) else r, a), h) for a in angles] for h, r in bore]
    for lo, hi in zip(shell, shell[1:]):
        mesh.strip(lo, hi)
    for lo, hi in zip(holes[1:], holes):
        mesh.strip(lo, hi)
    mesh.strip(holes[0], shell[0])
    mesh.strip(shell[-1], holes[-1])
    return mesh


def gear_mesh(teeth, module):
    outline = gear_data(teeth, module)
    mesh = Mesh()
    outer = [polar(r, a) for a, r in outline]
    sides = [[(*p, z) for p in outer] for z in (0, THICK)]
    mesh.strip(*sides)
    annulus(mesh, outer, circle(3.99, 6), (0, 0), THICK)
    return mesh


def plate(bounds, holes, thickness=PCB):
    """Plaque à perçages traversants, avec sommets communs entre bandes."""
    x0, x1, y0, y1 = bounds
    grouped = {}
    for x, y, radius, n, angle in sorted(holes, key=lambda h: (h[1], h[0])):
        grouped.setdefault(round(y, 5), []).append((x, y, radius, n, angle))
    rows = list(grouped.values())
    branches = [[x0] + [(a[0] + b[0]) / 2 for a, b in zip(r, r[1:])] + [x1] for r in rows]
    levels = [y0] + [(a[0][1] + b[0][1]) / 2 for a, b in zip(rows, rows[1:])] + [y1]
    seams = [branches[0]] + [sorted(set(a + b)) for a, b in zip(branches, branches[1:])] + [branches[-1]]
    mesh = Mesh()
    for j, row in enumerate(rows):
        for i, (cx, cy, r, n, ang) in enumerate(row):
            lo, hi = branches[j][i:i + 2]
            ylo, yhi = levels[j:j + 2]
            assert min(cx - lo, hi - cx, cy - ylo, yhi - cy) > r + .09, (cx, cy, r, bounds)
            below = [(x, ylo) for x in seams[j] if lo <= x <= hi]
            above = [(x, yhi) for x in seams[j + 1] if lo <= x <= hi][::-1]
            outer = below + above
            inner = [(cx + r * math.cos(ang + TAU * k / n), cy + r * math.sin(ang + TAU * k / n)) for k in range(n)]
            annulus(mesh, outer, inner, (cx, cy), thickness)
    perimeter = ([(x, y0) for x in seams[0]] + [(x1, y) for y in levels[1:]] +
                 [(x, y1) for x in seams[-1][-2::-1]] + [(x0, y) for y in levels[-2:0:-1]])
    mesh.strip([(*p, 0) for p in perimeter], [(*p, thickness) for p in perimeter])
    return mesh


def ears(points):
    cross = lambda a, b, c: (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])
    indices = list(range(len(points)))
    while len(indices) > 3:
        for j, b in enumerate(indices):
            a, c = indices[j - 1], indices[(j + 1) % len(indices)]
            if cross(points[a], points[b], points[c]) < 1e-8:
                continue
            if any(all(cross(points[s], points[t], points[d]) >= -1e-8 for s, t in ((a, b), (b, c), (c, a)))
                   for d in indices if d not in (a, b, c)):
                continue
            yield a, b, c
            indices.pop(j)
            break
        else:
            raise ValueError("Contour non triangulable")
    yield tuple(indices)


def extrude_polygon(points, thickness):
    mesh = Mesh()
    if sum(a[0] * b[1] - a[1] * b[0] for a, b in zip(points, points[1:] + points[:1])) < 0:
        points = points[::-1]
    bottom, top = [[(*p, z) for p in points] for z in (0, thickness)]
    mesh.strip(bottom, top)
    for i, j, k in ears(points):
        mesh.tri(top[i], top[j], top[k])
        mesh.tri(bottom[k], bottom[j], bottom[i])
    return mesh


def location_mesh(mesh, fn):
    result = Mesh()
    result.v = [fn(x, y, z) for x, y, z in mesh.v]
    result.f = mesh.f
    return result


def rotate_mesh(mesh, angle, offset):
    c, s = math.cos(angle), math.sin(angle)
    return location_mesh(mesh, lambda x, y, z: (x * c - y * s + offset[0],
                                                  x * s + y * c + offset[1], z + offset[2]))


def write_3mf(path, objects):
    """3MF Core. Une définition par pièce, réutilisée pour les instances."""
    unique = {}
    resolved = []
    for name, mesh, color, angle, offset in objects:
        key = name, color
        if key not in unique:
            unique[key] = (len(unique) + 2, mesh)
        idx = unique[key][0]
        c, s = math.cos(angle), math.sin(angle)
        transform = (c, s, 0, -s, c, 0, 0, 0, 1, *offset)
        resolved.append(f'<item objectid="{idx}" transform="' + ' '.join(f'{x:.8g}' for x in transform) + '"/>')
    colors = [DARK, GRAPHITE, GOLD, IVORY]
    xml = ['<?xml version="1.0" encoding="UTF-8"?>',
           '<model unit="millimeter" xml:lang="fr" xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02">',
           '<metadata name="Title">GOGOL | 100 étages</metadata><resources><basematerials id="1">']
    xml.extend(f'<base name="{name}" displaycolor="{color}FF"/>' for name, color in
               zip(("Ardoise", "Titane", "Champagne", "Ivoire"), colors))
    xml.append('</basematerials>')
    for (name, color), (idx, mesh) in unique.items():
        xml.append(f'<object id="{idx}" name="{escape(name)}" type="model" pid="1" pindex="{colors.index(color)}"><mesh><vertices>')
        xml.extend(f'<vertex x="{x:.6f}" y="{y:.6f}" z="{z:.6f}"/>' for x, y, z in mesh.v)
        xml.append('</vertices><triangles>')
        xml.extend(f'<triangle v1="{a}" v2="{b}" v3="{c}"/>' for a, b, c in mesh.f)
        xml.append('</triangles></mesh></object>')
    xml.extend(('</resources><build>', *resolved, '</build></model>'))
    with zipfile.ZipFile(path, 'w', zipfile.ZIP_DEFLATED, compresslevel=6) as archive:
        archive.writestr('[Content_Types].xml', '<?xml version="1.0" encoding="UTF-8"?><Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="model" ContentType="application/vnd.ms-package.3dmanufacturing-3dmodel+xml"/></Types>')
        archive.writestr('_rels/.rels', '<?xml version="1.0" encoding="UTF-8"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Target="/3D/3dmodel.model" Id="rel0" Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"/></Relationships>')
        archive.writestr('3D/3dmodel.model', '\n'.join(xml).encode())


def geometry(count):
    axes = [(-54., 0.)] + [(col * 54., row * 54.) for row in range(10)
                            for col in (range(10) if row % 2 == 0 else range(9, -1, -1))]
    axes = axes[:count + 1]
    stages = []
    for i, (a, b) in enumerate(zip(axes, axes[1:]), 1):
        x, y = [(u + v) / 2 for u, v in zip(a, b)]
        if a[1] == b[1]:
            y += OFFSET
        else:
            x += OFFSET if a[0] > 0 else -OFFSET
        stages.append((i, a, (x, y), b))
    return axes, stages


def marker_positions(axes, stages):
    radii = [(p, 24.1) for p in axes] + [(p, 22) for _, _, p, _ in stages]
    result = []
    for axis in axes[1:]:
        choices = [math.radians(a) for a in (-90, -65, -115, -45, -135, 90, -25, -155, 0, 180, 45, 135)]
        for angle in choices:
            dx, dy = polar(27, angle)
            foot = axis[0] + dx, axis[1] + dy
            if any(math.dist(foot, p) < r + 2.15 for p, r in radii):
                continue
            if any(math.dist(foot, p) < 5 for p, _ in result):
                continue
            if any(.00001 < abs(foot[1] - p[1]) < 3.5 for p in axes + [q for _, _, q, _ in stages] + [q for q, _ in result]):
                continue
            # Le bord le plus proche d'une jonction garde au moins 3,5 mm.
            if any(abs(foot[0] - (k * 54 - 17)) < 3.5 or abs(foot[1] - (k * 54 - 17)) < 3.5
                   for k in (2, 4, 6, 8)):
                continue
            result.append((foot, angle))
            break
        else:
            raise ValueError(("repère", axis))
    return result


def inventory():
    parts = {
        "01_Pignon_18_M093": (gear_mesh(18, M_LOW), GRAPHITE),
        "02_Roue_45_M093": (gear_mesh(45, M_LOW), GRAPHITE),
        "03_Pignon_18_M065": (gear_mesh(18, M_HIGH), IVORY),
        "04_Roue_72_M065": (gear_mesh(72, M_HIGH), IVORY),
    }
    outer_hex = lambda a: radial_regular(3.80, a, 6)
    inner_hex = lambda a: radial_regular(3.97, a, 6)
    for first in (9.2, 14, 19, 23.8):
        h = first - 8.05
        levels = [(0, 4.4), (.25, 4.55), (h, 4.55), (h, outer_hex),
                  (21.45, outer_hex), (21.75, 3.58), (24.65, 3.58), (24.75, 3.47)]
        parts[f"05_Moyeu_niveau_{first:g}"] = ring(levels, 1.74), DARK
    crank_levels = [(0, 4.4), (.25, 4.55), (1.15, 4.55), (1.15, outer_hex), (24.75, outer_hex)]
    parts["06_Moyeu_entree"] = ring(crank_levels, 1.74), DARK
    for distance in (2., 2.2, 2.9, 7.7, 11.8, 12.7, 17.5):
        parts[f"07_Entretoise_{distance:g}"] = ring([(0, 4.40), (distance, 4.40)], inner_hex), DARK
    parts["08_Rondelle_palier"] = ring([(0, 4.5), (1.5, 4.5)], 1.64), DARK
    parts["09_Capuchon_arret"] = ring([(0, 2.63), (.25, 2.8), (2.1, 2.8), (2.4, 2.5)], 1.46), DARK
    bore_fit = [(0, 3.94), (.48, 3.55), (3.3, 3.55)]
    parts["10_Coiffe_intermediaire"] = ring([(0, 4.4), (.25, 4.7), (2.85, 4.7), (3.3, 4.25)],
                                          None, bore=bore_fit), GRAPHITE
    # Dix index V. Le repère zéro est plus long.
    angles = np.arange(360) * TAU / 360
    def tick(angle, inside):
        cell = round(angle / (TAU / 10))
        diff = abs(angle - cell * TAU / 10)
        weight = max(0, 1 - diff / math.radians(4))
        if inside and cell % 10:
            return 3.3
        return 3.3 - .7 * weight

    dial = ring([(0, 13.4), (.40, 14.), (2.62, 14.), (3.3, 13.32),
                 (lambda a: tick(a, False), 12.85),
                 (lambda a: tick(a, True), 10.7),
                 (3.3, 9.65), (3.3, 4.25)], None, angles, bore_fit)
    parts["11_Cadran_10_index"] = dial, GOLD
    parts["12_Index_fixe"] = extrude_polygon([
        (-1.22, 0), (1.22, 0), (1.22, 6.40), (1.45, 6.40), (1.45, 36.15),
        (-1.65, 36.15), (-12.25, 33.35), (-7.50, 31.65), (-1.45, 32.10),
        (-1.45, 6.40), (-1.22, 6.40),
    ], 1.8), IVORY
    parts["13_Bras_manivelle"] = plate((-5.7, 23., -5.2, 5.2),
                                       [(0, 0, 3.99, 6, 0), (18., 0, 2.13, 36, 0)], 3.30), GOLD
    # Le bouton est un anneau vissé/collé sur un axe Ø4 x 17 mm.
    parts["14_Bouton_manivelle"] = ring([(0, 3.7), (.55, 4.6), (12.65, 4.6), (13.3, 3.75)], 2.10), GOLD
    parts["15_Jauge_percages"] = plate((0, 55, 0, 17),
        [(7 + 8 * i, 8.5, d / 2, 40, 0) for i, d in enumerate((2.92, 3.04, 3.16, 3.28, 3.48, 3.60))], 3.0), IVORY
    fixed = {"A": (9.2, ["01_Pignon_18_M093", "07_Entretoise_11.8", "04_Roue_72_M065", "07_Entretoise_2.9"]),
             "B": (14, ["04_Roue_72_M065", "07_Entretoise_2.2", "01_Pignon_18_M093", "07_Entretoise_7.7"]),
             "I": (None, ["01_Pignon_18_M093", "07_Entretoise_17.5"]),
             "F": (23.8, ["04_Roue_72_M065", "07_Entretoise_2.9"]),
             "f": (14, ["04_Roue_72_M065", "07_Entretoise_12.7"]),
             "a": (9.2, ["02_Roue_45_M093", "07_Entretoise_2", "03_Pignon_18_M065", "07_Entretoise_12.7"]),
             "b": (19, ["02_Roue_45_M093", "07_Entretoise_2", "03_Pignon_18_M065", "07_Entretoise_2.9"])}
    return parts, fixed


def phase_axis(stages):
    phases = [0.]
    idlers = []
    for _, a, c, b in stages:
        direction_1 = math.atan2(c[1] - a[1], c[0] - a[0])
        low_phase = direction_1 + math.pi + (18 * (direction_1 - phases[-1]) - math.pi) / 45
        direction_2 = math.atan2(b[1] - c[1], b[0] - c[0])
        high_phase = direction_2 + math.pi + (18 * (direction_2 - low_phase) - math.pi) / 72
        phases.append(high_phase % TAU)
        idlers.append(low_phase % TAU)
    return phases, idlers


def packages(parts, fixed, axes, stages, markers, demo=False):
    folder = OUT / ("01_Essai_2_etages" if demo else "02_Complet_100_etages")
    folder.mkdir(parents=True, exist_ok=True)
    elements = []
    counts = Counter()

    def component(name, pos, angle=0, tone=None):
        mesh, color = parts[name]
        counts[name] += 1
        elements.append((name, mesh, tone or color, angle, pos))

    holes = [(x, y, 1.52, 40, 0) for x, y in axes]
    holes += [(x, y, 1.52, 40, 0) for _, _, (x, y), _ in stages]
    holes += [(x, y, 1.58, 36, 0) for (x, y), _ in markers]
    phases, mid_phases = phase_axis(stages)
    for i, (x, y) in enumerate(axes):
        key = "I" if i == 0 else ("F" if i % 2 == 0 else "f") if i == len(stages) else ("B" if i % 2 else "A")
        first, sequence = fixed[key]
        component("08_Rondelle_palier", (x, y, PCB))
        component("06_Moyeu_entree" if first is None else f"05_Moyeu_niveau_{first:g}", (x, y, 8.05), phases[i])
        z = first if first is not None else 9.2
        for name in sequence:
            component(name, (x, y, z), phases[i])
            z += max(v[2] for v in parts[name][0].v)
        assert abs(z - 29.5) < 1e-5
        if i:
            (mx, my), bearing = markers[i - 1]
            component("11_Cadran_10_index", (x, y, 29.5), bearing, GOLD if i % 10 == 0 or demo else IVORY)
        else:
            component("13_Bras_manivelle", (x, y, 29.5))
            component("14_Bouton_manivelle", (x + 18, y, 32.8))
        component("09_Capuchon_arret", (x, y, 33.35))

    for (i, _, (x, y), _), phase in zip(stages, mid_phases):
        first, sequence = fixed["a" if i % 2 else "b"]
        component("08_Rondelle_palier", (x, y, PCB))
        component(f"05_Moyeu_niveau_{first:g}", (x, y, 8.05), phase)
        z = first
        for name in sequence:
            component(name, (x, y, z), phase)
            z += max(v[2] for v in parts[name][0].v)
        assert abs(z - 29.5) < 1e-5
        component("10_Coiffe_intermediaire", (x, y, 29.5))
        component("09_Capuchon_arret", (x, y, 33.35))

    marker_mesh = parts["12_Index_fixe"][0]
    standing = location_mesh(marker_mesh, lambda x, y, z: (x, .9 - z, y))
    for (x, y), a in markers:
        elements.append(("12_Index_fixe_monte", standing, IVORY, a, (x, y, 0)))
        counts["12_Index_fixe"] += 1

    if demo:
        xcuts, ycuts = [-78., 83.], [-34., 31.]
    else:
        xcuts = [-78.] + [k * PITCH - 17 for k in (0, 2, 4, 6, 8)] + [519.]
        ycuts = [-34.] + [k * PITCH - 17 for k in (2, 4, 6, 8)] + [521.]
    plates, print_plates = [], {}
    for iy, (y0, y1) in enumerate(zip(ycuts, ycuts[1:])):
        for ix, (x0, x1) in enumerate(zip(xcuts, xcuts[1:])):
            panel = [h for h in holes if x0 < h[0] < x1 and y0 < h[1] < y1]
            if not panel:
                continue
            margin = .19
            bounds = x0 + margin, x1 - margin, y0 + margin, y1 - margin
            # Les trous sont au même Y que le perçage le plus proche, ou sur une bande libre.
            for x, target in [(x0 + 6, y0 + 6), (x1 - 6, y1 - 6)]:
                options = {target, *(h[1] for h in panel), *np.arange(y0 + 4.5, y1 - 4.2, .5)}
                for y in sorted(options, key=lambda y: (abs(y - target), y)):
                    if not y0 + 4.1 < y < y1 - 4.1:
                        continue
                    if all((abs(y - h[1]) < .00001 or abs(y - h[1]) > 4.2)
                           and math.dist((x, y), h[:2]) > 7 for h in panel):
                        panel.append((x, y, 1.78, 40, 0))
                        break
                else:
                    raise ValueError(("Fixation", bounds, x, target))
            mesh = plate(bounds, panel)
            name = f"Socle_R{iy + 1:02}_C{ix + 1:02}"
            stl = location_mesh(mesh, lambda x, y, z: (x - bounds[0], y - bounds[2], z))
            stl.stl(folder / f"{name}.stl")
            print_plates[name] = stl
            elements.append((name, mesh, DARK, 0, (0, 0, 0)))
            plates.append({"nom": name, "x": bounds[0], "y": bounds[2], "l": bounds[1] - bounds[0],
                           "p": bounds[3] - bounds[2], "fixations": [[h[0], h[1]] for h in panel if h[2] == 1.78]})
    for name in counts:
        parts[name][0].stl(folder / f"{name}.stl")
    parts["15_Jauge_percages"][0].stl(folder / "15_Jauge_percages.stl")
    batches = print_batches(folder, parts, counts, print_plates, demo)
    file = ROOT / ("GOGOL_essai_2_etages.3mf" if demo else "GOGOL_assemblage_100.3mf")
    # Replace l'ensemble dans le quadrant positif des logiciels de visualisation.
    centered = [(n, m, color, angle, (x + 78, y + 34, z)) for n, m, color, angle, (x, y, z) in elements]
    write_3mf(file, centered)
    return counts, plates, batches


def verify_layout(axes, stages, markers):
    layers = [[] for _ in range(4)]
    for i, src, mid, dst in stages:
        p = 0 if i % 2 else 2
        assert math.isclose(math.dist(src, mid), DIST) and math.isclose(math.dist(mid, dst), DIST)
        layers[p] += [(src, 10 * M_LOW, i), (mid, 23.5 * M_LOW, i)]
        layers[p + 1] += [(mid, 10 * M_HIGH, i), (dst, 37 * M_HIGH, i)]
    gap = math.inf
    for layer in layers:
        for j, (a, r, s) in enumerate(layer):
            for b, rb, sb in layer[j + 1:]:
                if sb != s:
                    clearance = math.dist(a, b) - r - rb
                    assert clearance > .2, (a, b, s, sb, clearance)
                    gap = min(gap, clearance)
            for hub in axes + [p for _, _, p, _ in stages]:
                if hub != a:
                    assert math.dist(hub, a) > r + 4.56, (a, hub)
            for p, _ in markers:
                assert math.dist(p, a) > r + 1.74, (p, a)
    net = Fraction(1)
    for _ in stages:
        net *= Fraction(18, 45) * Fraction(18, 72)
    assert net == Fraction(1, 10 ** len(stages))
    return gap


def verify_mesh_pair(n1, n2, module):
    """Sur un pas, échantillonne les intersections des flancs dessinés."""
    def outline(n, offset, x):
        p = np.array([polar(r, a + offset) for a, r in gear_data(n, module)])
        p[:, 0] += x
        return p

    def edges(points, limit, greater):
        ends = np.roll(points, -1, axis=0)
        mask = np.maximum(points[:, 0], ends[:, 0]) >= limit if greater else np.minimum(points[:, 0], ends[:, 0]) <= limit
        return points[mask], ends[mask]

    def cross(a, b):
        return a[..., 0] * b[..., 1] - a[..., 1] * b[..., 0]

    for step, t in enumerate(np.linspace(0, TAU / n1, 181)):
        a, b = edges(outline(n1, t, 0), DIST - (n2 / 2 + 1) * module, True)
        c, d = edges(outline(n2, math.pi - math.pi / n2 - t * n1 / n2, DIST),
                     (n1 / 2 + 1) * module, False)
        a, b, c, d = a[:, None, :], b[:, None, :], c[None, :, :], d[None, :, :]
        c1, c2 = cross(b - a, c - a), cross(b - a, d - a)
        c3, c4 = cross(d - c, a - c), cross(d - c, b - c)
        intersect = (c1 * c2 < -1e-13) & (c3 * c4 < -1e-13)
        assert not np.any(intersect), (n1, n2, step, np.count_nonzero(intersect))
    p1, p2 = n1 * module / 2, n2 * module / 2
    functional = lambda r: math.sqrt((r + module) ** 2 - (r * math.cos(ALPHA)) ** 2)
    contact = (functional(p1) + functional(p2) - DIST * math.sin(ALPHA)) / (math.pi * module * math.cos(ALPHA))
    assert contact > 1
    return contact


def print_batches(folder, parts, inventory_counts, plates, demo):
    """Imbrication rectangulaire, jeux de 2 mm et bord libre de 3 mm."""
    dimension = 180.
    entries = []
    for name, info in plates.items():
        entries.append((name, info, DARK))
    for name, count in inventory_counts.items():
        mesh, tone = parts[name]
        if not demo and name == "11_Cadran_10_index":
            entries.extend([(name, mesh, IVORY)] * (count - 10) + [(name, mesh, GOLD)] * 10)
        else:
            entries.extend([(name, mesh, tone)] * count)
    entries.append(("15_Jauge_percages", *parts["15_Jauge_percages"]))
    items = []
    for name, mesh, tone in entries:
        v = np.asarray(mesh.v)
        x0, y0 = v.min(axis=0)[:2]
        x1, y1 = v.max(axis=0)[:2]
        items.append((x1-x0, y1-y0, x0, y0, name, mesh, tone))
    items.sort(key=lambda x: (max(x[0], x[1]), x[0] * x[1]), reverse=True)
    pages = []
    for width, depth, x0, y0, name, mesh, tone in items:
        rotations = [(width + 2, depth + 2, 0, x0, y0),
                     (depth + 2, width + 2, math.pi / 2, -(y0 + depth), x0)]
        # Pour le kit complet, un filament par plateau.
        options = [(min(fw-w, fh-h), max(fw-w, fh-h), p, x, y, w, h, a, xmin, ymin)
                   for p, (color, boxes, _) in enumerate(pages) if color == tone or demo
                   for x, y, fw, fh in boxes
                   for w, h, a, xmin, ymin in rotations if w <= fw + 1e-6 and h <= fh + 1e-6]
        if not options:
            pages.append((tone, [(2., 2., dimension - 4, dimension - 4)], []))
            w, h, a, xmin, ymin = rotations[0]
            assert w <= dimension - 4 and h <= dimension - 4, name
            options = [(0, 0, len(pages)-1, 2., 2., w, h, a, xmin, ymin)]
        _, _, p, x, y, w, h, a, xmin, ymin = min(options)
        color, free, placed = pages[p]
        placed.append((name, mesh, tone, a, (x+1-xmin, y+1-ymin, 0)))
        splits = []
        for bx, by, bw, bh in free:
            if x+w <= bx or bx+bw <= x or y+h <= by or by+bh <= y:
                splits.append((bx, by, bw, bh))
                continue
            splits += [(bx, by, x-bx, bh), (x+w, by, bx+bw-x-w, bh),
                       (bx, by, bw, y-by), (bx, y+h, bw, by+bh-y-h)]
        splits = sorted(set(r for r in splits if min(r[2:]) > 1e-6))
        free[:] = [(x, y, w, h) for x, y, w, h in splits if not any(
            bx <= x and by <= y and bx+bw >= x+w and by+bh >= y+h and (x, y, w, h) != (bx, by, bw, bh)
            for bx, by, bw, bh in splits)]
    listing = []
    batch_folder = folder / "Plateaux_180mm"
    batch_folder.mkdir(exist_ok=True)
    for i, (tone, _, contents) in enumerate(pages, 1):
        label = {DARK: "Ardoise", GOLD: "Champagne", IVORY: "Ivoire", GRAPHITE: "Titane"}[tone]
        if demo:
            label = "Essai"
        filename = f"{i:02d}_{label}.3mf"
        write_3mf(batch_folder / filename, contents)
        listing.append((filename, dict(sorted(Counter(n for n, *_ in contents).items()))))
    return listing


def main():
    OUT.mkdir(exist_ok=True)
    parts, fixed = inventory()
    contacts = [verify_mesh_pair(18, n, m) for n, m in ((45, M_LOW), (72, M_HIGH))]
    print("Rapports de conduite:", contacts)
    all_results = {}
    for count in (2, 100):
        axes, stages = geometry(count)
        markers = marker_positions(axes, stages)
        gap = verify_layout(axes, stages, markers)
        counts, plates, batches = packages(parts, fixed, axes, stages, markers, demo=count == 2)
        all_results[str(count)] = {
            "axes": axes, "stages": stages, "reperes": markers, "socles": plates,
            "quantites": dict(sorted(counts.items())),
            "ecart_min_roues_hors_prise_mm": gap if math.isfinite(gap) else None,
            "plateaux": batches, "rapports_conduite": contacts,
        }
        print(f"{count} étages, {len(axes) + len(stages)} axes, {len(plates)} panneaux, {sum(counts.values())} pièces, {len(batches)} plateaux")
    (ROOT / "implantation.json").write_text(json.dumps(all_results, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
