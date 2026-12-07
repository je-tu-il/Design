"""Aperçu du socle et des rotors depuis les cotes du modèle."""
from pathlib import Path
import math
import sys

from PIL import Image, ImageDraw, ImageFont

root = Path(__file__).resolve().parent / "kit"
sys.path.insert(0, str(root))
from generer import MODULE, PITCH, PLANES, PCB, DEPTH, polar, rotor_angle, teeth

ratio = 2
canvas = Image.new("RGB", (1640*ratio, 1060*ratio), "#171b1e")
d = ImageDraw.Draw(canvas)
georgia = Path("C:/Windows/Fonts/georgia.ttf")
arial = Path("C:/Windows/Fonts/arial.ttf")
bold = Path("C:/Windows/Fonts/arialbd.ttf")
mono = Path("C:/Windows/Fonts/consola.ttf")
ivory, dim, gold = "#f1ede5", "#b7bfc2", "#e6b784"


def P(p):
    return tuple(round(v*ratio, 2) for v in p)


def text(x, y, string, size, color=ivory, face=arial, anchor=None):
    d.text(P((x,y)), string, font=ImageFont.truetype(face,size*ratio),fill=color,anchor=anchor)


def line(points, color, width=1):
    d.line([P(p) for p in points], fill=color, width=max(1,round(width*ratio)))


def poly(points, color, border=None):
    d.polygon([P(p) for p in points],fill=color,outline=border)


def frame(a,b):
    d.rounded_rectangle([P(a),P(b)],radius=13*ratio,fill="#20262a",outline="#3a474e",width=2)


def view(count, origin, scale, extra="", incline=.09):
    ox,oy = origin
    def project(x,y,z=0):
        return ox+scale*(x+.29*y),oy+scale*(incline*x+.57*y-.86*z)

    def shape(points,x,y,z,h,color,side,bevel=None):
        top = [project(x+a,y+b,z) for a,b in points]
        bottom = [project(x+a,y+b,z-h) for a,b in points]
        poly(bottom,side)
        for i in range(len(points)):
            j=(i+1)%len(points)
            if top[j][0]<top[i][0]:
                poly((top[i],top[j],bottom[j],bottom[i]),side)
        poly(top,color,bevel)

    def disk(r,n=44):
        return [polar(r,math.tau*i/n) for i in range(n)]

    last = (count+.5)*PITCH
    cuts = [-28]+[1.5*PITCH+3*i*PITCH for i in range((count+1)//3+1)
                  if 1.5*PITCH+3*i*PITCH < last]+[last]
    for left,right in zip(cuts,cuts[1:]):
        outline = ((left+.19,-DEPTH),(right-.19,-DEPTH),(right-.19,DEPTH),(left+.19,DEPTH))
        shape(outline,0,0,PCB,PCB,"#3b464c","#252d32","#536169")

    outline = {n:teeth(n) for n in (10,100)}
    angles = rotor_angle(count)
    for i in range(1,count+1):
        mode=(i-1)%3
        bottom=PLANES[1] if mode==1 else PLANES[0]
        shape(disk(2.38),i*PITCH,0,bottom-.15,bottom-PCB-.15,"#7e8991","#47535a")
    parts = [(PLANES[0],0,10,0.)]
    for i in range(1,count+1):
        mode=(i-1)%3
        parts += [(PLANES[mode],i,100,angles[i]),(PLANES[(mode+1)%3],i,10,angles[i])]
    for base,stage,n,phi in sorted(parts):
        col = (("#b6b3a6","#766f65","#d0c9ba"),("#c9c4b0","#8a8070","#ded5ba"),("#e1dcca","#958873","#f6eed9"))[round((base-8.2)/5.6)]
        if n==10:
            col=("#8196a3","#465563","#aabac4")
        shape([polar(r,a+phi) for a,r in outline[n]],stage*PITCH,0,base+2.8,2.8,*col)
    for i in range(count+1):
        x=i*PITCH
        if i==0:
            shape(disk(3.1,18),x,0,23.8,12,"#607988","#4c5c66")
            shape(((-22.5,-5.15),(5.5,-5.15),(5.5,5.15),(-22.5,5.15)),0,0,27.3,3.5,
                  "#c49a70","#775535","#dfba96")
            shape(disk(4.55),-17,0,41.5,14.2,"#e4bb8f","#977452","#f2ca9d")
            shape(disk(2.48,23),0,0,30.9,2.5,"#2c353b","#121719")
            continue
        top=16.6 if (i-1)%3==0 else 22.2
        shape(disk(2.45),x,0,23.2,23.2-top,"#9aa7ac","#495861")
        is_gold=i%10==0
        pallet = ("#d7a875","#856448","#e9bf91") if is_gold else ("#718c9b","#3a535f","#a8bec6")
        shape(disk(10.6),x,0,25.85,2.65,*pallet)
        shape(disk(10),x,0,26.45,.60,*pallet)
        for j in range(10):
            a = -math.pi/2 + j*math.tau/10
            ux,uy = polar(7.2 if not j else 8.05,a)
            vx,vy = polar(9.45,a)
            line((project(x+ux,uy,26.46),project(x+vx,vy,26.46)),"#f4e6ca",.75 if not j else .48)
        shape(disk(2.3,24),x,0,30.47,2.6,"#333d44","#21252b","#586063")
        poly([project(x,-38.8+2,PCB+.02),project(x-1.9,-40,PCB+.02),project(x+1.9,-40,PCB+.02)],"#e7c49c")
    if extra:
        for j in range(1,count+1):
            a,b=project(j*PITCH,DEPTH+9,0)
            text(a,b,f"{j:03d}",14,gold if j%10==0 else dim,mono,anchor="mm")


text(67,47,"G O G O L",17,gold,bold)
text(65,78,"Une seule ligne",77,ivory,georgia)
text(69,182,"100 roues composées · un rapport de 10 à 1 par étage",22,dim)
text(1571,66,"10¹⁰⁰",61,gold,georgia,anchor="ra")
text(1570,145,"TOURS DE MANIVELLE",15,dim,bold,anchor="ra")
line(((67,221),(1572,221)),"#46535b")
frame((65,247),(1574,599))
text(86,265,"DÉBUT DE LA LIGNE · ÉTAGES 001 À 016",15,gold,bold)
view(16,(165,436),2.08,extra="ids",incline=.047)

frame((65,622),(784,900))
text(86,642,"PROTOTYPE · 4 ÉTAGES",15,gold,bold)
view(4,(209,795),2.75,extra="ids",incline=.052)
frame((803,622),(1574,900))
text(827,647,"Entraxe constant, trois hauteurs",30,ivory,georgia)
text(829,702,"39,60 mm entre axes  /  Ø73,44 mm par grande roue",18,dim)
text(829,742,"A   roue basse       B   roue médiane       C   roue haute",17,gold,mono)
line(((829,784),(1546,784)),"#46535b")
text(829,809,"Une roue de 100 dents et son pignon de 10 dents",17,dim)
text(829,841,"sont imprimés ensemble pour chaque étage.",17,dim)

text(66,927,"LONGUEUR TOTALE",14,gold,bold)
x0,x1=67,1573
line(((x0,966),(x1,966)),"#667883",2)
for i in range(101):
    x=x0+(x1-x0)*i/100
    line(((x,959 if i%10==0 else 963),(x,973)),gold if i%10==0 else "#81949b",
         1.4 if i%10==0 else .65)
    if i%10==0:
        text(x,985,f"{i:03d}",12,gold,mono,anchor="ma")
text(1572,924,"4,03 m  ×  86 mm  ×  42 mm",18,gold,mono,anchor="ra")
canvas.resize((1640,1060),Image.Resampling.LANCZOS).save(root/"Apercu_3D.png",optimize=True)
