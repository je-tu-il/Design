"""Vue du mécanisme à deux tiges à partir de la géométrie du kit."""
from pathlib import Path
import math
import sys

from PIL import Image, ImageDraw, ImageFont

root=Path(__file__).resolve().parent/'kit'
sys.path.insert(0,str(root))
from generer import ANGLES, AXIS_HEIGHT, DISTANCE, FLYWHEEL, FRAME, LARGE, RADII, TIP, kit_model, polar, window_bounds

S=2
im=Image.new('RGB',(1640*S,1072*S),'#161a1d')
d=ImageDraw.Draw(im)
fonts=Path('C:/Windows/Fonts')
title=fonts/'georgia.ttf'
regular=fonts/'arial.ttf'
bold=fonts/'arialbd.ttf'
mono=fonts/'consola.ttf'
muted='#b9c0bf'
gold='#e8bd8b'
white='#f2ede2'


def px(point):
    return tuple(round(v*S) for v in point)


def label(x,y,s,n=17,c=muted,f=regular,a=None):
    d.text(px((x,y)),s,font=ImageFont.truetype(f,S*n),fill=c,anchor=a)


def poly(q,fill,edge=None):
    d.polygon([px(p) for p in q],fill=fill,outline=edge)


def line(q,color,w=1):
    d.line([px(p) for p in q],fill=color,width=max(1,round(w*S)))


def card(bounds):
    d.rounded_rectangle(tuple(round(v*S) for v in bounds),radius=14*S,fill='#20262b',outline='#3b474e',width=S)


def render(kit,origin,scale,depth_slant=.32,rotation=.71):
    ox,oy=origin
    def project(x,y,z):
        return ox+scale*(-.91*x+rotation*y),oy+scale*(-depth_slant*x-.27*y-.88*z)

    def ringface(x,ya,za,profile,phase,fill,edge,slot=True,fly=False):
        outline=[project(x,ya+r*math.cos(a+phase),za+r*math.sin(a+phase)) for a,r in zip(ANGLES[::4],profile[::4])]
        if not slot:
            poly(outline,fill,edge)
            return
        points=[px(p) for p in outline]
        left,top=min(x for x,_ in points)-1,min(y for _,y in points)-1
        right,bottom=max(x for x,_ in points)+2,max(y for _,y in points)+2
        surface=Image.new('RGBA',(right-left,bottom-top),(0,0,0,0))
        painter=ImageDraw.Draw(surface)
        local=lambda p:(p[0]-left,p[1]-top)
        painter.polygon([local(p) for p in points],fill=fill,outline=edge)
        for j in range(8):
            step=math.tau/8
            angles=[j*step+.17+(step-.34)*i/20 for i in range(21)]
            boundaries=[]
            for i in (0,1):
                seq=angles if i==0 else angles[::-1]
                for a in seq:
                    r=window_bounds(a,fly)[i]
                    boundaries.append(local(px(project(x,ya+r*math.cos(a+phase),za+r*math.sin(a+phase)))))
            painter.polygon(boundaries,fill=(0,0,0,0))
        im.paste(surface,(left,top),surface)

    def rotor(x,row,length,phase,index,drive=False):
        y=0 if row==0 else DISTANCE
        r=49.7 if drive else TIP
        profile=FLYWHEEL if drive else RADII[LARGE]
        front=('#946f4f','#dec09a') if drive else ('#2c383f','#657481')
        # Vue de la tranche, puis face avant ajourée.
        ringface(x+2.8,y,AXIS_HEIGHT,profile,phase,front[0],front[1],True,drive)
        for i in range(0,len(ANGLES),12):
            a=ANGLES[i]+phase
            b=ANGLES[(i+12)%len(ANGLES)]+phase
            if math.cos(a-.86)<-.02:
                continue
            ra=profile[i]
            rb=profile[(i+12)%len(ANGLES)]
            uy,uz=polar(ra,a)
            vy,vz=polar(rb,b)
            strength=math.cos(a-1.45)*.48+.52
            l=int(43+43*strength)
            shade=(l+24,l+12,l+2) if drive else (l-7,l+1,l+7)
            poly([project(x,y+uy,AXIS_HEIGHT+uz),project(x,y+vy,AXIS_HEIGHT+vz),
                  project(x+2.8,y+vy,AXIS_HEIGHT+vz),project(x+2.8,y+uy,AXIS_HEIGHT+uz)],shade)
        ringface(x,y,AXIS_HEIGHT,profile,phase,*front,True,drive)
        t=math.pi/2
        q=[]
        for advance,delta in ((.20,-.009),(2.53,-.009),(2.53,.009),(.20,.009)):
            q.append(project(x+advance,y+r*math.cos(t+delta),AXIS_HEIGHT+r*math.sin(t+delta)))
        if not drive:
            poly(q,'#e9bf8a' if index%10==0 else '#f0ead7')

    def stand(x,low,high,h,thickness,color,window=False):
        shape=[(low,0),(high,0),(high,h-3),(high-4,h),(low+4,h),(low,h-3)]
        f=[project(x,y,z) for y,z in shape]
        b=[project(x+thickness,y,z) for y,z in shape]
        poly(b,'#273037','#4f5b63')
        poly((f[2],f[3],b[3],b[2]),'#536069')
        poly((f[3],f[4],b[4],b[3]),'#536069')
        poly(f,color,'#6a777d')
        if window:
            poly([project(x,DISTANCE/2+19.5*math.cos(math.pi/8+i*math.tau/8),
                          34+19.5*math.sin(math.pi/8+i*math.tau/8)) for i in range(8)],'#171d21','#758087')

    def steel(x,y):
        for x0,x1,r,fill,edge in ((x+.8,x+7.4,7.2,'#6a7475','#9baba8'),(x,x+7.,4.,'#a8b4b2','#cad3ce')):
            f=[project(x0,y+r*math.cos(i*math.tau/36),AXIS_HEIGHT+r*math.sin(i*math.tau/36)) for i in range(36)]
            b=[project(x1,y+r*math.cos(i*math.tau/36),AXIS_HEIGHT+r*math.sin(i*math.tau/36)) for i in range(36)]
            poly(b,fill)
            for i in range(36):
                j=(i+1)%36
                poly((f[i],f[j],b[j],b[i]),fill)
            poly(f,fill,edge)

    back=kit['back']
    shadow=[project(x,y,-2) for x,y in ((-8,-17),(back+30,-17),(back+30,DISTANCE+26),(-8,DISTANCE+26))]
    poly(shadow,'#191e21')
    stand(back,-14,DISTANCE+14,84.,12.,'#404b52')
    # Chaque élément est dessiné du fond vers l'avant.
    actions=[(s['x']+.33*DISTANCE*s['row'],'rotor',s) for s in kit['stages']]
    actions.extend((x+.33*DISTANCE*row,'stand',(x,row)) for x,row in kit['supports'])
    actions.append((37+.33*DISTANCE,'volant',None))
    for _,kind,data in sorted(actions,key=lambda e:e[0],reverse=True):
        if kind=='rotor':
            rotor(data['x'],data['row'],data['length'],data['phi'],data['n'])
        elif kind=='volant':
            rotor(37,1,14.8,0.,0,True)
        else:
            x,row=data
            y=DISTANCE*row
            stand(x,y-12,y+12,82.5,4.8,'#4a585e')
    stand(8,-14,DISTANCE+14,84.,12.,'#39454d',True)
    for y in (0,DISTANCE):
        steel(0,y)


label(66,46,'G O G O L',17,gold,bold)
label(64,77,'Deux axes',79,white,title)
label(69,179,'Deux empilements de 50 roues · une seule transmission',23,muted)
label(1572,66,'10¹⁰⁰',61,gold,title,'ra')
label(1573,143,'TOURS DE VOLANT',15,muted,bold,'ra')
line([(67,218),(1574,218)],'#4d5960')
card((65,242,1575,775))
label(85,260,'ASSEMBLAGE COMPLET',15,gold,bold)
label(1548,257,'560 × 191 × 133 mm',15,gold,mono,'ra')
render(kit_model(100),(1240,733),1.575,.32,.91)
card((65,798,831,1017))
label(86,819,'PROTOTYPE · 6 ÉTAGES',15,gold,bold)
render(kit_model(6),(537,989),1.25,.22,.85)
card((851,798,1575,1017))
label(875,826,'18 dents vers 180',31,white,title)
line([(876,879),(1550,879)],'#465259')
label(877,900,'Les roues impaires sont sur la tige A.',17,muted)
label(877,932,'Les roues paires sont sur la tige B.',17,muted)
label(877,964,'Entraxe 67,32 mm  /  tiges lisses Ø8 mm',16,gold,mono)
im.resize((1640,1072),Image.Resampling.LANCZOS).save(root/'Apercu_3D.png',optimize=True)
