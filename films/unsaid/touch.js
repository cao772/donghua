import * as T from 'three';

// Only the distal end of the index finger crosses the macro lens.
// Each station describes longitudinal position, centre height, pad and side radii.
export function makeFinger() {
  const finger=new T.Group();
  const shape=new T.CatmullRomCurve3([
    [0,.091,.002],[.012,.089,.043],[.039,.09,.072],[.092,.096,.094],
    [.17,.103,.10],[.252,.113,.099],[.295,.123,.096],[.338,.13,.103],
    [.391,.145,.104],[.535,.164,.101],[.67,.169,.116],[.825,.154,.11],[1.23,.12,.12]
  ].map(([x,y,r])=>new T.Vector3(x,y,r)),false,'catmullrom',.36);
  function surface(segments,around,point,material){
    const data=[],indices=[];
    for(let i=0;i<=segments;i++){
      for(let j=0;j<=around;j++){
        data.push(...point(i/segments,j/around));
        const k=i*(around+1)+j;
        if(i<segments&&j<around)indices.push(k,k+1,k+around+1,k+1,k+around+2,k+around+1);
      }
    }
    const geometry=new T.BufferGeometry();
    geometry.setAttribute('position',new T.Float32BufferAttribute(data,3));
    geometry.setIndex(indices);
    geometry.computeVertexNormals();
    material.side=T.DoubleSide;
    const mesh=new T.Mesh(geometry,material);
    mesh.castShadow=true;mesh.receiveShadow=true;
    finger.add(mesh);
  }
  const skin=new T.MeshStandardMaterial({color:0xc07f5d,roughness:.73});
  surface(155,48,(u,v)=>{
    const {x,y,z}=shape.getPoint(u);
    const a=Math.PI*2*v;
    const lines=[.283,.304,.318,.63,.648,.667].reduce((s,k)=>
      s+.0028*Math.exp(-(((x-k+.009*Math.sin(a*3.))/.004)**2)),0);
    const radius=z-lines;
    return [x,y+radius*Math.cos(a),1.16*radius*Math.sin(a)];
  },skin);
  const nail=new T.MeshStandardMaterial({color:0xe7b79e,roughness:.34});
  surface(48,24,(u,v)=>{
    const a=(v-.5)*1.77+.24;
    const tu=.109+.097*u + (1.-2.*u)*.021*(v-.5)**2*4;
    const {x,y,z}=shape.getPoint(tu);
    const r=z+.001+.0035*Math.sin(u*Math.PI)*Math.sin(v*Math.PI);
    return [x,y+r*Math.cos(a),1.16*r*Math.sin(a)];
  },nail);
  return finger;
}
