using System;
using System.Drawing;
using System.Drawing.Drawing2D;
using System.Drawing.Imaging;
using System.IO;
using System.Runtime.InteropServices;

public class Bad14 {
    // Artwork coordinates are percentages of the finished width, from top left.
    static Color Tone(int n) { return Color.FromArgb(n,n,n); }
    static void Letter(Graphics g,string s,string family,float width,float height,float cx,float cy,int tone,double mm) {
        using(var path=new GraphicsPath())
        using(var font=new FontFamily(family))
        using(var brush=new SolidBrush(Tone(tone))) {
            path.AddString(s,font,(int)FontStyle.Bold,40,new PointF(0,0),StringFormat.GenericTypographic);
            var b=path.GetBounds();
            float scale=Math.Min(width/b.Width,height/b.Height);
            if(b.Height*scale*mm/100<2) throw new ArgumentException("Texte trop long pour cette largeur : "+s+". Augmenter la largeur ou abreger.");
            using(var m=new Matrix(scale,0,0,scale,cx-scale*(b.X+b.Width/2),cy-scale*(b.Y+b.Height/2))) {
                path.Transform(m); g.FillPath(brush,path);
            }
        }
    }
    struct V { public float x,y,z; public V(double a,double b,double c){x=(float)a;y=(float)b;z=(float)c;} }
    static void Tri(BinaryWriter w,V a,V b,V c) {
        double ux=b.x-a.x,uy=b.y-a.y,uz=b.z-a.z,vx=c.x-a.x,vy=c.y-a.y,vz=c.z-a.z;
        double x=uy*vz-uz*vy,y=uz*vx-ux*vz,z=ux*vy-uy*vx,len=Math.Sqrt(x*x+y*y+z*z);
        if(len==0) throw new InvalidDataException("Triangle de surface nulle");
        w.Write((float)(x/len));w.Write((float)(y/len));w.Write((float)(z/len));
        foreach(var p in new V[]{a,b,c}) {w.Write(p.x);w.Write(p.y);w.Write(p.z);} w.Write((ushort)0);
    }
    static void Quad(BinaryWriter w,V a,V b,V c,V d){Tri(w,a,b,c);Tri(w,a,c,d);}

    static double Clamp(double a) {return Math.Max(0,Math.Min(1,a));}
    static double Capsule(double x,double y,double x1,double y1,double x2,double y2,double r){
        double dx=x2-x1,dy=y2-y1,t=Clamp(((x-x1)*dx+(y-y1)*dy)/(dx*dx+dy*dy));
        dx=x-x1-t*dx;dy=y-y1-t*dy;return r-Math.Sqrt(dx*dx+dy*dy);
    }
    // Signed distances in design units, positive inside. Each glyph is sampled
    // separately from the perforations, keeping thin text off the open windows.
    static readonly double[][] Shapes={
        new double[]{0,44,6,32,15,26,22,20,32,14,39,9,42,3,58,3,61,9,68,14,78,20,85,26,94,32,100,44,94,63,84,79,65,92,55,98,45,98,35,92,16,79,6,63},
        new double[]{0,57,29,22,43,12,47,3,69,3,66,12,94,8,84,23,100,20,86,45,92,50,71,84,48,96,21,90,6,73}
    };
    static double Outline(double x,double y,int rank){
        double[] p=Shapes[rank-1]; double d=1e6; bool inside=false;
        for(int i=0,j=p.Length-2;i<p.Length;j=i,i+=2){
            double a=p[j],b=p[j+1],dx=p[i]-a,dy=p[i+1]-b;
            double t=Clamp(((x-a)*dx+(y-b)*dy)/(dx*dx+dy*dy));
            double ex=x-a-t*dx,ey=y-b-t*dy; d=Math.Min(d,ex*ex+ey*ey);
            if((b>y)!=(p[i+1]>y) && x<a+(y-b)*dx/dy)inside=!inside;
        }
        return (inside?1:-1)*Math.Sqrt(d);
    }
    static double Field(double x,double y,int rank,out double height){
        double edge=Outline(x,y,rank),d=edge;
        double slot=rank==1?Capsule(x,y,44,7,56,7,1.95):Capsule(x,y,50,7,63,7,1.95);
        d=Math.Min(d,-slot);
        double ridge=0, recess=0;
        if(rank==1){
            // A faceted fan with curved, tapered windows and raised central quills.
            double dy=52-y,dx=x-50,r=Math.Sqrt(dx*dx+dy*dy);
            double angle=Math.Atan2(dx,dy);
            double bend=angle-0.07*Math.Sin((r-16)/30*Math.PI);
            double pitch=0.236;
            double local=(bend/pitch-Math.Round(bend/pitch))*pitch;
            if(y<48 && r>10 && Math.Abs(bend)<1.32){
                double span=Clamp((r-15)/26);
                double env=Clamp((r-10)/8)*Clamp((45-r)/5);
                ridge=(2.9*Math.Max(0,1-Math.Abs(local)/(.5*pitch))+0.65*span)*env;
                if(Math.Abs(bend)>0.12){
                    double along=(r-30)/10.5;
                    double across=(Math.Abs(local)-pitch*.49)*r/1.48;
                    double opening=(1-Math.Sqrt(along*along+across*across))*1.48;
                    // Twin curved bindings span the open quills. 
                    double binding=Math.Min(Math.Abs(r-23),Math.Abs(r-26.5));
                    d=Math.Min(d,Math.Max(-opening,1.05-binding));
                    ridge=Math.Max(ridge,(1.45+0.65*Clamp(1-binding))*Clamp((2-binding)/0.75));
                }
            }
            // Domed shuttle cork and its recessed collar.
            double cork=Math.Pow((x-50)/6,2)+Math.Pow((y-44)/5,2);
            ridge=Math.Max(ridge,3.5*Math.Sqrt(Math.Max(0,1-cork)));
            recess=.82*Clamp((y-58)/2)*Clamp((84-y)/2)*Clamp((edge-3)/2);
        }else{
            for(int k=0;k<3;k++){
                double x1=19+15*k,y1=46-2*k,x2=41+20*k,y2=20-2*k;
                double cut=Capsule(x,y,x1,y1,x2,y2,1.65);
                d=Math.Min(d,-cut);
                double rail=Capsule(x,y,x1+4.6,y1,x2+4.6,y2,2.0);
                ridge=Math.Max(ridge,2.4*Clamp(rail/2));
            }
            // An orbital cut follows the curved foot of the graphite badge.
            double arc=Math.Abs(Math.Sqrt((x-40)*(x-40)+(y-64)*(y-64))-23);
            if(y>79 && x>27 && x<56) recess=0.85*Clamp(1-arc/0.95);
            recess+=0.95*Clamp((y-59)/2)*Clamp((84-y)/2)*Clamp((edge-3)/2);
        }
        height=3.5+ridge-recess+0.75*Math.Max(0,1-Math.Abs(edge-1.75)/1.25)-0.6*Clamp(1-d/1.2);
        return d;
    }
    struct Sample {public double x,y,h,d;}
    static Sample Cross(Sample a,Sample b){
        if(a.d<0){Sample swap=a;a=b;b=swap;}
        double t=a.d/(a.d-b.d);
        return new Sample{x=a.x+(b.x-a.x)*t,y=a.y+(b.y-a.y)*t,h=a.h+(b.h-a.h)*t,d=0};
    }
    static V Vertex(Sample p,double scale,bool top){return new V(p.x*scale,-p.y*scale,top?p.h:0);}
    static void Patch(BinaryWriter w,Sample[] face,Sample[] poly,double scale){
        int count=0;
        for(int i=0;i<3;i++){Sample a=face[i],b=face[(i+1)%3];
            if(a.d>0)poly[count++]=a;
            if((a.d>0)!=(b.d>0))poly[count++]=Cross(a,b);
        }
        for(int i=1;i<count-1;i++){
            Tri(w,Vertex(poly[0],scale,true),Vertex(poly[i],scale,true),Vertex(poly[i+1],scale,true));
            Tri(w,Vertex(poly[0],scale,false),Vertex(poly[i+1],scale,false),Vertex(poly[i],scale,false));
        }
        for(int i=0;i<count;i++){Sample a=poly[i],b=poly[(i+1)%count];
            if(a.d==0 && b.d==0)Quad(w,Vertex(a,scale,false),Vertex(b,scale,false),Vertex(b,scale,true),Vertex(a,scale,true));
        }
    }
    public static void Build(string nom,string prenom,double mm,int rank,string file){
        bool gold=rank==1;
        const int size=1000;
        byte[] mask=new byte[size*size*4];
        using(var bmp=new Bitmap(size,size,PixelFormat.Format32bppArgb)){
            using(var g=Graphics.FromImage(bmp)){
                g.Clear(Color.Black);g.ScaleTransform(10,10);g.SmoothingMode=SmoothingMode.AntiAlias;
                Letter(g,"WHO'S BAD 14","Arial",gold?78:72,7.5f,gold?50:46,54,245,mm);
                if(gold){
                    Letter(g,prenom,"Arial",64,6,50,65,230,mm);
                    Letter(g,nom.ToUpperInvariant(),"Arial",59,7,50,75,255,mm);
                    Letter(g,"I","Georgia",12,8,50,87,255,mm);
                }else{
                    Letter(g,"FINALISTE","Arial",60,9.3f,44,68,255,mm);
                    // Shuttle in flight. Raised outline, individual feather shafts and cork.
                    var state=g.Save();
                    g.TranslateTransform(43,80);g.RotateTransform(38);
                    using(var pen=new Pen(Tone(250),1.15f))
                    using(var brush=new SolidBrush(Tone(250))){
                        g.DrawPolygon(pen,new PointF[]{new PointF(-5,-4),new PointF(5,-4),new PointF(1.7f,2),new PointF(-1.7f,2)});
                        g.DrawLine(pen,-1.8f,-4,-0.6f,2);g.DrawLine(pen,1.8f,-4,0.6f,2);
                        g.FillEllipse(brush,-1.8f,1.8f,3.6f,3.6f);
                    }
                    g.Restore(state);
                }            }
            var data=bmp.LockBits(new Rectangle(0,0,size,size),ImageLockMode.ReadOnly,PixelFormat.Format32bppArgb);
            Marshal.Copy(data.Scan0,mask,0,mask.Length);bmp.UnlockBits(data);
        }
        const int n=512;var grid=new Sample[n,n];double step=102.0/(n-1);
        for(int j=0;j<n;j++)for(int i=0;i<n;i++){
            double x=-1.017+i*step,y=-1.033+j*step,h;
            double d=Field(x,y,rank,out h);
            int col=Math.Max(0,Math.Min(999,(int)(x*10))),row=Math.Max(0,Math.Min(999,(int)(y*10)));
            h+=1.05*mask[4*(row*size+col)]/255;
            grid[i,j]=new Sample{x=x,y=y,h=h,d=d};
        }
        var face=new Sample[3];var poly=new Sample[5];
        using(var w=new BinaryWriter(File.Create(file+".stl"))){
            w.Write(new byte[84]);
            for(int j=0;j<n-1;j++)for(int i=0;i<n-1;i++){
                face[0]=grid[i,j];face[1]=grid[i,j+1];face[2]=grid[i+1,j+1];
                Patch(w,face,poly,mm/100);
                face[1]=face[2];face[2]=grid[i+1,j];Patch(w,face,poly,mm/100);
            }
            uint count=(uint)((w.BaseStream.Position-84)/50);w.Seek(80,SeekOrigin.Begin);w.Write(count);
        }
        using(var preview=new Bitmap(n,n)){
            for(int j=1;j<n-1;j++)for(int i=1;i<n-1;i++){
                Sample p=grid[i,j];Color c=Color.FromArgb(27,32,38);
                if(p.d>0){
                    double gx=(grid[i+1,j].h-grid[i-1,j].h)/(2*step*mm/100);
                    double gy=(grid[i,j+1].h-grid[i,j-1].h)/(2*step*mm/100);
                    double light=Clamp(.44+.47*(.52*gx+.65*gy+.55)/Math.Sqrt(1+gx*gx+gy*gy)+.05*p.h);
                    c=Color.FromArgb((int)((gold?247:201)*light),(int)((gold?196:220)*light),(int)((gold?104:229)*light));
                }
                preview.SetPixel(i,j,c);
            }
            preview.Save(file+".png",ImageFormat.Png);
        }
    }
}


