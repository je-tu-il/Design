"""GOGOL à deux arbres. Génère les STL, les 3MF et le plan coté."""
from collections import Counter
from fractions import Fraction
from pathlib import Path
import json
import math
import zipfile
import xml.etree.ElementTree as ET

import numpy as np
from maillages import DARK, GOLD, GRAPHITE, IVORY, Mesh, annulus, involute, location_mesh, plate, polar, ring, write_3mf

ROOT = Path(__file__).resolve().parent
SMALL, LARGE = 18, 180
MODULE = .68
GAP = 4.4
EXTENSION = 6.
THICKNESS = 2.8
FIRST = 49.
FRONT = 8.
FRAME = 12.
AXIS_HEIGHT = 71.
ALPHA = math.radians(25)
ADD_SMALL = .73
BACKLASH = .18
DISTANCE = (SMALL + LARGE) * MODULE / 2
TIP = (LARGE / 2 + 1) * MODULE
BORE, HUB = 4.16, 4.95
N = 2160
ANGLES = np.arange(N) * math.tau / N


def tooth_profile(n):
    pitch = n * MODULE / 2
    tip = pitch + (ADD_SMALL if n == SMALL else 1.) * MODULE
    root = pitch - 1.25 * MODULE
    base = pitch * math.cos(ALPHA)
    points = [(float(r), math.pi / (2 * n) - BACKLASH / (4 * pitch) + involute(ALPHA)
               - involute(math.acos(min(1, base / r)))) for r in np.linspace(max(root, base), tip, 14)]
    if root < base:
        points.insert(0, (root, points[0][1] + min(.028, .32 * (base-root)/root)))
    starter = points[0][1]
    pitch_angle = math.tau / n
    outline = []
    for tooth in range(n):
        a = tooth * pitch_angle
        outline.extend((a - theta, r) for r, theta in points)
        outline.append((a, tip))
        outline.extend((a + theta, r) for r, theta in reversed(points))
        outline.extend((a + theta, root) for theta in np.linspace(starter, pitch_angle-starter, 8)[1:-1])
    return outline


def sampled_radii(n):
    points = sorted((angle % math.tau, radius) for angle, radius in tooth_profile(n))
    angles, radii = np.asarray(points).T
    angles = np.r_[angles[-1] - math.tau, angles, angles[0] + math.tau]
    radii = np.r_[radii[-1], radii, radii[0]]
    idx = np.searchsorted(angles, ANGLES, side="right")-1
    left, right = ANGLES-angles[idx], angles[idx+1]-ANGLES
    return radii[idx]*radii[idx+1]*np.sin(left+right)/(radii[idx+1]*np.sin(right)+radii[idx]*np.sin(left))


RADII = {n: sampled_radii(n) for n in (SMALL, LARGE)}
FLYWHEEL = 49.3 + .7 * np.cos(36 * ANGLES)


def loop(r, z):
    return [(*polar(float(radius), a), z) for radius, a in
            zip(np.broadcast_to(r, ANGLES.shape), ANGLES)]


def window_bounds(a, flywheel=False):
    step = math.tau / 8
    delta = np.abs((a + step/2) % step - step/2)
    flare = np.clip((.235-delta)/.065, 0, 1)
    return (17 + 4*flare, (42.5 if flywheel else 54.8) - 4*flare)


def supported_rotor(gap, flywheel=False):
    """Couronne, huit rayons et petit pignon forment un unique maillage."""
    m = Mesh()
    outer = FLYWHEEL if flywheel else RADII[LARGE]
    inner_window, outer_window = window_bounds(ANGLES, flywheel)
    end = gap + THICKNESS
    inner_lo, inner_hi = loop(inner_window,0), loop(inner_window,THICKNESS)
    outer_lo, outer_hi = loop(outer_window,0), loop(outer_window,THICKNESS)
    edge_lo, edge_hi = loop(outer,0), loop(outer,THICKNESS)
    hole_lo, hole_hi = loop(BORE,0), loop(BORE,end)
    start_hub = loop(HUB,THICKNESS)
    shoulder = loop(HUB,gap-1.6)
    pin_lo, pin_hi = loop(RADII[SMALL],gap), loop(RADII[SMALL],end)
    m.strip(edge_lo,edge_hi)
    m.strip(outer_lo,edge_lo)
    m.strip(edge_hi,outer_hi)
    m.strip(hole_lo,inner_lo)
    m.strip(inner_hi,start_hub)
    m.strip(start_hub,shoulder)
    m.strip(shoulder,pin_lo)
    m.strip(pin_lo,pin_hi)
    m.strip(pin_hi,hole_hi)
    m.strip(hole_hi,hole_lo)

    def quad(a,b,c,d):
        m.tri(a,b,c)
        m.tri(a,c,d)
    step = math.tau / 8
    webs = np.abs((ANGLES + math.pi/N + step/2) % step - step/2) <= .17
    for i, web in enumerate(webs):
        j = (i+1) % N
        if web:
            quad(inner_lo[i],inner_lo[j],outer_lo[j],outer_lo[i])
            quad(outer_hi[i],outer_hi[j],inner_hi[j],inner_hi[i])
        else:
            quad(inner_lo[i],inner_lo[j],inner_hi[j],inner_hi[i])
            quad(outer_lo[j],outer_lo[i],outer_hi[i],outer_hi[j])
        if web != webs[i-1]:
            edge = (inner_lo[i],inner_hi[i],outer_hi[i],outer_lo[i])
            quad(*(edge[::-1] if web else edge))
    return m


def spacer(l):
    return ring([(0,HUB),(l,HUB)], 4.24, np.arange(72)*math.tau/72)


def frames():
    end_plain = plate((-14, DISTANCE+14, 0, 84.),
        [(0,AXIS_HEIGHT,4.11,72,0),(DISTANCE,AXIS_HEIGHT,4.11,72,0),
         (DISTANCE/2,34,19.5,8,math.pi/8),(-2.8,12.0,2.18,36,0),
         (DISTANCE+2.8,12.0,2.18,36,0)], FRAME)
    # Le bord supérieur est biseauté au-dessus et hors des sièges des tiges.
    end = location_mesh(end_plain, lambda x,y,z:
                        (x+(4.4 if x < 0 else -4.4), y-3.0, z)
                        if y>=84 and (x<=-14 or x>=DISTANCE+14) else (x,y,z))
    middle = plate((-12.0,12.0,0.,82.5),
                   [(0,AXIS_HEIGHT,4.17,64,0),(0,28.0,6.2,6,math.pi/6),
                    (0,10.0,2.18,36,0)],4.8)
    return end,middle


def shoe(slot_x, slot_y, width, depth):
    """Semelle traversante, deux vis verticales et un logement pour la flasque."""
    m = Mesh()
    x,y = width/2,depth/2
    split = slot_x/2+3
    edges = (-x,-split,split,x)
    height = 5.6
    for i,(left,right) in enumerate(zip(edges,edges[1:])):
        center=(left+right)/2
        outer=[(left,-y),(right,-y),(right,y),(left,y)]
        if i==1:
            a,b=slot_x/2,slot_y/2
            inner=[(-a,-b),(a,-b),(a,b),(-a,b)]
        else:
            inner=[(center+1.75*math.cos(a),1.75*math.sin(a))
                   for a in np.arange(48)*math.tau/48]
        annulus(m,outer,inner,(center,0),height)
    rim=[(v,-y) for v in edges]+[(v,y) for v in edges[::-1]]
    m.strip([(*p,0) for p in rim],[(*p,height) for p in rim])
    return m


def cylinder(r, length):
    m = Mesh()
    a,b = [[(*polar(r,2*math.pi*i/64),z) for i in range(64)] for z in (0,length)]
    m.strip(a,b)
    for i in range(len(a)):
        j=(i+1)%len(a)
        m.tri((0,0,0),a[j],a[i])
        m.tri((0,0,length),b[i],b[j])
    return m


def kit_model(count):
    bridge = (3,4) if count < 100 else (49,50)
    rod, back = (120.,100.) if count < 100 else (540.,520.)
    stages = []
    last_phase = 0.
    for i in range(1,count+1):
        x = FIRST + (i-1)*GAP + EXTENSION*sum(k<i for k in bridge)
        row = (i-1)%2
        d = 0. if row else math.pi
        last_phase = (d+math.pi+(SMALL*(d-last_phase)-math.pi)/LARGE) % math.tau
        length = (GAP+EXTENSION if i in bridge else GAP)+THICKNESS
        stages.append({"n":i,"x":round(x,5),"row":row,"phi":last_phase,"length":length})
    supports = []
    for k in bridge:
        prior = stages[k-1]
        supports.append((round(prior["x"]+4.2,5),1-prior["row"]))
    return {"count":count,"rod":rod,"back":back,"bridge":list(bridge),"supports":supports,"stages":stages}


def assemble(kit, common):
    entries, recipe, groups = [], Counter(), {}
    parts = dict(common)

    def add(name,x,row=None,phi=0.,color=None,hardware=False):
        mesh,tone=parts[name]
        c,s=math.cos(phi),math.sin(phi)
        matrix=(0.,c,s, 0.,-s,c, 1.,0.,0.)
        yz=(TIP,0) if row is None else (TIP+DISTANCE*row,AXIS_HEIGHT)
        entries.append((name,mesh,color or tone,matrix,(x,*yz)))
        if not hardware:
            recipe[name]+=1

    def add_spacer(name,x,row,l):
        if name not in parts:
            parts[name]=(spacer(l),GRAPHITE)
        add(name,x,row)

    for end in (FRONT,kit["back"]):
        add("04_Flasque_deux_axes",end)
        name="11_Semelle_flasque"
        mesh,tone=parts[name]
        entries.append((name,mesh,tone,0.,(end+FRAME/2,TIP+DISTANCE/2,0.)))
        recipe[name]+=1
    for x,row in kit["supports"]:
        add("05_Appui_median",x,row)
        name="12_Semelle_appui"
        mesh,tone=parts[name]
        entries.append((name,mesh,tone,0.,(x+2.4,TIP+DISTANCE*row,0.)))
        recipe[name]+=1
    for row in (0,1):
        # L'appui intermédiaire utilise le même alésage, à la même hauteur.
        slide, = [(x,side) for x,side in kit["supports"] if side==row]
        xpost = slide[0]
        items = [(s["x"],s["length"], s["n"], s["phi"]) for s in kit["stages"] if s["row"]==row]
        if row == 1:
            items.insert(0,(37.,FIRST-37.+THICKNESS,0,0.))
        bands = [(FRONT+FRAME,0.,None,0.),*items,(kit["back"],0.,None,0.)]
        for x,l,i,phi in items:
            name = ("03_Volant_entree" if i==0 else
                    "02_Rotor_pont_49_50" if i in kit["bridge"] else "01_Rotor_standard")
            add(name,x,row,phi,GOLD if i==0 or i%10==0 else DARK)
        for (x,l,i,_),(y,_,n,_) in zip(bands,bands[1:]):
            start = round(x+l,5)
            space=round(y-start,5)
            if n is None:
                name=f"08_Bague_arriere_{'AB'[row]}"
                add_spacer(name,start,row,space-.20)
            elif i is None:
                name=f"07_Bague_avant_{'AB'[row]}"
                add_spacer(name,start+.20,row,space-.20)
            elif start<xpost<y:
                assert abs((xpost-start)-1.4)<1e-5 and abs(y-xpost-4.8-1.4)<1e-5
                add_spacer("09_Bague_appui_1_4",start,row,1.40)
                add_spacer("09_Bague_appui_1_4",xpost+4.8,row,1.40)
            else:
                assert abs(space-1.6)<1e-5, (i,n,space)
                add_spacer("06_Bague_courante_1_6",start,row,1.60)
        groups["AB"[row]]=[[i,x,length] for x,length,i,_ in items]

    # Les tiges et bagues d'arrêt sont représentées dans la vue montée.
    parts["Reference_tige_acier"]=(cylinder(4.,kit["rod"]),GRAPHITE)
    parts["Reference_bague_arret"]=(ring([(0,7.2),(6.5,7.2)],4.0),GRAPHITE)
    for row in (0,1):
        add("Reference_tige_acier",0,row,hardware=True)
        for end in (.7,kit["back"]+FRAME+.6):
            add("Reference_bague_arret",end,row,hardware=True)
    # L'appui médian est modélisé avec son pied à Z=0, comme la flasque.
    for j,(name,m,c,t,(x,y,z)) in enumerate(entries):
        if name=="05_Appui_median":
            entries[j]=(name,m,c,t,(x,y,0.))
    recipe["10_Jauge_d_entraxe"]=1
    return parts,entries,recipe,groups


def verify_teeth():
    angle = lambda t: np.array([[math.cos(t),math.sin(t)],[-math.sin(t),math.cos(t)]])
    xy = {n: np.stack((RADII[n]*np.cos(ANGLES),RADII[n]*np.sin(ANGLES)),1) for n in RADII}
    tip_small=(SMALL/2+ADD_SMALL)*MODULE

    def edges(poly,limit,gt):
        q = np.roll(poly,-1,axis=0)
        mask = np.maximum(poly[:,0],q[:,0])>=limit if gt else np.minimum(poly[:,0],q[:,0])<=limit
        return poly[mask],q[mask]

    def cross(a,b):
        return a[...,0]*b[...,1]-a[...,1]*b[...,0]

    for error in (-.05,0.,.05):
        distance=DISTANCE+error
        for t in np.linspace(0,math.tau/SMALL,301):
            aa,bb=edges(xy[SMALL]@angle(t),distance-TIP,True)
            cc,dd=edges(xy[LARGE]@angle(math.pi-math.pi/LARGE-t/10)+(distance,0),tip_small,False)
            a,b,c,d=aa[:,None,:],bb[:,None,:],cc[None,:,:],dd[None,:,:]
            k=(cross(b-a,c-a)*cross(b-a,d-a)<-1e-13)&(cross(d-c,a-c)*cross(d-c,b-c)<-1e-13)
            assert not np.any(k),(error,t,int(k.sum()))
    r,R=SMALL*MODULE/2,LARGE*MODULE/2
    path=math.sqrt(tip_small**2-(r*math.cos(ALPHA))**2)+math.sqrt(TIP**2-(R*math.cos(ALPHA))**2)
    return (path-DISTANCE*math.sin(ALPHA))/(math.pi*MODULE*math.cos(ALPHA))


def check_geometry(kit, contact):
    stages=kit["stages"]
    count=kit["count"]
    assert sum(s["row"]==0 for s in stages)==sum(s["row"]==1 for s in stages)==count//2
    assert Fraction(SMALL,LARGE)**count==Fraction(1,10**count)
    for i,(a,b) in enumerate(zip(stages,stages[1:])):
        assert abs(b["x"]-(a["x"]+a["length"]-THICKNESS))<1e-6
        assert a["row"] != b["row"]
        assert math.isclose(b["x"]-a["x"],GAP+(EXTENSION if i+1 in kit["bridge"] else 0))
    for x,row in kit["supports"]:
        assert all(not (s["x"]<x+4.8 and s["x"]+s["length"]>x)
                   for s in stages if s["row"]==row)
    pin_tip=(SMALL/2+ADD_SMALL)*MODULE
    gear_bands=[(0,1,FIRST,pin_tip,"P")]
    for s in stages:
        x=s["x"]
        gear_bands.extend([(s["n"],s["row"],x,TIP,"R"),
                           (s["n"],s["row"],x+s["length"]-THICKNESS,pin_tip,"P")])
    for i,(number,row,x,r,kind) in enumerate(gear_bands):
        for other,side,u,R,type_other in gear_bands[i+1:]:
            if row!=side and abs(x-u)<THICKNESS and r+R>DISTANCE:
                assert kind!=type_other and (other-number if kind=="P" else number-other)==1
                assert math.isclose(x,u,abs_tol=1e-6)
        for sx,_ in kit["supports"]:
            assert x>=sx+4.8 or x+THICKNESS<=sx
    assert DISTANCE-TIP-HUB>.45 and AXIS_HEIGHT>TIP
    return {"rapport_conduite":contact,"marge_moyeu":DISTANCE-TIP-HUB,
            "rayon":TIP,"entraxe":DISTANCE}


def sheet(folder, name, width, placed):
    objects=[]
    for tag,mesh,tone,x,y in placed:
        v=np.asarray(mesh.v)
        lo,hi=v.min(axis=0),v.max(axis=0)
        pos=(x-lo[0],y-lo[1],-lo[2])
        assert x>=2 and y>=2 and x+hi[0]-lo[0]<=width-2. and y+hi[1]-lo[1]<=width-2
        objects.append((tag,mesh,tone,0.,pos))
    f=folder/f"{name}.3mf"
    write_3mf(f,objects)
    ns={"m":"http://schemas.microsoft.com/3dmanufacturing/core/2015/02"}
    with zipfile.ZipFile(f) as z:
        assert not z.testzip()
        root=ET.fromstring(z.read("3D/3dmodel.model"))
    bounds={}
    for o in root.findall("m:resources/m:object",ns):
        xy=np.array([[float(v.attrib[a]) for a in "xyz"] for v in o.findall("m:mesh/m:vertices/m:vertex",ns)])
        bounds[o.attrib["id"]]=xy.min(axis=0),xy.max(axis=0)
    placed_boxes=[]
    for o in root.findall("m:build/m:item",ns):
        lo,hi=bounds[o.attrib["objectid"]]
        t=np.array(list(map(float,o.attrib["transform"].split()))[-3:])
        lo,hi=lo+t,hi+t
        assert min(lo[:2])>=1.99 and max(hi[:2])<=width-1.99 and abs(lo[2])<1e-6
        for a,b in placed_boxes:
            assert max(np.maximum(a[:2]-hi[:2],lo[:2]-b[:2]))>=1.9999
        placed_boxes.append((lo,hi))
    return f.name,Counter(x[0] for x in placed)


def print_files(folder,parts,recipe,n):
    folder.mkdir(parents=True,exist_ok=True)
    component_dir=folder/"STL"
    component_dir.mkdir(exist_ok=True)
    for name in recipe:
        parts[name][0].stl(component_dir/(name+".stl"))
    trays=folder/"Plateaux_256mm"
    trays.mkdir(exist_ok=True)
    roster=[]

    def emit(title,sequence,coords, repeats=1):
        placed=[(name,*parts[name],*point) for name,point in zip(sequence,coords,strict=True)]
        filename,counts=sheet(trays,title,256.,placed)
        roster.append([filename,repeats,dict(counts)])

    normal, special = "01_Rotor_standard","02_Rotor_pont_49_50"
    corners=[(2.2+x*126.,2.2+y*126.) for y in (0,1) for x in (0,1)]
    if n==100:
        emit("01_Quatre_rotors_standard_imprimer_24_fois",[normal]*4,corners,24)
        emit("02_Deux_rotors_standard_et_deux_rotors_pont",[normal,normal,special,special],corners)
    else:
        emit("01_Quatre_rotors_standard",[normal]*4,corners)
        emit("02_Deux_rotors_pont",[special,special],corners[:2])
    key="03_Volant_entree"
    window_end="04_Flasque_deux_axes"
    emit("03_Volant_et_flasques",[key,window_end,window_end],
         [(2.2,2.2),(107.,2.2),(107.,89.)])
    light=[]
    for name,num in recipe.items():
        if name not in (normal,special,key,window_end):
            light.extend([name]*num)
    # Les appuis et la jauge à gauche, les bagues sur une grille de 13 mm.
    supports=[x for x in light if x in ("05_Appui_median","10_Jauge_d_entraxe")]
    shoes=[x for x in light if x.startswith(("11_","12_"))]
    shims=[x for x in light if x not in supports and x not in shoes]
    coords=[(2.2,2.2),(29.,2.2),(2.2,102.)]
    coords.extend((57.+13*(i%15),2.2+13*(i//15)) for i in range(len(shims)))
    coords.extend([(2.2,136.),(52.2,136.),(107.,107.),(150.,107.)])
    emit("04_Appuis_bagues_et_jauge",supports+shims+shoes,coords)
    actual=Counter()
    for _,repeat,items in roster:
        actual.update({key:repeat*q for key,q in items.items()})
    assert actual==recipe
    return roster


def main():
    contact=verify_teeth()
    print(f"Rapport de conduite {contact:.3f}",flush=True)
    e,m=frames()
    common={
        "01_Rotor_standard":(supported_rotor(GAP),DARK),
        "02_Rotor_pont_49_50":(supported_rotor(GAP+EXTENSION),DARK),
        "03_Volant_entree":(supported_rotor(FIRST-37.,True),GOLD),
        "04_Flasque_deux_axes":(e,DARK),
        "05_Appui_median":(m,GRAPHITE),
        "10_Jauge_d_entraxe":(plate((0,83.4,-7.2,7.2),
                              [(8.,0,4.11,48,0),(8.+DISTANCE,0,4.11,48,0)],2.4),IVORY),
        "11_Semelle_flasque":(shoe(12.26,DISTANCE+28.28,48.,102.),DARK),
        "12_Semelle_appui":(shoe(5.06,24.28,40.,30.),GRAPHITE),
    }
    report={}
    folder=ROOT/"Impression"
    folder.mkdir(exist_ok=True)
    calibrage=folder/"03_Bagues_ajustage"
    calibrage.mkdir(exist_ok=True)
    for l in (.4,.6,.8,1.,1.2,1.4,1.6,1.8,2.,2.2,2.4):
        spacer(l).stl(calibrage/f"Bague_{l:.1f}_mm.stl")
    for count in (6,100):
        kit=kit_model(count)
        kit["controles"]=check_geometry(kit,contact)
        parts,nodes,recipe,groups=assemble(kit,common)
        kit["plateaux"]=print_files(folder/("01_Prototype_6_etages" if count==6 else "02_Montage_100_etages"),parts,recipe,count)
        kit["quantites"],kit["arbres"]=recipe,groups
        path=ROOT/f"GOGOL_Deux_Axes_{count}_Assemble.3mf"
        write_3mf(path,[(name,mesh,tone,t,(x+10.,y,z)) for name,mesh,tone,t,(x,y,z) in nodes])
        with zipfile.ZipFile(path) as archive:
            assert archive.testzip() is None
        print(f"{count} étages · {sum(recipe.values())-1} pièces montées · {sum(item[1] for item in kit['plateaux'])} plateaux",flush=True)
        report[count]=kit
    (ROOT/"Implantation.json").write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding="utf8")


if __name__=="__main__":
    main()
