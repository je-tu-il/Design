const fs=require('fs'),path=require('path');const out=process.argv[2];fs.mkdirSync(out,{recursive:true});
let profile=fs.readFileSync(process.argv[3],'utf8').replace(/^\uFEFF/,'').trim().split(';').map(s=>s.split(',').map(Number));
function make(name,boxes,warp=false){let coords=[0,1,2].map((a)=>[...new Set(boxes.flatMap(b=>[b[1+2*a],b[2+2*a]]).concat(a===0&&warp?profile.map(p=>p[0]):[]))].sort((a,b)=>a-b));
let [X,Y,Z]=coords,V=[],T=[],idx=new Map(),filled=new Set();let key=(i,j,k)=>[i,j,k].join(',');
function vertex(i,j,k){let key0=key(i,j,k);if(idx.has(key0))return idx.get(key0);let x=X[i],z=Z[k];if(warp&&z>0){let p=profile.find(p=>p[0]===x);let h=p?p[1]:8.4;z=h;}let n=V.push([x,Y[j],z])-1;idx.set(key0,n);return n}
for(let i=0;i<X.length-1;i++)for(let j=0;j<Y.length-1;j++)for(let k=0;k<Z.length-1;k++){let x=(X[i]+X[i+1])/2,y=(Y[j]+Y[j+1])/2,z=(Z[k]+Z[k+1])/2;let b=boxes.filter(b=>x>b[1]&&x<b[2]&&y>b[3]&&y<b[4]&&z>b[5]&&z<b[6]).pop();if(b&&b[0])filled.add(key(i,j,k))}
for(let s of filled){let [i,j,k]=s.split(',').map(Number);for(let a=0;a<3;a++)for(let d of [-1,1]){let n=[i,j,k];n[a]+=d;if(filled.has(key(...n)))continue;let q=[[0,0],[1,0],[1,1],[0,1]].map(([u,v])=>{let t=[i,j,k];t[a]+=+(d>0);t[(a+1)%3]+=u;t[(a+2)%3]+=v;return vertex(...t)});if(d<0)q.reverse();T.push([q[0],q[1],q[2]],[q[0],q[2],q[3]])}}
let edges=new Map();for(let t of T)for(let i=0;i<3;i++){let a=t[i],b=t[(i+1)%3],s=[Math.min(a,b),Math.max(a,b)].join();edges.set(s,(edges.get(s)||0)+1)}if([...edges.values()].some(n=>n!==2))throw Error(name);
let buf=Buffer.alloc(84+50*T.length);buf.writeUInt32LE(T.length,80);T.forEach((t,i)=>t.forEach((v,j)=>V[v].forEach((x,k)=>buf.writeFloatLE(x,84+50*i+12+j*12+k*4))));fs.writeFileSync(path.join(out,name+'.stl'),buf)}
const box=(...v)=>[1,...v],hole=(x,y,z0=-1,z1=40,w=4.6)=>[0,x-w/2,x+w/2,y-w/2,y+w/2,z0,z1];
for(let ear of [false,true])make(ear?'02_collier_avec_patte':'01_demi_collier',[box(-15,ear?35:15,-9,9,0,8.4),hole(-10.5,0),hole(10.5,0),...(ear?[hole(27,0)]:[])],true);
make('03_lame_reglable',[box(0,144,-9,9,0,6),...[9,45,60,75,90,105,120,135].map(x=>hole(x,0))]);
make('04_berceau_paysage',[box(-81,86,-43,43,0,5),box(-81,-75.8,-43,43,5,16.5),...[-1,1].flatMap(d=>d<0?[box(-81,75.8,-43,-38.2,5,20),box(-81,75.8,-43,-35.2,16.5,20)]:[box(-81,75.8,38.2,43,5,20),box(-81,75.8,35.2,43,16.5,20)]),...[-54,54].flatMap(x=>[hole(x,0),hole(x,0,2,6,9)]),hole(80.8,-21),hole(80.8,21)]);
make('05_butee_amovible',[box(75.8,86,-29,29,0,13),hole(80.8,-21),hole(80.8,21)]);

