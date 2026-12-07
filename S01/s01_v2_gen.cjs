const fs=require('fs'),path=require('path');const out=process.argv[2];fs.mkdirSync(out,{recursive:true});
let profile=fs.readFileSync(process.argv[3],'utf8').replace(/^\uFEFF/,'').trim().split(';').map(s=>s.split(',').map(Number));
function make(name,boxes,warp=false){let coords=[0,1,2].map((a)=>[...new Set(boxes.flatMap(b=>[b[1+2*a],b[2+2*a]]).concat(a===0&&warp?profile.map(p=>p[0]):[]))].sort((a,b)=>a-b));
let [X,Y,Z]=coords,V=[],T=[],idx=new Map(),filled=new Set();let key=(i,j,k)=>[i,j,k].join(',');
function vertex(i,j,k){let key0=key(i,j,k);if(idx.has(key0))return idx.get(key0);let x=X[i],z=Z[k];if(warp&&z>0){let i=profile.findIndex(([px])=>px>=x);if(i>0){let [xa,za]=profile[i-1],[xb,zb]=profile[i];z=z*(za+(zb-za)*(x-xa)/(xb-xa))/8.4;}}let n=V.push([x,Y[j],z])-1;idx.set(key0,n);return n}
for(let i=0;i<X.length-1;i++)for(let j=0;j<Y.length-1;j++)for(let k=0;k<Z.length-1;k++){let x=(X[i]+X[i+1])/2,y=(Y[j]+Y[j+1])/2,z=(Z[k]+Z[k+1])/2;let b=boxes.filter(b=>x>b[1]&&x<b[2]&&y>b[3]&&y<b[4]&&z>b[5]&&z<b[6]).pop();if(b&&b[0])filled.add(key(i,j,k))}
for(let s of filled){let [i,j,k]=s.split(',').map(Number);for(let a=0;a<3;a++)for(let d of [-1,1]){let n=[i,j,k];n[a]+=d;if(filled.has(key(...n)))continue;let q=[[0,0],[1,0],[1,1],[0,1]].map(([u,v])=>{let t=[i,j,k];t[a]+=+(d>0);t[(a+1)%3]+=u;t[(a+2)%3]+=v;return vertex(...t)});if(d<0)q.reverse();T.push([q[0],q[1],q[2]],[q[0],q[2],q[3]])}}
let edges=new Map();for(let t of T)for(let i=0;i<3;i++){let a=t[i],b=t[(i+1)%3],s=[Math.min(a,b),Math.max(a,b)].join();edges.set(s,(edges.get(s)||0)+1)}if([...edges.values()].some(n=>n!==2))throw Error(name);
let buf=Buffer.alloc(84+50*T.length);buf.writeUInt32LE(T.length,80);T.forEach((t,i)=>t.forEach((v,j)=>V[v].forEach((x,k)=>buf.writeFloatLE(x,84+50*i+12+j*12+k*4))));fs.writeFileSync(path.join(out,name+'.stl'),buf)}

const box=(...dimensions)=>[1,...dimensions];
const cut=(...dimensions)=>[0,...dimensions];
const recess=(x,y,w,d,z0,z1)=>cut(x-w/2,x+w/2,y-d/2,y+d/2,z0,z1);
const clearance=(x,y,z0=-1,z1=40)=>recess(x,y,5.6,5.6,z0,z1);
const pair=[-12,12];

for(const side of [-1,1]){
  const span=side<0?[-37,18]:[-18,37];
  make(side>0?'01_collier_gauche':'02_collier_droit',[
    box(...span,-13,13,0,8.4),
    ...pair.map(x=>clearance(x,0)),
    ...[-7,7].map(y=>clearance(side*28,y)),
  ],true);
}
make('03_chapeau_collier',[
  box(-18,18,-13,13,0,8.4),
  ...pair.flatMap(x=>[clearance(x,0),recess(x,0,8.3,9.6,-1,4.3)]),
],true);

const deck=[
  box(-80,80,-15,15,0,7),
  box(-12,12,-21,61,0,7)
];
for(const x of [-48,48]){
  deck.push(
    box(x-13,x+13,-42,45,0,7),
    box(x-13,x+13,-42,-37.8,7,25.5),
    box(x-13,x+13,-37.8,-34.6,22,25.5),
    box(x-11,x+11,38.1,43,7,19),
  );
}
deck.push(
  box(-80,-76,-11,11,7,18),
  box(76,80,-11,11,7,18),
  box(-10,10,42,61,7,22),
  recess(0,52,12.6,12.6,18.8,24),
  clearance(0,52),
  ...[-54,54].flatMap(x=>[-7,7].flatMap(y=>[
    clearance(x,y),recess(x,y,10.4,10.4,3.7,8)
  ])),
);
make('04_berceau_150x75',deck);
make('05_loquet_quart_de_tour',[
  box(-9,9,-18.5,9,0,5),
  box(-5.95,5.95,-5.95,5.95,5,7.8),
  clearance(0,0),
]);
make('06_gabarit_percage',[
  box(-12.5,12.5,-12,12,0,3),
  ...[-7,7].map(y=>recess(0,y,3,3,-1,4)),
]);


