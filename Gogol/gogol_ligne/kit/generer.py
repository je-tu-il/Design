"""GOGOL en ligne. Génération et contrôle des fichiers, Python 3 + NumPy."""
from collections import Counter
from fractions import Fraction
from pathlib import Path
import itertools
import json
import math
import zipfile
import xml.etree.ElementTree as ET

import numpy as np

from maillages import (DARK, GOLD, GRAPHITE, IVORY, PCB, TAU,
                       involute, location_mesh, plate, polar, radial_regular, ring, write_3mf)

ROOT = Path(__file__).resolve().parent
MODULE = .72
PITCH = 55 * MODULE
ALPHA = math.atan(.5)
PLAY = .18
DEPTH = 43.
WIDTH = 2.8
PLANES = (8.2, 13.8, 19.4)
DIAL_PLANE = 23.2
ANGLES = np.arange(2400) * TAU / 2400


def teeth(teeth_count):
    """Involute. Le pignon a une tête raccourcie pour garder une pointe printable."""
    pitch = teeth_count * MODULE / 2
    tip = pitch + (1 if teeth_count == 100 else .68) * MODULE
    root = pitch - 1.25 * MODULE
    base = pitch * math.cos(ALPHA)
    flank = [(float(r), math.pi / (2 * teeth_count) - PLAY / (4 * pitch)
              + involute(ALPHA) - involute(math.acos(min(1, base / r))))
             for r in np.linspace(max(base, root), tip, 13)]
    if root < base:
        flank.insert(0, (root, flank[0][1] + min(.028, .32 * (base - root) / root)))
    start = flank[0][1]
    step = TAU / teeth_count
    outline = []
    for tooth in range(teeth_count):
        axis = tooth * step
        outline += [(axis - a, r) for r, a in flank]
        outline.append((axis, tip))
        outline += [(axis + a, r) for r, a in reversed(flank)]
        outline += [(axis + a, root) for a in np.linspace(start, step - start, 8)[1:-1]]
    return outline


def gear_radii(n):
    points = sorted((angle % TAU, radius) for angle, radius in teeth(n))
    aa, rr = np.asarray(points).T
    aa = np.r_[aa[-1] - TAU, aa, aa[0] + TAU]
    rr = np.r_[rr[-1], rr, rr[0]]
    i = np.searchsorted(aa, ANGLES, side="right") - 1
    left, right = ANGLES - aa[i], aa[i+1] - ANGLES
    return rr[i] * rr[i+1] * np.sin(left+right) / (rr[i+1]*np.sin(right) + rr[i]*np.sin(left))


RADII = {n: gear_radii(n) for n in (10, 100)}


def bore_rotor(height):
    return [(0, 1.99), (1.5, 1.97), (2.37, 1.16),
            (height-2.37, 1.16), (height-1.5, 1.97), (height, 1.99)]


def rotor(gap):
    big, small = (lambda a: RADII[100][round(a / TAU * len(ANGLES))],
                  lambda a: RADII[10][round(a / TAU * len(ANGLES))])
    levels = [(0., big), (WIDTH, big), (WIDTH, 2.46), (gap-1.85, 2.46),
              (gap, small), (gap+WIDTH, small)]
    return ring(levels, None, ANGLES, bore_rotor(gap+WIDTH))


def dial(stem):
    """Le pied conique calibre le repère par rotation avant le dernier emboîtement."""
    z = stem + 1.45

    def tick(a, inside=False):
        spot = round(a / (TAU/10))
        difference = abs(a - spot * TAU/10)
        recess = max(0, 1 - difference / math.radians(4.5))
        return z + 3.25 - (.64 * recess if not inside or spot % 10 == 0 else 0)

    return ring([(0, 1.82), (1.45, 2.01), (1.45, 2.45), (z, 2.45),
                 (z, 9.95), (z+.65, 10.60), (z+2.63, 10.60), (z+3.25, 9.98),
                 (lambda a: tick(a), 9.45), (lambda a: tick(a, True), 7.65),
                 (z+3.25, 6.90), (z+3.25, 2.8)], 1.19)


def all_parts():
    small = lambda a: RADII[10][round(a / TAU * len(ANGLES))]
    hexagon = lambda a: radial_regular(3.8, a, 6)
    input_levels = [(0, small), (WIDTH, small), (WIDTH, 2.46), (14.20, 2.46),
                    (15.60, hexagon), (19.05, hexagon)]
    return {
        "01_Rotor_court_A_B": (rotor(5.6), IVORY),
        "02_Rotor_long_C_a_retourner": (rotor(11.2), IVORY),
        "03_Cadran_tige_longue_A": (dial(6.6), GRAPHITE),
        "04_Cadran_tige_courte_B_C": (dial(1.), GRAPHITE),
        "05_Bague_basse_1_65": (ring([(0, 2.36), (1.65, 2.36)], 1.13), DARK),
        "06_Bague_haute_7_25_B": (ring([(0, 2.36), (7.25, 2.36)], 1.13), DARK),
        "07_Capuchon_axe": (ring([(0, 2.20), (.26, 2.48), (2.75, 2.48), (3.05, 2.18)], .97), DARK),
        "08_Pignon_et_moyeu_entree": (ring(input_levels, 1.16, ANGLES), IVORY),
        "09_Bras_manivelle": (plate((-5.5, 22.5, -5.15, 5.15),
                                  [(0, 0, 3.99, 6, 0), (17., 0, 2.11, 40, 0)], 3.50), GOLD),
        "10_Poignee_manivelle": (ring([(0, 3.7), (.55, 4.55), (13.7, 4.55), (14.2, 3.75)], 2.10), GOLD),
        "11_Jauge_39_60": (plate((0, 53.6, -5.1, 5.1),
                                [(7., 0, 1.065, 48, 0), (7.+PITCH, 0, 1.065, 48, 0)], 1.6), GOLD),
    }


def rotor_angle(count):
    phase = [0.]
    for _ in range(count):
        phase.append(math.pi - (math.pi + 10 * phase[-1]) / 100)
    return phase


def rail(name, first, last, x0, x1):
    ends = (x0 + 6, x1 - 6)
    holes = [(n*PITCH, 0, 1.025, 48, 0) for n in range(first, last+1)]
    holes += [(x, y, 1.75, 40, 0) for x in ends for y in (-38.8, 38.8)]
    holes += [(n*PITCH, -38.8, 2., 3, math.pi/2) for n in range(max(first, 1), last+1)]
    return (name, plate((x0+.19, x1-.19, -DEPTH, DEPTH), holes), x0+.19, x1-.19, first, last)


def rails(count):
    result = [rail("Socle_Entree_2_axes", 0, 1, -28, 1.5 * PITCH)]
    for start in range(2, count+1, 3):
        last = min(count, start + 2)
        finale = last == count and count == 100
        name = "Socle_Final_3_axes" if finale else "Socle_Droit_3_axes"
        end = last*PITCH+40 if finale else (last+.5)*PITCH
        result.append(rail(name, start, last, (start-.5)*PITCH, end))
    return result


def layout(count, parts):
    """Toutes les sorties et l'entrée sont sur Y = 0."""
    angle = rotor_angle(count)
    points = rails(count)
    elements, inventory = [], Counter()
    rail_parts = {}

    def place(name, pos, a=0., color=None, flipped=False):
        m, tint = parts[name]
        inventory[name] += 1
        if flipped:
            h = max(v[2] for v in m.v)
            m = location_mesh(m, lambda x, y, z: (x, -y, h-z))
        elements.append((name + ("_monte" if flipped else ""), m, color or tint, a, pos))

    for name, mesh, start, end, first, last in points:
        if name not in rail_parts:
            local = location_mesh(mesh, lambda x, y, z: (x - start, y + DEPTH, z))
            rail_parts[name] = (local, DARK)
        elements.append((name, rail_parts[name][0], DARK, 0, (start, -DEPTH, 0)))
        inventory[name] += 1

    for i in range(count+1):
        x = i * PITCH
        a = angle[i]
        mode = (i-1) % 3 if i else 0
        place("06_Bague_haute_7_25_B" if mode == 1 else "05_Bague_basse_1_65", (x, 0, PCB))
        if i == 0:
            place("08_Pignon_et_moyeu_entree", (x, 0, PLANES[0]), a)
            place("09_Bras_manivelle", (x, 0, 23.8), math.pi)
            place("10_Poignee_manivelle", (x-17., 0, 27.30))
            place("07_Capuchon_axe", (x, 0, 27.75))
            continue
        place("02_Rotor_long_C_a_retourner" if mode == 2 else "01_Rotor_court_A_B",
              (x, 0, PLANES[1 if mode == 1 else 0]), a, flipped=mode == 2)
        dial_name = "03_Cadran_tige_longue_A" if mode == 0 else "04_Cadran_tige_courte_B_C"
        stem = 6.6 if mode == 0 else 1.
        place(dial_name, (x, 0, DIAL_PLANE-stem-1.45), -math.pi/2,
              GOLD if i % 10 == 0 else GRAPHITE)
        place("07_Capuchon_axe", (x, 0, 26.90))
    inventory["11_Jauge_39_60"] = 1
    return elements, inventory, rail_parts, points


def verify_pair():
    rotation = lambda t: np.array([[math.cos(t), math.sin(t)], [-math.sin(t), math.cos(t)]])
    xy = {n: np.stack((RADII[n]*np.cos(ANGLES), RADII[n]*np.sin(ANGLES)), axis=1) for n in RADII}

    def edges(points, limit, greater):
        ends = np.roll(points, -1, axis=0)
        mask = np.maximum(points[:, 0], ends[:, 0]) >= limit if greater else np.minimum(points[:, 0], ends[:, 0]) <= limit
        return points[mask], ends[mask]

    def cross(a, b):
        return a[..., 0]*b[..., 1] - a[..., 1]*b[..., 0]

    for offset in (-.05, 0., .05):
        pitch = PITCH + offset
        for t in np.linspace(0, TAU/10, 361):
            p = xy[10] @ rotation(t)
            q = xy[100] @ rotation(math.pi-math.pi/100-t/10) + (pitch, 0)
            a, b = edges(p, pitch - 51 * MODULE, True)
            c, d = edges(q, 5.68 * MODULE, False)
            a,b,c,d = a[:,None,:], b[:,None,:], c[None,:,:], d[None,:,:]
            intersection = ((cross(b-a,c-a)*cross(b-a,d-a) < -1e-13) &
                            (cross(d-c,a-c)*cross(d-c,b-c) < -1e-13))
            assert not np.any(intersection), (offset, t, int(intersection.sum()))
    r, R = (5*MODULE, 50*MODULE)
    length = math.sqrt((5.68*MODULE)**2 - (r*math.cos(ALPHA))**2)
    length += math.sqrt((51*MODULE)**2 - (R*math.cos(ALPHA))**2)
    contact = (length - PITCH*math.sin(ALPHA)) / (math.pi*MODULE*math.cos(ALPHA))
    assert contact > 1
    return contact


def verify_line(count):
    planes = [[] for _ in range(3)]
    for stage in range(1, count+1):
        index = (stage-1) % 3
        planes[index] += [(stage-1, 5.68*MODULE, stage), (stage, 51*MODULE, stage)]
    non_meshed = min(abs(a-b)*PITCH-ra-rb for layer in planes
                     for (a,ra,i),(b,rb,j) in itertools.combinations(layer,2) if i != j)
    assert non_meshed > 7.
    hub_clear = PITCH-51*MODULE-2.46
    assert hub_clear > .4
    assert Fraction(10,100) ** count == Fraction(1,10**count)
    return non_meshed, hub_clear


def trays(out, parts, inventory, prototype=False):
    """Place les modèles à plat, sur des plateaux de 180 mm, à 2 mm les uns des autres."""
    batch = []
    for name, q in inventory.items():
        mesh, tint = parts[name]
        tones = [DARK if prototype else tint] * q
        if not prototype and name.startswith(("03_", "04_")):
            number_gold = 4 if name.startswith("03_") else 6
            tones[-number_gold:] = [GOLD] * number_gold
        v = np.asarray(mesh.v)
        lo, hi = v.min(axis=0), v.max(axis=0)
        batch.extend((hi[0]-lo[0], hi[1]-lo[1], lo[0], lo[1], name, mesh, color) for color in tones)
    batch.sort(key=lambda x: (max(x[0], x[1]), x[0]*x[1]), reverse=True)
    pages = []
    for w0,h0,xmin,ymin,name,mesh,tint in batch:
        options = [(w0+2,h0+2,0,xmin,ymin), (h0+2,w0+2,math.pi/2,-ymin-h0,xmin)]
        valid = [(min(W-w,H-h),max(W-w,H-h),j,X,Y,w,h,a,x0,y0)
                 for j,(color,regions,_) in enumerate(pages) if color == tint
                 for X,Y,W,H in regions for w,h,a,x0,y0 in options if w<=W+1e-6 and h<=H+1e-6]
        if not valid:
            w,h,a,x0,y0 = options[0]
            assert w<=176 and h<=176, name
            pages.append((tint,[(2.,2.,176.,176.)],[]))
            valid = [(0,0,len(pages)-1,2.,2.,w,h,a,x0,y0)]
        _,_,j,x,y,w,h,a,x0,y0 = min(valid)
        _,free,objects = pages[j]
        objects.append((name,mesh,tint,a,(x+1-x0,y+1-y0,0)))
        splits = []
        for bx,by,bw,bh in free:
            if x+w<=bx or bx+bw<=x or y+h<=by or by+bh<=y:
                splits.append((bx,by,bw,bh))
            else:
                splits.extend(((bx,by,x-bx,bh),(x+w,by,bx+bw-x-w,bh),
                               (bx,by,bw,y-by),(bx,y+h,bw,by+bh-y-h)))
        regions = sorted({r for r in splits if min(r[2:])>1e-6})
        free[:] = [(x,y,w,h) for x,y,w,h in regions if not any(
            bx<=x and by<=y and bx+bw>=x+w and by+bh>=y+h and (x,y,w,h)!=(bx,by,bw,bh)
            for bx,by,bw,bh in regions)]
    out.mkdir(exist_ok=True)
    counts = {}
    for i,(tint,_,objects) in enumerate(pages,1):
        label = "Essai" if prototype else {DARK:"Ardoise", GRAPHITE:"Titane", GOLD:"Champagne", IVORY:"Ivoire"}[tint]
        name = f"{i:02d}_{label}.3mf"
        write_3mf(out / name, objects)
        counts[name] = dict(Counter(n for n,*_ in objects))
    return counts


def check_print_files(folder, batch, inventory):
    xml_ns = {"m": "http://schemas.microsoft.com/3dmanufacturing/core/2015/02"}
    total = Counter()
    for file, quantities in batch.items():
        with zipfile.ZipFile(folder / file) as z:
            assert not z.testzip()
            root = ET.fromstring(z.read("3D/3dmodel.model"))
        assert root.attrib["unit"] == "millimeter"
        definitions = {item.attrib["id"]: (item.attrib["name"], np.array([
            [float(p.attrib[k]) for k in "xyz"] for p in item.findall("m:mesh/m:vertices/m:vertex",xml_ns)]))
                       for item in root.findall("m:resources/m:object",xml_ns)}
        boxes = []
        counts = Counter()
        for item in root.findall("m:build/m:item",xml_ns):
            name, v = definitions[item.attrib["objectid"]]
            t = np.array(item.attrib["transform"].split(), dtype=float)
            v = v @ t[:9].reshape((3,3)) + t[9:]
            lo, hi = v.min(axis=0), v.max(axis=0)
            assert min(lo[:2])>=2.99 and max(hi[:2])<=177.01 and abs(lo[2])<1e-7, file
            boxes.append((lo,hi))
            counts[name] += 1
        for (a,b),(c,d) in itertools.combinations(boxes,2):
            assert max(np.maximum(c[:2]-b[:2],a[:2]-d[:2]))>=1.9999, file
        assert counts == quantities
        total.update(counts)
    assert total == inventory


def main():
    components = all_parts()
    contact = verify_pair()
    work = ROOT / "Impression"
    work.mkdir(exist_ok=True)
    report = {}
    for n in (4,100):
        print(f"Calcul pour {n} étages…", flush=True)
        none_mesh, hub = verify_line(n)
        nodes, n_parts, rail_parts, map_rails = layout(n, components)
        parts = {**components, **rail_parts}
        for name in ("03_Cadran_tige_longue_A", "04_Cadran_tige_courte_B_C"):
            mesh, tint = parts[name]
            h = max(v[2] for v in mesh.v)
            parts[name] = location_mesh(mesh, lambda x,y,z:(x,-y,h-z)), tint
        directory = work / ("01_Prototype_4_etages" if n==4 else "02_Ligne_100_etages")
        directory.mkdir(exist_ok=True)
        for name in n_parts:
            parts[name][0].stl(directory / (name + ".stl"))
        folders = directory / "Plateaux_180mm"
        batches = trays(folders, parts, n_parts, prototype=n==4)
        check_print_files(folders, batches, n_parts)
        assembly = ROOT / (f"GOGOL_Ligne_{n}_Assemble.3mf")
        write_3mf(assembly, [(p,m,c,a,(x+28,y+DEPTH,z)) for p,m,c,a,(x,y,z) in nodes])
        with zipfile.ZipFile(assembly) as z:
            assert not z.testzip()
        dimensions = [round(map_rails[-1][3]-map_rails[0][2],2),86,41.5]
        report[n] = {"piece_quantities": n_parts, "plateaux": batches, "dimensions": dimensions,
                     "rail": [[name,round(x+28,3),round(y-x,3),lo,hi] for name,_,x,y,lo,hi in map_rails],
                     "matches": {"contact": contact, "hub_clearance": hub, "free_gear_clearance": none_mesh}}
        print(f"{n} étages · {sum(n_parts.values())-1} pièces imprimées assemblées · {len(batches)} plateaux",flush=True)
    (ROOT / "Implantation.json").write_text(json.dumps(report,indent=2,ensure_ascii=False),encoding="utf8")


if __name__ == "__main__":
    main()
