from collections import Counter, defaultdict
from itertools import product
from pathlib import Path
from math import cos, sin, pi
from struct import pack
from zipfile import ZipFile, ZIP_DEFLATED
import xml.etree.ElementTree as ET
import numpy as np

ROOT = Path(__file__).resolve().parent
OUTPUT = ROOT / "kit"
OUTPUT.mkdir(exist_ok=True)


def rect_mesh(add, subtract=()):
    coordinates = [
        sorted({box[2 * axis + end] for box in (*add, *subtract) for end in (0, 1)})
        for axis in range(3)
    ]
    indices = [{value: i for i, value in enumerate(values)} for values in coordinates]

    def cells(box):
        return product(*(range(indices[a][box[2*a]], indices[a][box[2*a+1]]) for a in range(3)))

    filled = {cell for box in add for cell in cells(box)}
    filled.difference_update(cell for box in subtract for cell in cells(box))
    vertices, faces, lookup = [], [], {}
    for cell in sorted(filled):
        for axis, sign in product(range(3), (-1, 1)):
            neighbor = list(cell)
            neighbor[axis] += sign
            if tuple(neighbor) in filled:
                continue
            corners = []
            for u, v in ((0, 0), (1, 0), (1, 1), (0, 1)):
                point = list(cell)
                point[axis] += (sign == 1)
                point[(axis + 1) % 3] += u
                point[(axis + 2) % 3] += v
                key = tuple(point)
                if key not in lookup:
                    lookup[key] = len(vertices)
                    vertices.append(tuple(coordinates[i][point[i]] for i in range(3)))
                corners.append(lookup[key])
            if sign < 0:
                corners.reverse()
            a, b, c, d = corners
            faces.extend(((a, b, c), (a, c, d)))
    return vertices, faces


def end_cap():
    # Cup printed flat face down. The screw threads into the square pilot by hand.
    sides = 64
    profile = [(0.0, 5.40, False), (0.2, 5.55, False), (6.0, 5.55, False),
               (6.0, 1.80, True), (2.0, 1.80, True)]
    vertices, faces = [], []
    for z, value, square in profile:
        for i in range(sides):
            angle = 2 * pi * i / sides
            x, y = cos(angle), sin(angle)
            radius = value / max(abs(x), abs(y)) if square else value
            vertices.append((x * radius, y * radius, z))
    for ring in range(len(profile) - 1):
        for i in range(sides):
            j = (i + 1) % sides
            a, b = ring * sides + i, ring * sides + j
            c, d = (ring + 1) * sides + j, (ring + 1) * sides + i
            faces.extend(((a, b, c), (a, c, d)))
    for ring, ascending in ((0, False), (len(profile) - 1, True)):
        center = len(vertices)
        vertices.append((0, 0, profile[ring][0]))
        for i in range(sides):
            a, b = ring * sides + i, ring * sides + (i + 1) % sides
            faces.append((center, a, b) if ascending else (center, b, a))
    return vertices, faces


base_add = [(0, 136, 0, 112, 0, 5),
            (5, 14, 16, 22, 5, 8.5), (122, 131, 16, 22, 5, 8.5),
            (21, 26, 63, 73, 5, 8)]
base_sub = []
for x in (36, 100):
    base_add.append((x - 7, x + 7, 94, 109, 5, 16))
    base_sub.extend([
        (x - 2.25, x + 2.25, 93, 110, 8.75, 13.25),
        (x - 3.675, x + 3.675, 99.8, 103.4, 6.75, 17),
    ])
for x in (7.5, 128.5):
    base_sub.extend([
        (x - 2.3, x + 2.3, 61.7, 66.3, -1, 6),
        (x - 4.2, x + 4.2, 60.325, 67.675, -1, 3.25),
    ])

# Flat face on the print bed. In use, turn this piece over along its long axis.
# Its assembled coordinate along the short axis is y = 86 - print_y.
press_add = [(3, 133, 44, 56, 0, 8.5)]
for x1, x2 in ((3, 15), (121, 133)):
    press_add.extend([(x1, x2, 0, 44, 0, 8.5), (x1, x2, 0, 8, 8.5, 11.7)])
for x1, x2 in ((29, 48), (88, 107)):
    press_add.append((x1, x2, 45, 55, 8.5, 9.5))
press_sub = [(x - 2.55, x + 2.55, 19.1, 24.9, -1, 9) for x in (7.5, 128.5)]

zero_add = [(14.6, 121.4, 13, 22, 0, 2.6),
            (5.5, 17.5, 22, 27, 0, 2.6),
            (118.5, 130.5, 22, 27, 0, 2.6)]

MODELS = [
    ("01_Socle", rect_mesh(base_add, base_sub), (0, 0, 0)),
    ("02_Presse_regle", rect_mesh(press_add, press_sub), (-3, 0, 0)),
    ("03_Cale_zero", rect_mesh(zero_add), (-5.5, -13, 0)),
    ("04_Patin_M4_imprimer_2x", end_cap(), (5.55, 5.55, 0)),
]


def validate(name, mesh):
    verts, triangles = mesh
    rounded = np.asarray(verts, dtype=np.float32).astype(float)
    assert len(set(map(tuple, rounded))) == len(verts), name
    points = rounded[triangles]
    normals = np.cross(points[:, 1] - points[:, 0], points[:, 2] - points[:, 0])
    assert (np.linalg.norm(normals, axis=1) > 1e-8).all(), name
    volume = np.einsum('ij,ij->', points[:, 0], normals) / 6
    assert volume > 0, name
    directed = Counter()
    adjacency = defaultdict(set)
    vertex_links = defaultdict(lambda: defaultdict(set))
    for a, b, c in triangles:
        for i, j, other in ((a, b, c), (b, c, a), (c, a, b)):
            directed[i, j] += 1
            adjacency[i].add(j)
            vertex_links[i][j].add(other)
            vertex_links[i][other].add(j)
    assert all(count == directed[b, a] == 1 for (a, b), count in directed.items()), name

    def connected(graph):
        todo, seen = [next(iter(graph))], set()
        while todo:
            item = todo.pop()
            if item in seen:
                continue
            seen.add(item)
            todo.extend(graph[item] - seen)
        return len(seen) == len(graph)

    assert connected(adjacency), name
    assert all(all(len(ns) == 2 for ns in g.values()) and connected(g)
               for g in vertex_links.values()), name
    extent = rounded.max(axis=0) - rounded.min(axis=0)
    print(f"{name}: {len(triangles)} triangles; {extent.round(2)} mm; {volume:.1f} mm³")


def save_stl(file, verts, triangles):
    array = np.array(verts)[triangles]
    normals = np.cross(array[:, 1] - array[:, 0], array[:, 2] - array[:, 0])
    normals /= np.linalg.norm(normals, axis=1)[:, None]
    with file.open("wb") as stream:
        stream.write(b"Gabarit de coupe biaisee - mm".ljust(80, b" "))
        stream.write(pack("<I", len(triangles)))
        for normal, coords in zip(normals, array):
            stream.write(pack("<12fH", *normal, *coords.ravel(), 0))


def save_3mf(file, meshes):
    namespace = "http://schemas.microsoft.com/3dmanufacturing/core/2015/02"
    ET.register_namespace("", namespace)
    node = lambda parent, tag, **attrs: ET.SubElement(parent, f"{{{namespace}}}{tag}", attrs)
    model = ET.Element(f"{{{namespace}}}model", {"unit": "millimeter"})
    resources = node(model, "resources")
    for index, (name, vertices, faces) in enumerate(meshes, start=1):
        obj = node(resources, "object", id=str(index), type="model", name=name)
        mesh = node(obj, "mesh")
        vs, ts = node(mesh, "vertices"), node(mesh, "triangles")
        for x, y, z in vertices:
            node(vs, "vertex", x=f"{x:.6f}", y=f"{y:.6f}", z=f"{z:.6f}")
        for a, b, c in faces:
            node(ts, "triangle", v1=str(a), v2=str(b), v3=str(c))
    build = node(model, "build")
    positions = [(3, 3), (3, 121), (3, 183), (148, 10), (148, 26)]
    footprints = []
    for (index, (x, y)) in zip((1, 2, 3, 4, 4), positions):
        coords = np.asarray(meshes[index-1][1])[:, :2] + (x, y)
        lower, upper = coords.min(axis=0), coords.max(axis=0)
        assert (lower >= 2).all() and (upper <= 198).all()
        assert all((upper <= lo).any() or (lower >= hi).any() for lo, hi in footprints)
        footprints.append((lower, upper))
        node(build, "item", objectid=str(index), transform=f"1 0 0 0 1 0 0 0 1 {x} {y} 0")
    with ZipFile(file, "w", ZIP_DEFLATED) as archive:
        archive.writestr("[Content_Types].xml", '<?xml version="1.0" encoding="UTF-8"?>'
            '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
            '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
            '<Default Extension="model" ContentType="application/vnd.ms-package.3dmanufacturing-3dmodel+xml"/>'
            '</Types>')
        archive.writestr("_rels/.rels", '<?xml version="1.0" encoding="UTF-8"?>'
            '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
            '<Relationship Target="/3D/3dmodel.model" Id="rel0" '
            'Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"/>'
            '</Relationships>')
        archive.writestr("3D/3dmodel.model", ET.tostring(model, encoding="utf-8", xml_declaration=True))


meshes = []
for name, mesh, delta in MODELS:
    vertices, faces = mesh
    shifted = [tuple(a + b for a, b in zip(point, delta)) for point in vertices]
    validate(name, (shifted, faces))
    save_stl(OUTPUT / f"{name}.stl", shifted, faces)
    meshes.append((name, shifted, faces))
save_3mf(OUTPUT / "Plateau_complet.3mf", meshes)
