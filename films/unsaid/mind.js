import * as T from 'three';
import {OBJLoader} from 'three/addons/loaders/OBJLoader.js';
import {MeshSurfaceSampler} from 'three/addons/math/MeshSurfaceSampler.js';
import faceData from './face.obj';

const TAU=Math.PI*2;
function randomSource(seed){
  return ()=>((seed=Math.imul(1664525,seed)+1013904223>>>0)/4294967296);
}
function field(points,color,opacity=1){
  const geom=new T.BufferGeometry().setFromPoints(points);
  const mat=new T.LineBasicMaterial({color,transparent:true,opacity,blending:T.AdditiveBlending,depthWrite:false});
  return new T.Line(geom,mat);
}
function dotCloud(geometry, vertexShader, clock) {
  const mat = new T.ShaderMaterial({
    uniforms:{clock},transparent:true,depthWrite:false,blending:T.AdditiveBlending,
    vertexShader:`uniform float clock;attribute vec3 seed; varying vec3 light; `+vertexShader,
    fragmentShader:`varying vec3 light;
    void main(){vec2 d=gl_PointCoord-0.5; float a=max(0.,1.-4.*dot(d,d)); gl_FragColor=vec4(light,a*a);}`
  });
  return new T.Points(geometry,mat);
}

export function createScan(){
  const scene=new T.Scene(), camera=new T.PerspectiveCamera(36,16/9,.1,300);
  scene.background = new T.Color(0x04101c);
  const head=new T.Group();
  scene.add(head);
  const mesh=new OBJLoader().parse(faceData).children[0];
  const rand=randomSource(7204);
  mesh.geometry.computeVertexNormals();
  const sampler=new MeshSurfaceSampler(mesh).setRandomGenerator(rand).build();
  const p=new T.Vector3(), n=new T.Vector3();
  const coords=[], seeds=[], normals=[];
  for(let i=0;i<95000;i++){
    sampler.sample(p,n);
    coords.push(...p);normals.push(...n);
    seeds.push(rand(),rand(),rand());
  }
  const geom=new T.BufferGeometry();
  geom.setAttribute('position',new T.Float32BufferAttribute(coords,3));
  geom.setAttribute('normal',new T.Float32BufferAttribute(normals,3));
  geom.setAttribute('seed',new T.Float32BufferAttribute(seeds,3));
  const clock={value:0};
  const face=dotCloud(geom,`
  void main(){
    vec3 pos=position;
    float phase=clock-14.;
    float cut=-9.8+min(1.,phase*.37)*20.;
    float scatter=smoothstep(0.,5.,pos.y-cut)*.97+smoothstep(20.1,22.,clock)*seed.z;
    pos+=scatter*(seed-.5)*vec3(38.,9.,14.);
    pos.y-=pow(scatter,2.)*pow(max(0.,clock-20.),2.)*7.;
    vec4 mv=modelViewMatrix*vec4(pos,1.);
    vec3 nn=normalize(normalMatrix*normal);
    float relief=pow(1.-abs(nn.z),1.8);
    float scan=exp(-abs(pos.y-cut)*3.);
    float eye=exp(-length((position.xy-vec2(3.14,2.65))*vec2(.65,1.6)));
    float ink=.13+.33*max(dot(nn,normalize(vec3(.3,.8,.6))),0.)+.9*relief;
    light=mix(vec3(.15,.6,.88),vec3(1.,.7,.31),eye*1.4+scan)*ink*(.46+.83*seed.x);
    light*=1.-.82*scatter;
    light+=scan*vec3(.55,.65,.74);
    gl_Position=projectionMatrix*mv;
    gl_PointSize=clamp((1.3+2.*seed.z)*30./-mv.z,1.,5.8);
  }`,clock);
  head.add(face);
  for(let k=0;k<25;k++){
    const pts=[];
    for(let j=0;j<=180;j++){
      const a=j/180*TAU;
      const wave=.05+.65*Math.pow(Math.abs(Math.sin(a*3.)),12);
      const r=12.9+wave*Math.sin(a*31.+k*.23)+.05*k;
      pts.push(new T.Vector3(Math.sin(a)*r,Math.cos(a)*r*.77, .24*k-3.));
    }
    const ring=field(pts,k%7===0?0xffb667:0x398fae,k%7===0?.25:.084);
    ring.rotation.y=-.54+.05*k;
    ring.rotation.x=.074*k;
    scene.add(ring);
  }
  const rainPositions=Array.from({length:6500},()=>new T.Vector3(rand()*68-34,rand()*35-17,rand()*30-15));
  const rain = new T.BufferGeometry().setFromPoints(rainPositions);
  rain.setAttribute('seed',new T.Float32BufferAttribute(rainPositions.flatMap(()=>[rand(),rand(),rand()]),3));
  scene.add(dotCloud(rain,`
    void main(){
      vec3 p=position;
      float age=max(clock-17.4,0.);
      p.y=mod(p.y-age*(4.+12.*seed.x)+20.,40.)-20.;
      p.x+=age*.6;
      light=vec3(.21,.63,.92)*(.15+.72*smoothstep(18.,21.,clock))*seed.z;
      gl_Position=projectionMatrix*modelViewMatrix*vec4(p,1.);
      gl_PointSize=1.+seed.y*2.7;
    }`,clock));
  function update(t){
    clock.value=t;
    const f=(t-14)/8;
    head.rotation.y=-.18-.75*f;
    head.rotation.z=.08;
    scene.rotation.y=.28*Math.sin(f*3.6);
    if(t<18.2){
      camera.position.set(-5+f*8,1.4,39-f*15);
      camera.lookAt(-4.4,0.,0);
    }else{
      camera.position.set(-7.+3.*f,3.,16.+5.*f);
      camera.lookAt(0.,2.,4.);
    }
  }
  return {scene,camera,update};
}

export function createCore(){
  const scene=new T.Scene(), camera=new T.PerspectiveCamera(46,16/9,.1,240);
  scene.background=new T.Color(0x06080b);
  scene.fog=new T.FogExp2(0x0a090c,.026);
  const rand=randomSource(513);
  const iris=new T.Group();
  scene.add(iris);
  const clock={value:0};
  const graphite=new T.MeshStandardMaterial({color:0x253240,metalness:.6,roughness:.4});
  const crimson=new T.MeshBasicMaterial({color:0xfe3715});
  const copper=new T.MeshStandardMaterial({color:0x88523f,metalness:.6,roughness:.36});
  const orb=new T.Mesh(new T.SphereGeometry(3.03,96,64),new T.ShaderMaterial({
    uniforms:{clock},
    vertexShader:`varying vec3 m;void main(){m=position;gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}`,
    fragmentShader:`varying vec3 m;uniform float clock;
    void main(){
      float a=atan(m.y,m.x);
      float t=clock-48.;
      float dilation=smoothstep(3.53,3.98,t)-.26*smoothstep(4.56,5.86,t);
      float r=length(m.xy)/3.03;
      float hole=.16+.19*dilation+.018*sin(7.*t);
      float fibre=.4+.19*sin(127.*a+7.*r)+.16*sin(a*293.-14.*r)+.17*sin(41.*a+r*8.-t*2.);
      float pulse=exp(-abs(1.4*fract(t*.72)-r)*10.);
      vec3 c=mix(vec3(.004,.006,.009),vec3(.75,.048,.009),smoothstep(hole,.48+hole,r));
      c+=vec3(1.,.26,.036)*(.38+.65*dilation)*fibre*(1.22-r)*smoothstep(hole,hole+.03,r);
      c+=vec3(1.,.35,.09)*exp(-abs(r-hole)*92.);
      c+=vec3(.56,.10,.04)*pulse*smoothstep(hole,.05+hole,r);
      c*=1.-.97*smoothstep(.75,1.04,r);
      c+=vec3(.056,.072,.078)*pow(max(0.,dot(normalize(m),vec3(-.47,.65,.57))),19.);
      gl_FragColor=vec4(c,1.);
    }`
  }));
  iris.add(orb);
  const rotors=[];
  const part=new T.BoxGeometry(1,1,1);
  const dummy=new T.Object3D();
  for(let j=0;j<8;j++){
    const group=new T.Group();
    const radius=3.13+.44*j;
    const count=64+j*12;
    const ring=new T.Mesh(new T.TorusGeometry(radius,.058,8,144),j%3===0?copper:graphite);
    const tabs=new T.InstancedMesh(part,graphite,count);
    const sparks=new T.InstancedMesh(part,crimson,count);
    for(let i=0;i<count;i++){
      const angle=i*TAU/count;
      const offset=(i%11===0?.29:.16)*rand();
      dummy.position.set(Math.cos(angle)*radius,Math.sin(angle)*radius,offset);
      dummy.rotation.set(0,0,angle);
      dummy.scale.set(.36,TAU*radius/count*.87,.21+offset*2);
      dummy.updateMatrix();tabs.setMatrixAt(i,dummy.matrix);
      dummy.position.z+=offset+.112;
      dummy.scale.set(.24,.026,(i+j)%7?.001:.034);
      if((i+j)%7) dummy.scale.x=.03;
      dummy.updateMatrix();sparks.setMatrixAt(i,dummy.matrix);
    }
    group.add(ring,tabs,sparks);iris.add(group);
    rotors.push(group);
  }
  const filaments=[];
  for(let i=0;i<490;i++){
    const a=rand()*TAU, d=rand(), length=10+rand()*22;
    const pts=[];
    for(let j=0;j<=60;j++){
      const u=j/60, r=4.1+u*length;
      const angle=a+.54*Math.sin(u*3.2+d*9.)*u+.24*u;
      pts.push(new T.Vector3(r*Math.cos(angle),r*Math.sin(angle),-1.3-12*u*d+Math.sin(a*19.+u*7.)*u*5.));
    }
    const line=field(pts,i%6?0xff572d:0xbacddd,i%6?.093:.05);
    filaments.push(line);
    scene.add(line);
  }
  const fins=new T.InstancedMesh(part,graphite,280);
  for(let i=0;i<280;i++){
    const a=TAU*i/280,r=11+rand()*.55;
    dummy.position.set(r*Math.cos(a),r*Math.sin(a),-8+rand()*2.);
    dummy.scale.set(1.22,.211,12.+rand()*16.);
    dummy.rotation.set(0,0,a);dummy.updateMatrix();fins.setMatrixAt(i,dummy.matrix);
  }
  scene.add(fins);
  const light=new T.PointLight(0xff2208,86,19);
  light.position.set(1.,.3,4.);
  const key=new T.DirectionalLight(0x9ac5e4,2.9);
  key.position.set(-5,8,5);
  scene.add(key,light,new T.HemisphereLight(0xbaa79d,0xe4562d,.52));
  function update(t){
    const age=t-48;
    clock.value=t;
    const snap=T.MathUtils.smoothstep(age,3.45,3.88);
    for(let j=0;j<rotors.length;j++){
      const r=rotors[j];
      r.rotation.z=(j%2?-1:1)*(age*.17+.85*snap)*(1.+.046*j);
      r.rotation.x=.16*Math.sin(age*.7+j*.32)+.13;
      r.rotation.y=.10*Math.cos(age*.54+j*.47);
    }
    filaments.forEach((f,i)=>{
      f.material.opacity=.025+.18*Math.pow(Math.max(0,Math.sin(age*2.4-i*.61)),5);
      f.rotation.z=.078*Math.sin(age*.45+i);
    });
    iris.rotation.y=.085*Math.sin(age*1.5);
    light.intensity=75+145*Math.exp(-Math.abs(age-3.68)*4)+42*snap;
    if(t<51.54){
      camera.position.set(5.9-age*1.61,-2.3+age*.56,19-age*1.75);
    }else{
      const w=(t-51.54)/5.46;
      camera.position.set(-.4-.8*w,.15+1.1*w,6.7+12*w);
    }
    camera.lookAt(0,0,.3);camera.rotateZ(-.08+age*.018);
  }
  return {scene,camera,update};
}
