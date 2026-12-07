"""Maillages, pièces traversantes, et export 3MF du kit GOGOL."""
from collections import Counter
import math
import struct
import zipfile
from xml.sax.saxutils import escape
import numpy as np

TAU = math.tau
PCB = 6.4
DARK, GRAPHITE, GOLD, IVORY = "#20262D", "#536574", "#C89A63", "#E8E2D4"


def polar(r, a):
    return r * math.cos(a), r * math.sin(a)


def circle(r, n=96):
    return [polar(r, TAU * i / n) for i in range(n)]


def radial_regular(r, theta, n):
    return r * math.cos(math.pi / n) / math.cos((theta % (TAU / n)) - math.pi / n)


def involute(a):
    return math.tan(a) - a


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


def plate(bounds, holes, thickness=PCB):
    """Plaque à perçages traversants, avec sommets communs entre bandes."""
    x0, x1, y0, y1 = bounds
    grouped = {}
    for x, y, radius, n, angle in sorted(holes, key=lambda h: (h[1], h[0])):
        grouped.setdefault(round(y, 5), []).append((x, y, radius, n, angle))
    rows = list(grouped.values())
    branches = [[x0] + [(a[0] + b[0]) / 2 for a, b in zip(r, r[1:])] + [x1] for r in rows]
    levels = [y0] + [(max(h[1]+h[2] for h in a)+min(h[1]-h[2] for h in b))/2
                     for a,b in zip(rows,rows[1:])] + [y1]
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


def location_mesh(mesh, fn):
    result = Mesh()
    result.v = [fn(x, y, z) for x, y, z in mesh.v]
    result.f = mesh.f
    return result


def write_3mf(path, objects):
    """3MF Core. Une définition par pièce, réutilisée pour les instances."""
    unique = {}
    resolved = []
    for name, mesh, color, angle, offset in objects:
        key = name, color
        if key not in unique:
            unique[key] = (len(unique) + 2, mesh)
        idx = unique[key][0]
        if isinstance(angle, tuple):
            transform = (*angle, *offset)
        else:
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
