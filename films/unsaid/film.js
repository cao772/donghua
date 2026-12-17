import * as T from 'three';
import {createRoom} from './room.js';
import {createCity} from './city.js';
import {createCore, createScan} from './mind.js';
import lines from './lines.json';

const W=1440, H=810;
const renderer=new T.WebGLRenderer({antialias:false,preserveDrawingBuffer:true,powerPreference:'high-performance'});
renderer.setSize(W,H,false);
renderer.shadowMap.enabled=true;
renderer.shadowMap.type=T.PCFShadowMap;
renderer.debug.onShaderError=(gl,p,vs,fs)=>{
  throw Error([gl.getProgramInfoLog(p),gl.getShaderInfoLog(vs),gl.getShaderInfoLog(fs)].join(' '));
};
const context=renderer.getContext();
const details=context.getExtension('WEBGL_debug_renderer_info');
if(details) fetch('/log',{method:'POST',body:context.getParameter(details.UNMASKED_RENDERER_WEBGL)});
const plate=new T.WebGLRenderTarget(W,H,{type:T.HalfFloatType, minFilter:T.LinearMipmapLinearFilter, generateMipmaps:true});
const gradeScene=new T.Scene(),flat=new T.OrthographicCamera(-1,1,1,-1,0,1);
const grade=new T.ShaderMaterial({
  uniforms:{src:{value:plate.texture},clock:{value:0},exposure:{value:1}},
  vertexShader:'varying vec2 v;void main(){v=uv;gl_Position=vec4(position.xy,0.,1.);}',
  fragmentShader:`
    varying vec2 v;uniform sampler2D src; uniform float clock,exposure;
    vec3 blur(float level){
      vec2 k=.58*exp2(level)/vec2(1440.,810.);
      vec3 hot=textureLod(src,v+k,level).rgb+textureLod(src,v-k,level).rgb;
      k.y*=-1.;
      return (hot+textureLod(src,v+k,level).rgb+textureLod(src,v-k,level).rgb)*.25;
    }
    void main(){
      vec3 base=texture2D(src,v).rgb;
      vec3 c=max(vec3(0.),base*exposure);
      c+=max(vec3(0.),blur(3.4)-.118)*.135+max(vec3(0.),blur(5.4)-.082)*.115;
      c=c*(1.76*c+.22)/(c*(1.67*c+.55)+.103);
      c*=1.0-.66*dot(v-.5,v-.5);
      c+=.0015;
      gl_FragColor=vec4(c,1.);
      #include <colorspace_fragment>
      float d=fract(sin(dot(floor(v*vec2(1440.,810.)),vec2(12.9898,78.233))+mod(floor(clock*24.),41.))*43758.54);
      gl_FragColor.rgb+=(d-.5)*.014;
    }`
});
gradeScene.add(new T.Mesh(new T.PlaneGeometry(2,2),grade));
const output = document.createElement('canvas');
output.width=W;output.height=H;
const ctx=output.getContext('2d',{alpha:false});
const smooth=(a,b,t)=>T.MathUtils.smoothstep(t,a,b);
const visible=(a,b,t,r=.35)=>smooth(a,a+r,t)*(1-smooth(b-r,b,t));
const typeCN='"PingFang SC","Hiragino Sans GB",sans-serif';
const serif='"Songti SC","STSong",serif';
const mono='"Menlo",monospace';
const dates=[
  [4,9.28, '2032','南湾康复医院','辅助发声'],
  [14,17.98,'2039','感知实验室','视觉重建'],
  [22,27.34,'2047','南湾市','全城接入'],
  [34,38.96,'2054','病房  307','记忆托管'],
  [64,68.96,'2055','南湾市','拆网后的第一个清晨']
];
function type(str,x,y,font,color,align='left',tracking=0){
  ctx.font=font;ctx.fillStyle=color;ctx.textAlign=align;
  ctx.letterSpacing=tracking+'px';
  ctx.fillText(str,x,y);
}
function information(t){
  ctx.save();
  const h=ctx.createLinearGradient(0,H-195,0,H);
  h.addColorStop(0,'rgba(1,5,10,0)');h.addColorStop(1,'rgba(1,5,10,.72)');
  ctx.fillStyle=h;ctx.fillRect(0,H-195,W,195);
  const date=dates.find(d=>t>=d[0]&&t<d[1]);
  if(date){
    const [a,b,year,location,change]=date;
    ctx.globalAlpha=visible(a,b,t);
    const bg=ctx.createRadialGradient(118,85,0,118,85,406);
    bg.addColorStop(0,'rgba(3,9,16,.65)');bg.addColorStop(1,'rgba(3,9,16,0)');
    ctx.fillStyle=bg;ctx.fillRect(0,0,540,500);
    const x=66-10*(1-smooth(a,a+.87,t));
    type(year,x,98,'500 49px '+mono,'#f5f2e8','left',1.5);
    ctx.fillStyle='#e78d60';ctx.fillRect(x,118,29,3);
    type(location+'   /   '+change,x,154,'500 21px '+typeCN,'#f3eee3','left',1);
    ctx.globalAlpha=1;
  }
  if(t<4){
    const shade=ctx.createLinearGradient(0,0,W*.58,0);
    shade.addColorStop(0,'rgba(8,6,6,.68)');shade.addColorStop(1,'rgba(8,6,6,0)');
    ctx.fillStyle=shade;ctx.fillRect(0,0,W,H);
    ctx.globalAlpha=visible(.15,3.95,t,.27);
    type('未说出口',81,494,'600 83px '+serif,'#fff4dd','left',12);
    type('科幻短片     /     2032 — 2055',87,551,'500 20px '+typeCN,'#e4d5bf','left',3);
    ctx.globalAlpha=1;
  }
  if(t>=28&&t<34){
    const show=visible(28,34,t,.36);
    const shade=ctx.createLinearGradient(0,0,688,0);
    shade.addColorStop(0,'rgba(1,7,13,.91)');shade.addColorStop(1,'rgba(1,7,13,0)');
    ctx.globalAlpha=show;ctx.fillStyle=shade;ctx.fillRect(0,0,700,H);
    type('病房 307    /    感知回放',68,240,'500 23px '+typeCN,'#d1dde0','left',2);
    const log=[['视觉','窗边的白色雏菊'],['语音','“ 妈，没事的。”'],['心声','“ 我怕她忘了我。”']];
    log.forEach(([channel,content],i)=>{
      const reveal=smooth(28.24+i*.85,28.53+i*.85,t);
      ctx.globalAlpha=show*reveal;
      const y=317+i*74+(1-reveal)*10;
      type(channel,68,y,'500 22px '+typeCN,i===2?'#ff976d':'#90bbc7','left',4);
      type(content,157,y,'500 34px '+serif,'#fff9f1');
    });
    ctx.globalAlpha=1;
  }
  if(t>34&&t<39.42){
    const a=visible(34,39.42,t);
    ctx.globalAlpha=a;
    const fade=ctx.createRadialGradient(122,357,40,122,357,870);
    fade.addColorStop(0,'rgba(0,8,13,.83)');fade.addColorStop(.71,'rgba(0,9,14,0)');
    ctx.fillStyle=fade;ctx.fillRect(0,0,W,H);
    type('授权申请',69,294,'500 23px '+typeCN,'#f4946f','left',4);
    type('永久保存母亲的记忆？',66,374,'500 50px '+serif,'#fff9ef','left',2);
    type('等待本人答复',69,441,'400 24px '+typeCN,'#e9ebed','left',3);
    ctx.globalAlpha=a*(.45+.55*Math.sin(t*6.)**2);
    ctx.fillStyle='#ff8c69';ctx.beginPath();ctx.arc(251,433,5,0,Math.PI*2);ctx.fill();
    ctx.globalAlpha=1;
  }
  if(t>=39.74&&t<41.32){
    ctx.globalAlpha=visible(39.74,41.32,t,.12);
    type('已同意',69,134,'600 38px '+typeCN,'#ffeee3','left',4);
    type('按键次数   0',71,180,'500 22px '+typeCN,'#ffb491','left',1.3);
    ctx.globalAlpha=1;
  }
  const line=lines.find(([a,b])=>a<=t && t<b+.06);
  if(line){
    const [a,b,role,str]=line;
    ctx.globalAlpha=visible(a-.06,b+.06,t,.10);
    ctx.shadowColor='#000';ctx.shadowBlur=10;ctx.shadowOffsetY=2;
    type(str,W/2,H-61,'500 37px '+typeCN,role==='它'?'#ffd1ae':'#fffdf7','center',1.6);
  }
  ctx.restore();
}
async function render(){
  const room=await createRoom(renderer), scan=createScan(), city=createCity(), core=createCore();
  const times=window.times.length?window.times:Array.from({length:80*window.fps},(_,i)=>i/window.fps);
  for(const [index,t] of times.entries()){
    const sequence=t>=14&&t<22?scan:t>=48&&t<57?core:
       (t>=22&&t<34 || t>=43&&t<48 || t>=64&&t<69)?city:room;
    sequence.update(t);
    renderer.setRenderTarget(plate);
    renderer.render(sequence.scene,sequence.camera);
    grade.uniforms.clock.value=t;
    grade.uniforms.exposure.value=sequence===city?.88:sequence===room?.68:.92;
    renderer.setRenderTarget(null);renderer.render(gradeScene,flat);
    ctx.drawImage(renderer.domElement,0,0);
    information(t);
    const dim=1-visible(-.02,80.,t,.38)*(1-visible(3.45,4.45,t,.42))*(1-visible(42.79,43.32,t,.17));
    if(dim>0){ctx.fillStyle='rgba(0,0,0,'+dim+')';ctx.fillRect(0,0,W,H)}
    const blob=await new Promise(ok=>output.toBlob(ok,'image/jpeg',.95));
    const reply=await fetch('/frame/'+index,{method:'POST',body:blob});
    if(!reply.ok) throw Error('Render stopped at '+index);
  }
}
render();
