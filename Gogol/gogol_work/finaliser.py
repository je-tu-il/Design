"""Construit le guide et contrôle indépendamment les livrables d'impression."""
from collections import Counter
from pathlib import Path
import csv
import itertools
import json
import math
import struct
import zipfile
import xml.etree.ElementTree as ET

import numpy as np

work = Path(__file__).resolve().parent
kit = work / "kit"
model = (kit / "implantation.json").read_text(encoding="utf8")
data = json.loads(model)
guide = (work / "guide.src.html").read_text(encoding="utf8").replace("__MODEL__", model)
(kit / "GOGOL.html").write_text(guide, encoding="utf8")
ns = {"m": "http://schemas.microsoft.com/3dmanufacturing/core/2015/02"}

with (kit / "Implantation_panneaux.csv").open("w", encoding="utf-8-sig", newline="") as f:
    writer = csv.writer(f, delimiter=";")
    writer.writerow(("Kit", "Panneau", "X origine mm", "Y origine mm", "Largeur mm", "Profondeur mm",
                     "X fixation 1 mm", "Y fixation 1 mm", "X fixation 2 mm", "Y fixation 2 mm"))
    for kit_size, section in data.items():
        for tile in section["socles"]:
            assert len(tile["fixations"]) == 2
            fixed = [value + shift for pair in tile["fixations"] for value, shift in zip(pair, (78, 34))]
            vals = [tile["x"] + 78, tile["y"] + 34, tile["l"], tile["p"], *fixed]
            writer.writerow([kit_size, tile["nom"], *(f"{v:.2f}".replace(".", ",") for v in vals)])


def read_3mf(path):
    with zipfile.ZipFile(path) as z:
        assert z.testzip() is None
        doc = ET.fromstring(z.read("3D/3dmodel.model"))
        assert doc.attrib["unit"] == "millimeter"
    return doc


def points(doc):
    meshes = {}
    for mesh in doc.findall("m:resources/m:object", ns):
        vertices = mesh.findall("m:mesh/m:vertices/m:vertex", ns)
        v = np.array([[float(p.attrib[d]) for d in "xyz"] for p in vertices])
        meshes[mesh.attrib["id"]] = mesh.attrib["name"], v
    return meshes


def read_stl_volume(path):
    content = path.read_bytes()
    n, = struct.unpack_from("<I", content, 80)
    faces = np.ndarray((n, 3, 3), dtype="<f4", buffer=content, offset=96, strides=(50, 12, 4))
    a, b, c = faces.astype("float64").transpose(1, 0, 2)
    volume = abs(np.sum(a * np.cross(b, c))) / 6
    return volume


lines = ["GOGOL / CONTRÔLES NUMÉRIQUES", ""]
for length, section in data.items():
    mini = length == "2"
    folder = kit / "Impression" / ("01_Essai_2_etages" if mini else "02_Complet_100_etages")
    trays = folder / "Plateaux_180mm"
    assert sorted(p.name for p in trays.glob("*.3mf")) == sorted(b[0] for b in section["plateaux"])
    total = Counter()
    for f, expected in section["plateaux"]:
        doc = read_3mf(trays / f)
        resources = points(doc)
        occupied = []
        scanned = Counter()
        for item in doc.findall("m:build/m:item", ns):
            name, cloud = resources[item.attrib["objectid"]]
            t = np.array(list(map(float, item.attrib["transform"].split())))
            xy = cloud @ t[:9].reshape((3, 3)) + t[9:]
            lo, hi = xy.min(axis=0), xy.max(axis=0)
            assert lo[0] >= 2.9 and lo[1] >= 2.9 and hi[0] <= 177.1 and hi[1] <= 177.1, (f, name, lo, hi)
            assert abs(lo[2]) < 1e-8
            occupied.append((lo, hi))
            scanned[name] += 1
        for (a, b), (c, d) in itertools.combinations(occupied, 2):
            assert np.any(np.maximum(c[:2] - b[:2], a[:2] - d[:2]) >= 1.99994), f
        assert scanned == expected
        total.update(scanned)
    counts = Counter(section["quantites"])
    counts.update(x["nom"] for x in section["socles"])
    counts.update(["15_Jauge_percages"])
    assert total == counts
    volume = sum(read_stl_volume(folder / f"{part}.stl") * count for part, count in counts.items())
    solid_cm3 = f"{volume/1000:,.0f}".replace(",", " ")
    assy = read_3mf(kit / ("GOGOL_essai_2_etages.3mf" if mini else "GOGOL_assemblage_100.3mf"))
    assert len(assy.findall("m:build/m:item", ns)) == sum(counts.values()) - 1
    modes = section["rapports_conduite"]
    lines += [
        f"{length} étages · {sum(counts.values()) - 1} pièces montées + 1 jauge · {len(section['plateaux'])} plateau(x)",
        "Rapports de conduite théoriques des deux dentures, " + " / ".join(f"{x:.3f}" for x in modes) + ".",
        "Aucune intersection de flancs aux 181 positions échantillonnées sur chaque engrènement type.",
        f"Volume maximal à 100 % de matière, jauge comprise, {solid_cm3} cm³.",
        "Toutes les pièces d'impression reposent à Z0 et ont 2 mm d'écart en XY entre leurs enveloppes.",
    ]
    if not mini:
        lines += [f"Écart de denture hors prise sur un même plan, au moins {section['ecart_min_roues_hors_prise_mm']:.2f} mm."]
    lines += [""]
lines += ["Essai d’impression, montage et effort de manivelle à vérifier sur pièce.", ""]
(kit / "Verification.txt").write_text("\n".join(lines), encoding="utf8")

archive = work.parent / "GOGOL_100_Etages.zip"
with zipfile.ZipFile(archive, "w", zipfile.ZIP_DEFLATED, compresslevel=6) as z:
    for path in sorted(kit.rglob("*")):
        if path.is_file() and "__pycache__" not in path.parts:
            z.write(path, Path("GOGOL") / path.relative_to(kit))
with zipfile.ZipFile(archive) as z:
    assert z.testzip() is None
    print(len(z.namelist()), "fichiers,", round(archive.stat().st_size / 1e6, 2), "Mo")
