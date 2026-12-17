import * as T from 'three';
import {GLTFLoader} from 'three/addons/loaders/GLTFLoader.js';
import {RoomEnvironment} from 'three/addons/environments/RoomEnvironment.js';
import {makeFinger} from './touch.js';

const smooth = (a,b,t)=>T.MathUtils.smoothstep(t,a,b);
const rainGlass = `
uniform float clock;
uniform float morning;
uniform float night;
varying vec2 v;
float hash(vec2 cell){return fract(sin(dot(cell,vec2(47.151,83.72)))*2536.78);}
float drops(vec2 st, float density) {
  vec2 cell=st*vec2(density,density*.26);
  cell.y+=clock*(.33+hash(vec2(floor(cell.x),12.))*.45);
  vec2 ij=floor(cell);
  vec2 r=fract(cell)-vec2(.12+.75*hash(ij),.45);
  r.x+=.02*sin(st.y*33.+clock*2.);
  float body=length(r*vec2(1.,2.6));
  float gleam=smoothstep(.052,.0,length((r+vec2(.023,.014))*vec2(1.,2.8)));
  float trail=max(0.,1.-abs(r.x)*49.)*smoothstep(0.,.08,r.y)*(1.-smoothstep(.14,.50,r.y));
  return (gleam-.33*(1.-smoothstep(.048,.087,body))+.16*trail)*step(.55,hash(ij+22.3));
}
void main(){
  vec2 p=v*vec2(3.4,1.);
  vec3 haze=mix(vec3(.48,.69,.75), vec3(.041,.092,.132), night);
  vec3 sun=mix(vec3(.94,.79,.56),vec3(.72,.83,.85),morning);
  vec3 c=mix(haze,sun,(1.-night)*.61);
  vec2 light=p-vec2(1.51,.48);
  c+=exp(-length(light)*7.)*mix(sun*.89,vec3(.12,.23,.33),night);
  for(int i=0;i<3;i++){
    float j=float(i);
    vec2 block=(p+vec2(j*.24,0.))*vec2(7.-j,2.3);
    float head=.53+.61*hash(vec2(71.,floor(block.x)+j*17.))-.12*j;
    float mask=(1.-smoothstep(head-.026,head+.026,block.y))*
          smoothstep(.0,.055,fract(block.x))*(1.-smoothstep(.902,.98,fract(block.x)));
    vec2 panel=p*vec2(51.-4.*j,31.-j);
    float bokeh=1.-smoothstep(.0,.43,length(fract(panel)-.5));
    vec3 tower=haze*(.67-j*.16)+mix(vec3(1.,.53,.19),vec3(.2,.65,.8),hash(floor(panel)))*
        bokeh*step(.69,hash(floor(panel)+12.))*(.23+.48*night);
    c=mix(c,tower,mask*.83);
  }
  c+=.24*drops(p,35.)+.20*drops(p+22.,70.);
  c+=vec3(.4,.74,.9)*.035*sin(12.*p.x+clock*.34);
  gl_FragColor=vec4(max(vec3(.002),c),1.);
}`;

export async function createRoom(renderer){
  const scene = new T.Scene(), camera = new T.PerspectiveCamera(30,16/9,.02,55);
  const {scene:room} = await new GLTFLoader().loadAsync('/window.glb');
  const env = new RoomEnvironment();
  const generator = new T.PMREMGenerator(renderer);
  scene.environment = generator.fromScene(env,.05).texture;
  env.dispose();generator.dispose();
  scene.add(room);
  const key=room.getObjectByName('SpeakKey');
  const finger=makeFinger();
  const socket=new T.Mesh(new T.CylinderGeometry(.105,.105,.018,48),
    new T.MeshStandardMaterial({color:0x100d0b,roughness:.59}));
  socket.rotation.x=Math.PI/2;
  socket.position.set(-.55,.341,-.751);
  scene.add(finger,socket);
  const rest=key.position.y;
  const cables=room.children.filter(node=>/^(Plug|Lead)/.test(node.name)).map(node=>[node,node.position.clone()]);
  if(cables.length!==5) throw Error('Expected four connector parts and one cable');
  const indicators=new Set();
  room.traverse(o=>{
    if(!o.isMesh)return;
    o.castShadow=o.receiveShadow=true;
    const mats=Array.isArray(o.material)?o.material:[o.material];
    for(const m of mats) if(m.name==='SignalLight') indicators.add(m);
  });
  const backdrop = new T.ShaderMaterial({
    uniforms:{clock:{value:0},morning:{value:0},night:{value:0}},
    vertexShader:'varying vec2 v;void main(){v=uv;gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}',
    fragmentShader:rainGlass
  });
  const glass=new T.Mesh(new T.PlaneGeometry(24,7),backdrop);
  glass.position.set(0,2.36,-3.25);
  scene.add(glass);
  const fill=new T.HemisphereLight(0xb8dcff,0x8d5731,.65);
  const sun=new T.DirectionalLight(0xffdfa6,2.3);
  sun.position.set(-3.4,4,-2.18);
  sun.castShadow=true;
  sun.shadow.mapSize.set(1536,1536);
  Object.assign(sun.shadow.camera,{left:-3.6,right:3.6,top:3.6,bottom:-3.6,near:.1,far:13});
  sun.shadow.normalBias=.006;sun.shadow.bias=-.00015;
  const rim=new T.PointLight(0xd1edff,3.4,8);
  rim.position.set(1.7,1.45,-1.9);
  const diode=new T.PointLight(0xff500c,.12,1.7);
  diode.position.set(-.60,.42,.815);
  const desk=new T.PointLight(0xff9955,1.,6);
  desk.position.set(-2.,1.7,1.3);
  scene.add(fill,sun,rim,diode,desk);
  const pts=new Float32Array(1600*3);
  for(let i=0;i<pts.length;i++)pts[i]=Math.sin(i*963.346)*Math.cos(i*156.3)*4;
  const fuzz=new T.BufferGeometry();
  fuzz.setAttribute('position',new T.BufferAttribute(pts,3));
  const dust=new T.Points(fuzz,new T.PointsMaterial({size:.006,transparent:true,opacity:.33,color:0xffdfb9,depthWrite:false}));
  scene.add(dust);
  const pos=new T.Vector3();
  function shot(t, start,end, a,b, target, fov){
    const u=(t-start)/(end-start);
    camera.position.fromArray(a).lerp(pos.fromArray(b),u);
    camera.lookAt(...target);
    camera.fov=fov;camera.updateProjectionMatrix();
  }
  function update(t){
    const dark=t<4 || t>=34&&t<64;
    const warm=t>=69;
    const black=t>=42.82&&t<61.5;
    const night=dark?1:0;
    const power=(t<4 || t>=34&&t<43) ? Math.max(0,Math.min(1,(t<4?t-1.:t-39.55)*12)) : 0;
    const active=power || (t>11.38&&t<12.98) || (t>74.23&&t<78.45);
    backdrop.uniforms.clock.value=t;
    backdrop.uniforms.night.value=night;
    backdrop.uniforms.morning.value=warm?1:0;
    scene.environmentIntensity=dark?.059:.216;
    fill.intensity=dark?.16:.64;
    sun.color.set(dark?0x71c6e8:warm?0xffdb9a:0xffedc9);
    sun.intensity=dark?.65:warm?3.8:2.7;
    rim.intensity=dark?1.65:2.35;
    desk.intensity=black?.17:dark?.64:1.7;
    dust.rotation.y=t*.037;
    dust.position.y=.42+.1*Math.sin(t);
    const brightness=black?0:active?2.4+.95*Math.sin(23.*t)+.75*Math.sin(44.*t):.04;
    for(const mat of indicators){
      mat.emissive.set(dark?0xff1708:0xffab32);
      mat.emissiveIntensity=brightness;
      mat.color.set(active?0xdf5b26:0x31241b);
    }
    diode.color.set(dark?0xff1803:0xff8b22);
    diode.intensity=brightness*.085;
    const depth=.068*(smooth(74.06,74.20,t)-smooth(74.62,74.89,t));
    key.position.y=rest-depth;
    finger.visible=t>=73.49&&t<75.65;
    const distance=1-smooth(73.40,74.06,t)+smooth(74.89,75.61,t);
    finger.position.set(.302+.36*distance,.699-depth+.376*distance,.031);
    finger.rotation.set(.1,-.039,.11+distance*.285);
    const out=smooth(42.39,42.80,t)-smooth(60.9,61.5,t);
    for(const [n,origin] of cables){
      n.position.copy(origin);
      n.position.z-=.42*out;n.position.x-=.175*out;
    }
    if(t<4) shot(t,0,4,[.94,1.27,1.61],[.7,1.04,1.17],[.37,.631,.06],27);
    else if(t<9.5) shot(t,4,9.5,[-2.45,1.74,4.17],[-1.67,1.48,3.93],[-.48,.66,-.27],31);
    else if(t<14) shot(t,9.5,14,[-1.6,1.35,2.22],[-1.08,1.04,2.07],[-.39,.47,.21],24);
    else if(t<39.34) shot(t,34,39.34,[1.38,2.2,3.27],[.5,2.55,2.14],[0,.42,0],32);
    else if(t<41.32) shot(t,39.34,41.32,[.94,1.27,1.61],[.8,1.16,1.34],[.37,.631,.06],27);
    else if(t<43) shot(t,41.32,43,[-1.62,1.9,-1.85],[-1.32,1.65,-1.77],[-.54,.35,-.84],26);
    else if(t<61.68) shot(t,57,61.68,[-1.9,1.6,-1.94],[-1.37,1.46,-1.88],[-.61,.31,-.96],29);
    else if(t<64) shot(t,61.68,64,[.04,3.95,.31],[.05,3.4,.35],[0,.36,0],34);
    else if(t<73.49) shot(t,69,73.49,[-1.5,1.4,4.1],[-.65,1.13,3.37],[-.59,.78,-.12],31);
    else if(t<75.65) shot(t,73.49,75.65,[.9,1.27,1.56],[.78,1.14,1.34],[.37,.631,.06],27);
    else shot(t,75.65,80,[1.87,1.48,3.85],[2.48,1.6,4.96],[-.55,.72,-.21],29);
  }
  return {scene,camera,update};
}
