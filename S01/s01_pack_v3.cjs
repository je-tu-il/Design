const fs=require('node:fs');
const path=require('node:path');
const folder=process.argv[2];
const plate=process.argv[4];
const decks={
  coque:[['01_berceau_3_bords',[[108,43]]],['02_traverse_haute',[[108,112]]]],
  essai:[['00_gabarit_coque',[[108,25]]],['08_ecrou_molette_3D',[[48,75]]],['09_vis_3D_31mm',[[79,75]]],['Cale_dos_2mm',[[122,75]]]],
};
const specs=decks[plate]||fs.readdirSync(folder).filter(x=>x.endsWith('.stl')).map(name=>[name.slice(0,-4),[]]);
const objects=[],items=[];
for (const [name, positions] of specs) {
  const data=fs.readFileSync(path.join(folder,name+'.stl'));
  const vertices=new Map();
  const points=[];
  const triangles=[];
  const edges=new Map();
  let volume=0;
  const faces=data.readUInt32LE(80);
  if (data.length!==84+50*faces) throw Error(name+' STL size');
  for(let i=0;i<faces;i++){
    const face=[];
    for(let j=0;j<3;j++){
      const p=[0,1,2].map(k=>+data.readFloatLE(84+50*i+12+j*12+k*4).toFixed(6));
      const key=p.join(',');
      if(!vertices.has(key)){vertices.set(key,points.length);points.push(p);}
      face.push(vertices.get(key));
    }
    if(new Set(face).size!==3) throw Error(name+' degenerate face');
    const [a,b,c]=face.map(v=>points[v]);
    const u=b.map((v,i)=>v-a[i]),v=c.map((v,i)=>v-a[i]);
    if(Math.hypot(...u.map((_,i)=>u[(i+1)%3]*v[(i+2)%3]-u[(i+2)%3]*v[(i+1)%3]))<1e-7) throw Error(name+' zero area');
    volume+=a.reduce((sum,x,i)=>sum+x*(b[(i+1)%3]*c[(i+2)%3]-b[(i+2)%3]*c[(i+1)%3])/6,0);
    triangles.push(face);
    face.forEach((a,i)=>{
      const b=face[(i+1)%3], key=[Math.min(a,b),Math.max(a,b)].join(',');
      const edge=edges.get(key)||[0,0];
      edge[0]++;edge[1]+=Math.sign(b-a);edges.set(key,edge);
    });
  }
  if(volume<=0||[...edges.values()].some(([n,direction])=>n!==2||direction)) throw Error(name+' orientation / manifold');
  const extent=[0,1,2].map(i=>[points.reduce((a,p)=>Math.min(a,p[i]),Infinity),points.reduce((a,p)=>Math.max(a,p[i]),-Infinity)]);
  console.log(name,faces,extent,Math.round(volume)+' mm3');
  if(!positions.length) continue;
  const id=objects.length+1;
  objects.push('<object id="'+id+'" name="'+name+'" type="model"><mesh><vertices>'+points.map(([x,y,z])=>'<vertex x="'+x+'" y="'+y+'" z="'+z+'"/>').join('')+'</vertices><triangles>'+triangles.map(([a,b,c])=>'<triangle v1="'+a+'" v2="'+b+'" v3="'+c+'"/>').join('')+'</triangles></mesh></object>');
  for(const [x,y] of positions){
    items.push({id,x,y,box:[[extent[0][0]+x,extent[0][1]+x],[extent[1][0]+y,extent[1][1]+y]]});
  }
}
for(let i=0;i<items.length;i++){
  const {box}=items[i];
  if(box.some(([min,max])=>min<0||max>256)) throw Error('plate boundary');
  for(const other of items.slice(0,i)){
    if(box.every(([min,max],axis)=>min<other.box[axis][1]+2&&max>other.box[axis][0]-2)) throw Error('plate spacing '+items[i].id+' '+other.id);
  }
}
fs.writeFileSync(process.argv[3],'<model unit="millimeter" xml:lang="fr" xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02"><resources>'+objects.join('')+'</resources><build>'+items.map(({id,x,y})=>'<item objectid="'+id+'" transform="1 0 0 0 1 0 0 0 1 '+x+' '+y+' 0"/>').join('')+'</build></model>');
