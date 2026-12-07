const fs=require('node:fs'),vm=require('node:vm');
let s=fs.readFileSync('s01_v3.cjs','utf8');
s=s.replace('function make(name,boxes,warp=false){','function unused(name,boxes,warp=false){');
s=s.replace('const box=(...dims)', 'const make=()=>{};\nconst box=(...dims)');
s=s.slice(0,s.indexOf('// This 18 mm slice'));
s+=`
const assemblyCap=cap.map(([op,x0,x1,y0,y1,z0,z1])=>[op,x0,x1,y0,y1,z0+6,z1+6]);
const mobile=[box(-75,75,0.3,80.3,6+0.2,23.2)];
const shaft=[box(-5.05,5.05,capY-5.05,capY+5.05,-11.2,top+0.8)];
function overlaps(a,b){
 const axes=[1,3,5].map(d=>[...new Set([...a,...b].flatMap(part=>[part[d],part[d+1]]))].sort((p,q)=>p-q));
 const mids=axes.map(axis=>axis.slice(1).map((p,i)=>(p+axis[i])/2));
 const solid=(list,x,y,z)=>list.findLast(([_,x0,x1,y0,y1,z0,z1])=>x>x0&&x<x1&&y>y0&&y<y1&&z>z0&&z<z1)?.[0];
 return mids[0].some(x=>mids[1].some(y=>mids[2].some(z=>solid(a,x,y,z)&&solid(b,x,y,z))));
}
for(const [name,a,b] of [['body/cap',body,assemblyCap],['phone/body',mobile,body],['phone/cap',mobile,assemblyCap],['shaft/body',shaft,body],['shaft/cap',shaft,assemblyCap]]){
 if(overlaps(a,b))throw Error(name);
 console.log(name,'clear');
}`;
vm.runInNewContext(s,{require,process,console});

