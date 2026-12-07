const fs=require('fs'),path=require('path');const out=process.argv[2];fs.mkdirSync(out,{recursive:true});
const profile = [[-11.5,8.4],[-5.734,8.4],[-5.712,8.3],[-5.668,8.1],[-5.618,7.9],[-5.56,7.7],[-5.502,7.5],[-5.426,7.3],[-5.351,7.1],[-5.266,6.9],[-5.17,6.7],[-5.075,6.5],[-4.958,6.3],[-4.84,6.1],[-4.71,5.9],[-4.566,5.7],[-4.417,5.5],[-4.243,5.3],[-4.069,5.1],[-3.86,4.9],[-3.649,4.7],[-3.393,4.5],[-3.124,4.3],[-2.808,4.1],[-2.434,3.9],[-1.981,3.7],[-1.361,3.5],[0,3.32121],[1.361,3.5],[1.981,3.7],[2.434,3.9],[2.808,4.1],[3.124,4.3],[3.393,4.5],[3.649,4.7],[3.86,4.9],[4.069,5.1],[4.243,5.3],[4.417,5.5],[4.566,5.7],[4.71,5.9],[4.84,6.1],[4.958,6.3],[5.075,6.5],[5.17,6.7],[5.266,6.9],[5.351,7.1],[5.426,7.3],[5.502,7.5],[5.56,7.7],[5.618,7.9],[5.668,8.1],[5.712,8.3],[5.734,8.4],[11.5,8.4]];
function make(name,boxes,warp=false){const rounded = x => Math.round(x * 10000) / 10000;
boxes=boxes.map(([op,...limits])=>[op,...limits.map(rounded)]);
let coords=[0,1,2].map(a=>[...new Set(boxes.flatMap(b=>[b[1+2*a],b[2+2*a]]).concat(a===0&&warp?profile.map(p=>p[0]):[]))].sort((a,b)=>a-b));
let [X,Y,Z]=coords,V=[],T=[],idx=new Map(),filled=new Set();let key=(i,j,k)=>[i,j,k].join(',');
function vertex(i,j,k){let key0=key(i,j,k);if(idx.has(key0))return idx.get(key0);let x=X[i],z=Z[k];if(warp&&z>0){let i=profile.findIndex(([px])=>px>=x);if(i>0){let [xa,za]=profile[i-1],[xb,zb]=profile[i];z=z*(za+(zb-za)*(x-xa)/(xb-xa))/8.4;}}let n=V.push([x,Y[j],z])-1;idx.set(key0,n);return n}
for(let i=0;i<X.length-1;i++)for(let j=0;j<Y.length-1;j++)for(let k=0;k<Z.length-1;k++){let x=(X[i]+X[i+1])/2,y=(Y[j]+Y[j+1])/2,z=(Z[k]+Z[k+1])/2;let b=boxes.filter(b=>x>b[1]&&x<b[2]&&y>b[3]&&y<b[4]&&z>b[5]&&z<b[6]).pop();if(b&&b[0])filled.add(key(i,j,k))}
for(let s of filled){let [i,j,k]=s.split(',').map(Number);for(let a=0;a<3;a++)for(let d of [-1,1]){let n=[i,j,k];n[a]+=d;if(filled.has(key(...n)))continue;let q=[[0,0],[1,0],[1,1],[0,1]].map(([u,v])=>{let t=[i,j,k];t[a]+=+(d>0);t[(a+1)%3]+=u;t[(a+2)%3]+=v;return vertex(...t)});if(d<0)q.reverse();T.push([q[0],q[1],q[2]],[q[0],q[2],q[3]])}}
let edges=new Map();for(let t of T)for(let i=0;i<3;i++){let a=t[i],b=t[(i+1)%3],s=[Math.min(a,b),Math.max(a,b)].join();edges.set(s,(edges.get(s)||0)+1)}if([...edges.values()].some(n=>n!==2))throw Error(name);
let buf=Buffer.alloc(84+50*T.length);buf.writeUInt32LE(T.length,80);T.forEach((t,i)=>t.forEach((v,j)=>V[v].forEach((x,k)=>buf.writeFloatLE(x,84+50*i+12+j*12+k*4))));fs.writeFileSync(path.join(out,name+'.stl'),buf)}


const box=(...dims)=>[1,...dims];
const cut=(...dims)=>[0,...dims];
const hole=(x,y,z0=-1,z1=100)=>cut(x-5.4,x+5.4,y-5.4,y+5.4,z0,z1);
const [phoneLength=150,phoneWidth=80,phoneDepth=17]=process.argv.slice(3).map(Number);
if (![phoneLength,phoneWidth,phoneDepth].every(Number.isFinite) ||
  phoneLength<125||phoneLength>180||phoneWidth<62||phoneWidth>100||phoneDepth<8||phoneDepth>23) {
  throw Error('Dimensions admises en mm : 125–180 × 62–100 × 8–23.');
}
const half=phoneLength/2+0.65, height=phoneWidth+1.5;
const floor=6, reach=floor+phoneDepth+1.3, top=reach+3.8;
const rail=5.5, rim=half+rail, earX=half-22, earY=-18;
const capY=height+9.5;
const body=[
  box(-rim,rim,0,8,0,floor),
  box(-rim,rim,height-8,height,0,floor),
  box(-rim,rim,height/2-11,height/2+11,0,floor),
  box(-23,23,0,height,0,floor),
  box(-rim,-half+8,0,height,0,floor),
  box(half-8,rim,0,height,0,floor),
  box(-rim,rim,-rail,0,0,top),
  box(-rim,rim,0,2.1,reach,top),
  box(-rim,-half,0,height,0,top),
  box(half,rim,0,height,0,top),
  box(-half,-half+2.1,0,height,reach,top),
  box(half-2.1,half,0,height,reach,top),
  box(-18,18,height-6,capY+9,0,6),
  ...[-earX,earX].flatMap(x=>[box(x-14,x+14,-32,0,0,11),box(x-14,x+14,-4,4,0,6)]),
  cut(-half+14,half-14,-2.2,0.01,6,reach),
  hole(0,capY),
  ...[-earX,earX].map(x=>hole(x,earY)),
  ...[-17,17].map(x=>cut(x-2.1,x+2.1,height/2-2.55,height/2+2.55,2,6.5)),
];
make('01_berceau_3_bords',body);
const cap=[
  box(-rim-4.6,rim+4.6,height+0.35,height+8,0,top-6),
  box(-rim-4.6,-rim-0.35,height-9,height+8,0,top-6),
  box(rim+0.35,rim+4.6,height-9,height+8,0,top-6),
  box(-half+2.5,half-2.5,height-4.2,height+1,reach-6,top-6),
  box(-13,13,height+4,capY+8,0,top-5.2),
  cut(-half+14,half-14,height+0.3,height+2.5,0,reach-6),
  ...[-half+8,half-8].map(x=>cut(x-3.15,x+3.15,height-0.2,height+4.35,4,9.3)),
  hole(0,capY),
];
make('02_traverse_haute',cap);
// This 18 mm slice checks the complete width and the under-lip clearance.
make('00_gabarit_coque',[
  box(-rim,rim,0,18,0,floor),
  box(-rim,-half,0,18,floor,top),
  box(half,rim,0,18,floor,top),
  box(-rim,-half+2.1,0,18,reach,top),
  box(half-2.1,rim,0,18,reach,top),
]);
for(const thickness of [1,2,3,4]){
  make('Cale_dos_'+thickness+'mm',[
    box(-20,20,-4,4,3.6,3.6+thickness),
    ...[-17,17].map(x=>box(x-1.95,x+1.95,-2.36,2.36,0,3.6)),
  ]);
}
// TPU side liners rest against the rails and are held between the floor, the phone and the cap.
for(const thickness of [1,1.5]){
  make("Cale_haut_"+String(thickness).replace(".","p")+"mm",[
    box(-5,5,-4,4,0,thickness),
    box(-2.98,2.98,-2.49,2.49,thickness,thickness+3.6),
  ]);
}
for(const thickness of [0.6,1,1.5]){
  make('Cale_L_'+String(thickness).replace('.','p')+'mm',[
    box(0,thickness+3,0,height-1,0,1.2),
    box(0,thickness,0,height-1,1.2,11.2),
  ]);
}
for(const side of [-1,1]){
  const span=side===1?[-23,56]:[-56,23];
  make(side===1?'03_collier_gauche':'04_collier_droit',[
    box(...span,-14.5,14.5,0,8.4),
    hole(-15,0),hole(15,0),
    hole(side*41,0),
  ],true);
}
make('05_chapeau_collier',[
  box(-23,23,-14.5,14.5,0,8.4),
  hole(-15,0),hole(15,0),
],true);
make('06_bras_indexe',[
  box(0,151,-15,15,0,11),
  ...[15,45,75,105,135].map(x=>hole(x,0)),
]);
make('07_equerre_90',[
  box(-15,15,0,36,0,11),
  box(-15,15,0,12,0,40),
  hole(0,24),
  cut(-5.4,5.4,-1,13,22.6,33.4),
]);
for(const thickness of [1,1.5,2]){
  make('Garniture_TPU_'+String(thickness).replace('.','p')+'mm',[
    box(-4.7,4.7,-13.8,13.8,0,thickness),
  ]);
}

// Both surfaces use the same helix, with 0.38 mm radial fit allowance.
const angularSteps=48, pitch=3.2, core=3.9, crest=5.05;
function threadRadius(theta,z){
  const phase=((z/pitch-theta/(2*Math.PI))%1+1)%1;
  const flank=Math.min(phase,1-phase);
  return core+(crest-core)*Math.max(0,Math.min(1,(0.39-flank)/0.30));
}
function threadedPart(name,length,nut){
  const points=[],faces=[];
  function ring(z,radius){
    return Array.from({length:angularSteps},(_,i)=>{
      const theta=i*2*Math.PI/angularSteps;
      const r=typeof radius==='function'?radius(theta,z):radius;
      return points.push([r*Math.cos(theta),r*Math.sin(theta),z])-1;
    });
  }
  function bridge(a,b){
    for(let i=0;i<angularSteps;i++){
      const j=(i+1)%angularSteps;
      faces.push([a[i],a[j],b[j]],[a[i],b[j],b[i]]);
    }
  }
  function disk(r,z,up){
    const mid=points.push([0,0,z])-1;
    for(let i=0;i<angularSteps;i++){
      const j=(i+1)%angularSteps;
      faces.push(up?[mid,r[i],r[j]]:[mid,r[j],r[i]]);
    }
  }
  const levels=Math.ceil(length/0.13);
  const rings=Array.from({length:levels+1},(_,i)=>{
    const z=i*length/levels;
    return ring(z+(nut?0:5),(theta)=>{
      const radius=threadRadius(theta,z);
      if(nut) return Math.max(radius+0.38,5.52-1.22*Math.min(z,length-z));
      const lead=Math.min(1,(length-z)/1.9);
      return core+(radius-core)*lead;
    });
  });
  const grip=theta=>10.6+1.15*Math.cos(theta*8);
  if(nut){
    const bottom=ring(0,grip), upper=ring(length,grip);
    bridge(bottom,upper);
    bridge(rings[0],bottom);
    bridge(upper,rings.at(-1));
    for(let i=rings.length-1;i>0;i--)bridge(rings[i],rings[i-1]);
  }else{
    const bottom=ring(0,grip), upper=ring(5,grip);
    disk(bottom,0,false);
    bridge(bottom,upper);
    bridge(upper,rings[0]);
    for(let i=1;i<rings.length;i++)bridge(rings[i-1],rings[i]);
    disk(rings.at(-1),length+5,true);
  }
  const binary=Buffer.alloc(84+50*faces.length);
  binary.writeUInt32LE(faces.length,80);
  faces.forEach((face,i)=>face.forEach((point,j)=>points[point].forEach((value,k)=>
    binary.writeFloatLE(value,84+50*i+12+j*12+k*4))));
  fs.writeFileSync(path.join(out,name+'.stl'),binary);
}
threadedPart('08_ecrou_molette_3D',11.2,true);
for(const length of [25,31,37,43,49]){
  threadedPart('09_vis_3D_'+length+'mm',length,false);
}





