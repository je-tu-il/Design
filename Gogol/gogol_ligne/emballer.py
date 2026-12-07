"""Contrôle les assemblages, produit le guide et regroupe la livraison."""
from pathlib import Path
import csv
import json
import math
import zipfile
import xml.etree.ElementTree as ET

p = Path(__file__).resolve().parent
kit = p / 'kit'
layout = (kit / 'Implantation.json').read_text(encoding='utf-8')
data = json.loads(layout)
ns = {"m":"http://schemas.microsoft.com/3dmanufacturing/core/2015/02"}
pitch = 39.6


def local_check(count, report):
    file = kit / f'GOGOL_Ligne_{count}_Assemble.3mf'
    with zipfile.ZipFile(file) as z:
        assert z.testzip() is None
        root = ET.fromstring(z.read('3D/3dmodel.model'))
    names = {n.attrib['id']: n.attrib['name'] for n in root.findall("m:resources/m:object", ns)}
    objects = [(names[node.attrib['objectid']], list(map(float,node.attrib['transform'].split())))
               for node in root.findall("m:build/m:item", ns)]
    assert len(objects) == sum(report['piece_quantities'].values()) - 1
    outputs = sorted((matrix[9:12], name) for name, matrix in objects if name.startswith(("01_Rotor", "02_Rotor")))
    assert len(outputs)==count
    for i, ((x,y,z),name) in enumerate(outputs,1):
        mode = (i-1)%3
        assert math.isclose(x,28+i*pitch,abs_tol=1e-6) and y==43
        assert abs(z-(13.8 if mode==1 else 8.2))<1e-6
        assert name.endswith('_monte')==(mode==2)
    assert report['piece_quantities']['Socle_Entree_2_axes']==1
    assert len(report['rail'])==(count-1)//3+1
    print(count,'étages vérifiés dans les 3MF')


for n,report in data.items():
    local_check(int(n),report)

guide = (p/'guide.html').read_text(encoding='utf-8').replace('__MODEL__', layout)
(kit/'GOGOL.html').write_text(guide, encoding='utf-8')
with (kit/'Implantation_panneaux.csv').open('w',newline='',encoding='utf-8-sig') as f:
    writer = csv.writer(f,delimiter=';')
    writer.writerow(("Kit", "Module", "STL du socle", "X origine mm", "Largeur mm",
                     "Premier axe", "X premier axe mm", "Dernier axe", "X dernier axe mm", "Y axes mm"))
    fmt = lambda value: f"{value:.2f}".replace('.',',')
    for n,report in data.items():
        for i,(name,x,width,first,last) in enumerate(report['rail'],1):
            writer.writerow((n,i,name,fmt(x),fmt(width),first,fmt(28+first*pitch),last,fmt(28+last*pitch),43))

check = [
    "GOGOL · ÉDITION LINÉAIRE · CONTRÔLES NUMÉRIQUES", "",
    "Le pignon de 10 dents entraîne la roue suivante, de 100 dents, à entraxe de 39,60 mm.",
    "La chaîne de 100 sorties a un rapport idéal de 10⁻¹⁰⁰. Les axes sont rectilignes.",
    "Les trois plans de prise ont pour bases nominales Z = 8,20 / 13,80 / 19,40 mm.",
    "Les flancs sont contrôlés à 361 positions par pas de dent, pour un entraxe nominal et à ±0,05 mm.",
    "Les STL sont fermés, avec des arêtes partagées par deux triangles d’orientations cohérentes.",
    "Les 3MF de production posent les pièces au niveau du plateau et respectent une séparation de 2 mm.",
    "",
]
for size,report in data.items():
    matches = report['matches']
    check.extend([
        f"{size} étages · {sum(report['piece_quantities'].values())-1} pièces imprimées + une jauge",
        f"{len(report['plateaux'])} fichiers de plateau sur 180 × 180 mm, dont les quantités ont été contrôlées.",
        f"Rapport de conduite théorique de {matches['contact']:.3f}.",
        f"Jeu nominal entre pointe de roue et moyeu voisin de {matches['hub_clearance']:.2f} mm.",
        f"Écart minimal entre enveloppes de roues indépendantes, sur un même plan, de {matches['free_gear_clearance']:.2f} mm.",
        "",
    ])
check.extend(["Impression et effort de manivelle à valider sur l’objet physique."])
(kit/'Verification.txt').write_text('\n'.join(check)+'\n',encoding='utf-8')

archive = p / 'GOGOL_100_Etages.zip'
with zipfile.ZipFile(archive, 'w',zipfile.ZIP_DEFLATED,compresslevel=6) as z:
    for path in sorted(kit.rglob('*')):
        if path.is_file() and '__pycache__' not in path.parts:
            z.write(path, Path('GOGOL_Ligne')/path.relative_to(kit))
with zipfile.ZipFile(archive) as z:
    assert z.testzip() is None
    print(len(z.namelist()),'fichiers,',round(archive.stat().st_size/1e6,2),'Mo')
