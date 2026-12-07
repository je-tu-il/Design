"""Contrôle les 3MF assemblés et construit le kit à livrer."""
from pathlib import Path
import csv
import json
import math
import zipfile
import xml.etree.ElementTree as ET

import numpy as np

work = Path(__file__).resolve().parent
kit = work / 'kit'
layout = (kit/'Implantation.json').read_text(encoding='utf-8')
data = json.loads(layout)
ns = {"f":"http://schemas.microsoft.com/3dmanufacturing/core/2015/02"}
fmt = lambda n: f'{n:.2f}'.replace('.',',')


def check_model(count, report):
    path = kit/f'GOGOL_Deux_Axes_{count}_Assemble.3mf'
    with zipfile.ZipFile(path) as z:
        assert z.testzip() is None
        root=ET.fromstring(z.read('3D/3dmodel.model'))
    assert root.attrib['unit']=='millimeter'
    definitions={}
    for item in root.findall("f:resources/f:object",ns):
        vertices=np.array([[float(v.attrib[k]) for k in "xyz"] for v in item.findall('f:mesh/f:vertices/f:vertex',ns)])
        definitions[item.attrib['id']]=(item.attrib['name'],vertices)
    objs=[]
    lo=np.array([np.inf]*3)
    hi=-lo
    for item in root.findall("f:build/f:item",ns):
        name,v=definitions[item.attrib['objectid']]
        transform=np.array(list(map(float,item.attrib['transform'].split())))
        p=v@transform[:9].reshape((3,3)) + transform[9:]
        lo=np.minimum(lo,p.min(axis=0))
        hi=np.maximum(hi,p.max(axis=0))
        objs.append((name,transform))
    assert len(objs)==sum(report['quantites'].values())-1+6
    assert len([n for n,_ in objs if n=='Reference_tige_acier'])==2
    rotor=sorted((t[9],t[10],t[11],name) for name,t in objs if name.startswith(('01_Rotor','02_Rotor')))
    assert len(rotor)==count
    for (x,y,z,name), stage in zip(rotor,report['stages'],strict=True):
        assert math.isclose(x,stage['x']+10,abs_tol=1e-6)
        assert math.isclose(y,61.88+stage['row']*67.32,abs_tol=1e-6)
        assert math.isclose(z,71.,abs_tol=1e-6)
        assert name.startswith('02_')==(stage['n'] in report['bridge'])
    expected=(140 if count==6 else 560,191.08,132.88)
    assert np.allclose(hi-lo,expected,atol=.04),(count,hi-lo)
    print(count,"étages · encombrement contrôlé",np.round(hi-lo,2))


for n, report in data.items():
    check_model(int(n),report)

page=(work/'guide.html').read_text(encoding='utf-8').replace('__MODEL__',layout)
(kit/'GOGOL.html').write_text(page,encoding='utf-8')

with (kit/'Ordre_montage.csv').open('w',newline='',encoding='utf-8-sig') as f:
    writer=csv.writer(f,delimiter=';')
    writer.writerow(("Kit","Tige","Ordre depuis le volant","Pièce","Étage","X début depuis le bout de tige (mm)","Épaisseur axiale (mm)"))
    for n,report in data.items():
        bridge=set(report['bridge'])
        for row,(name,items) in enumerate(report['arbres'].items()):
            order=1
            pos=dict((side,x) for x,side in report['supports'])[row]
            def emit(tag,i,x,length):
                nonlocal_values=(fmt(x),fmt(length))
                writer.writerow((n,name,emit.order,tag,i,*nonlocal_values))
                emit.order+=1
            emit.order=order
            emit('04_Flasque_deux_axes','',8,12)
            last=20.2
            for i,x,length in items:
                if last==20.2:
                    emit(f'07_Bague_avant_{name}','',last,x-last)
                elif last < pos < x:
                    emit('09_Bague_appui_1_4','',last,1.4)
                    emit('05_Appui_median','',pos,4.8)
                    emit('09_Bague_appui_1_4','',pos+4.8,1.4)
                else:
                    emit('06_Bague_courante_1_6','',last,1.6)
                label=('03_Volant_entree' if i==0 else '02_Rotor_pont_49_50' if i in bridge else '01_Rotor_standard')
                emit(label,i,x,length)
                last=x+length
            emit(f'08_Bague_arriere_{name}','',last,report['back']-last-.20)
            emit('04_Flasque_deux_axes','',report['back'],12)

with (kit/'Fixation_semelles.csv').open('w',newline='',encoding='utf-8-sig') as f:
    writer=csv.writer(f,delimiter=';')
    writer.writerow(("Kit","Semelle","X trou 1 (mm)","Y trou 1 (mm)","X trou 2 (mm)","Y trou 2 (mm)","Origine"))
    for n,report in data.items():
        items=[('Avant',24,55,16.565),('Arrière',report['back']+16,55,16.565)]
        for x,row in report['supports']:
            items.append(('Appui '+('B' if row else 'A'),x+12.4,55+(row-.5)*67.32,12.765))
        for name,x,y,offset in items:
            writer.writerow((n,name,fmt(x-offset),fmt(y),fmt(x+offset),fmt(y),"Coin avant gauche de la planche, vue du dessus"))

notes=[
    "GOGOL · DEUX TIGES PARALLÈLES · CONTRÔLES NUMÉRIQUES","",
    "Architecture à 100 étages. Deux tiges fixes de Ø8 mm et 50 rotors mobiles sur chaque tige.",
    "Le pignon de 18 dents entraîne la couronne suivante, de 180 dents. Rapport idéal final 10⁻¹⁰⁰.",
    "Deux plans d'assemblage, des maillages fermés et une nomenclature contrôlée sur les plateaux 3MF.",
    "Contrôle des flancs à 301 positions sur un pas de dent, à l'entraxe nominal et à ±0,05 mm.",
    "À l'entraxe nominal, la marge entre une pointe de grande roue et le moyeu sur l'autre tige vaut 0,49 mm.",
    "Chaque paire est alignée sur 2,80 mm. Les deux appuis et leurs semelles sont dégagés des dentures.",
    "Rapport de conduite calculé de 1,338. Séparation XY entre les pièces des plateaux, au moins 2 mm.","",
]
for n,report in data.items():
    notes.append(f"{n} étages · {sum(report['quantites'].values())-1} pièces imprimées montées + jauge.")
    notes.append(f"{sum(row[1] for row in report['plateaux'])} impressions sur plateau 256 mm, en comptant les répétitions.")
notes.extend(["","Les jeux, la flèche des tiges et l'effort de rotation restent à éprouver sur l'objet physique."])
(kit/'Verification.txt').write_text('\n'.join(notes)+'\n',encoding='utf-8')

target=work/'GOGOL_100_Etages.zip'
with zipfile.ZipFile(target,'w',zipfile.ZIP_DEFLATED,compresslevel=6) as z:
    for path in sorted(kit.rglob('*')):
        if path.is_file() and '__pycache__' not in path.parts:
            z.write(path,Path('GOGOL_Deux_Axes')/path.relative_to(kit))
with zipfile.ZipFile(target) as z:
    assert z.testzip() is None
    print(len(z.namelist()),"fichiers, taille",round(target.stat().st_size/1e6,2),"Mo")
