import * as THREE from 'three';

// World axes: Y up. The river and the two monorails travel along Z.
const tau = Math.PI * 2;
const railX = z => 13 * Math.sin((z + 65) * .021);
const railYaw = z => Math.atan(.273 * Math.cos((z + 65) * .021));
const axis = new THREE.Vector3(0, 1, 0);

const common = /* glsl */`
uniform float clock, morning, gridPower, takeover;
float hash(vec2 p) {
  vec3 q = fract(vec3(p.xyx) * vec3(.1031, .103, .0973));
  q += dot(q, q.yzx + 33.33);
  return fract((q.x + q.y) * q.z);
}
float noise(vec2 p) {
  vec2 i = floor(p), a = fract(p);
  a = a*a*(3.-2.*a);
  return mix(mix(hash(i), hash(i+vec2(1,0)), a.x),
             mix(hash(i+vec2(0,1)), hash(i+vec2(1,1)), a.x), a.y);
}
vec3 haze(vec3 ray) {
  float east = max(0., dot(normalize(ray),normalize(vec3(.15,.13,-1.))));
  return mix(vec3(.112,.265,.345) + vec3(.076,.113,.125)*pow(east,8.),
             vec3(.67,.775,.795) + vec3(.42,.163,.03)*pow(east,24.), morning);
}
vec3 mist(vec3 c, vec3 p) {
  vec3 ray = p-cameraPosition;
  float d = max(0., length(ray) - 9.);
  float opacity = 1.-exp(-d * mix(.0048,.007,morning) * (.66+.98*exp(-max(p.y,0.)*.033)));
  return mix(c, haze(ray)*(.69+.31*gridPower), opacity);
}
`;

const output = /* glsl */`
  gl_FragColor = vec4(pow(max(rgb, vec3(0.)), vec3(2.2)), 1.);
  #include <colorspace_fragment>
`;

const buildingVertex = /* glsl */`
attribute vec3 data;
varying vec3 world, local, sides, norm, info;
void main() {
  mat4 m = modelMatrix * instanceMatrix;
  world = (m*vec4(position,1.)).xyz;
  sides = vec3(length(m[0].xyz),length(m[1].xyz),length(m[2].xyz));
  local = (position + .5)*sides;
  norm = normalize(mat3(m)*normal);
  info = data;
  gl_Position = projectionMatrix * viewMatrix * vec4(world,1.);
}`;

const buildingFragment = /* glsl */`
varying vec3 world, local, sides, norm, info;
` + common + `
void main(){
  float kind = info.x;
  float id = info.y;
  float sun = max(0., dot(norm, normalize(vec3(-.74,.51,-.37))));
  float ndv = abs(dot(norm, normalize(cameraPosition-world)));
  float height = smoothstep(-8.,100.,world.y);
  vec3 ambient = mix(vec3(.020,.048,.085),vec3(.22,.32,.37),morning);
  vec3 sky = mix(vec3(.085,.18,.24), vec3(.85,.82,.71),morning);
  vec3 rgb = ambient*(.58+id*.54) + sky*(.05+.17*height+.23*sun+.1*(1.-ndv));
  float facing = step(.5,abs(norm.x));
  float span = mix(sides.x, sides.z, facing);
  float x = mix(local.x,local.z,facing);
  float edge = min(x,span-x);
  float y = local.y;
  float red = takeover * smoothstep(0.,.3,clock-43.94-length(world.xz-vec2(0.,-148.))*.011);
  vec3 fire = vec3(1.48,.182,.083);
  if(kind<.5 && abs(norm.y)<.5) {
    // Alternate curtain wall, deep-set residential balconies and service shafts.
    float mode = floor(id*3.);
    float floors = floor(sides.y/(1.03+id*.34));
    float bays = floor(span/(.65+fract(id*81.)*.70));
    vec2 grid = vec2(x / span, y / sides.y)*vec2(bays,floors);
    vec2 cell = floor(grid);
    vec2 st = fract(grid);
    float rnd = hash(cell+id*185.);
    float row = hash(vec2(id,cell.y));
    float col = hash(vec2(cell.x,id));
    float band = mod(cell.y+3.,floor(7.+id*11.));
    float rim = min(st.x, 1.-st.x);
    vec2 aa = min(fwidth(grid)*.45, vec2(.42));
    float sill = (mode==1. ? .27 : .15) + .045*row;
    float window = smoothstep(sill-aa.y,sill+aa.y,st.y)*(1.-smoothstep(.9-aa.y,.9+aa.y,st.y));
    window *= smoothstep(.066-aa.x,.066+aa.x,rim)*step(.33,edge)*step(.95,band);
    float shaft = step(.91,col) + step(.935,fract(x/span*3.));
    float reflectance = smoothstep(.15,.9,height+col*.16);
    rgb *= .71 + .20*step(.08,st.y) + .12*col;
    rgb += window*sky*(.048+.21*reflectance+.05*col)*(.5+sun);
    rgb *= 1.-.21*shaft;
    if(mode==1.) rgb += sky*(1.-smoothstep(.0,.06,st.y))*.21;
    float on = step(.66+.12*id, rnd*.74+row*.26+.04*col);
    vec3 lamp = mix(vec3(.39,.83,.99),vec3(1.,.69,.33),step(.58,fract(id*13.+.13*row+.22*rnd)));
    float lit = gridPower*on*(.22+.77*rnd)*(1.-.8*morning);
    float wake = red * step(.57, rnd+.26*row) * (.5+min(.48,st.y*.87));
    float shade = 1.-.53*smoothstep(.76,1.,st.y);
    rgb += window*shade*(lamp*lit+fire*wake);
    float ribs = step(.98,fract(grid.x*.25)) * step(.5,mode);
    rgb += ribs*sky*.28;
    if(edge<.14 || sides.y-y<.13) rgb += sky*.19;
    if(mode==2. && band<.8 && st.y<.20 && col<.88)
      rgb += (.45*lamp*gridPower+.7*fire*red)*(1.-morning);
    if(shaft>.5 && mode<.5) rgb *= .62;
  } else if(kind<1.5) {
    rgb *= .52+.71*step(.45,norm.y)+.38*sun;
  } else if(kind<2.5) {
    rgb = vec3(.32,.86,1.12)*(.25+.75*gridPower) + fire*red;
  } else if(kind<3.5) {
    rgb = .038 + fire*(1.-morning)*max(red,gridPower*(.68+.22*sin(clock*3.+id*16.)));
  } else if(kind<4.5) {
    rgb = vec3(1.,.55,.20)*(.19+.74*gridPower)+fire*red;
  } else if(kind<5.5) {
    rgb += sky*(.22+.65*sun);
  } else {
    rgb = mix(vec3(.33,.5,.58),vec3(.9,.83,.7),morning)*(.62+.23*norm.y+.13*sun);
    float window = step(.33,y)*step(y,.84)*step(.16,fract(x*.87));
    rgb = mix(rgb,vec3(.95,.64,.23)*(.58+.46*hash(vec2(floor(x*.87),id))),window);
    if(y<.22) rgb *= vec3(.7,.2,.12);
  }
  rgb = mist(rgb,world);
` + output + '}';

const spatialVertex = /* glsl */`
varying vec3 world;
void main(){
  vec4 p = modelMatrix*vec4(position,1.);
  world = p.xyz;
  gl_Position = projectionMatrix*viewMatrix*p;
}`;

const skyFragment = /* glsl */`
varying vec3 world;
` + common + `
void main(){
  vec3 ray = normalize(world-cameraPosition);
  float h = max(.001, ray.y);
  vec3 dusk = mix(vec3(.008,.024,.073),vec3(.22,.512,.723),morning);
  vec3 rgb = mix(haze(ray),dusk,1.-exp(-h*4.9));
  vec2 q = ray.xz/(h+.045)*1.35 + vec2(clock*.014,0.);
  float cover = .5*noise(q)+.27*noise(q*2.1)+.15*noise(q*4.35)+.08*noise(q*10.);
  float cloud = smoothstep(.32,.68,cover)*smoothstep(.02,.23,h);
  rgb += cloud*mix(vec3(.03,.06,.083),vec3(.28,.233,.162),morning);
  float dist = distance(ray,normalize(vec3(.15,.13,-1.)));
  rgb += morning*vec3(1.,.69,.34)*(.72*exp(-6.*dist)+.96*(1.-smoothstep(.027,.029,dist)));
  rgb *= .66+.34*gridPower;
` + output + '}';

const waterFragment = /* glsl */`
varying vec3 world;
` + common + `
void main(){
  vec2 q = world.xz;
  vec3 ray = normalize(world-cameraPosition);
  float wave = noise(q*vec2(.65,4.)+clock*.57)*.57+noise(q*vec2(1.8,8.)-clock*.65)*.43;
  float x = q.x+wave*2.;
  float streak = pow(max(0.,sin(2.8*x+.21*q.y)),13.)*smoothstep(.43,.79,wave);
  float sheen = pow(1.-abs(ray.y),3.);
  vec3 rgb = mix(vec3(.018,.044,.075),vec3(.075,.24,.315),morning);
  rgb += haze(ray)*(.33+.38*morning)*sheen*(.36+wave);
  rgb += streak*mix(vec3(.13,.42,.54),vec3(.73,.48,.28),morning);
  rgb += morning*exp(-10.*abs(ray.x-.15))*vec3(.99,.67,.29)*pow(wave,2.)*2.4;
  rgb += vec3(.45,.035,.012)*takeover*streak;
  rgb = mist(rgb,world);
` + output + '}';

export function createCity() {
  const scene = new THREE.Scene();
  const camera = new THREE.PerspectiveCamera(54,16/9,.12,1300);
  const uniforms = {
    clock:{value:0}, morning:{value:0}, gridPower:{value:1}, takeover:{value:0},
  };
  const shader = (vertexShader,fragmentShader,options={}) =>
    new THREE.ShaderMaterial({uniforms, vertexShader, fragmentShader, ...options});
  const sky = new THREE.Mesh(new THREE.SphereGeometry(970,48,24),
    shader(spatialVertex,skyFragment,{side:THREE.BackSide,depthWrite:false}));
  sky.renderOrder = -2;
  scene.add(sky);
  const water = new THREE.Mesh(new THREE.PlaneGeometry(1100,1100),
    shader(spatialVertex,waterFragment));
  water.rotation.x = -Math.PI/2;
  scene.add(water);

  let seed = 40143;
  function random() {
    seed = (Math.imul(1664525,seed)+1013904223) >>> 0;
    return seed / 4294967296;
  }
  const architecture = shader(buildingVertex,buildingFragment);
  const boxes = [], beacons = [];
  function block(x,y,z,w,h,d,kind=1,yaw=0) {
    boxes.push({x,y,z,w,h,d,kind,yaw,id:random()});
  }
  function emitBlocks(items) {
    const geometry = new THREE.BoxGeometry(1,1,1);
    const mesh = new THREE.InstancedMesh(geometry,architecture,items.length);
    const data = new Float32Array(items.length*3);
    const tr = new THREE.Object3D();
    items.forEach(({x,y,z,w,h,d,kind,yaw,id},i)=>{
      tr.position.set(x,y,z);
      tr.scale.set(w,h,d);
      tr.rotation.y = yaw;
      tr.updateMatrix();
      mesh.setMatrixAt(i,tr.matrix);
      data.set([kind,id,0],i*3);
    });
    geometry.setAttribute('data',new THREE.InstancedBufferAttribute(data,3));
    scene.add(mesh);
    return mesh;
  }

  function receiver(x,y,z,scale) {
    block(x,y+1.65*scale,z,.21*scale,3.3*scale,.21*scale,5);
    block(x,y+2.5*scale,z,1.1*scale,.21*scale,1.1*scale);
    block(x,y+3.3*scale,z,.34*scale,.44*scale,.34*scale,3);
    beacons.push([x,y+3.58*scale,z,scale]);
  }
  for(const side of [-1,1]){
    block(side*245,.42,-121,438,1.28,690);
    block(side*26.3,1.22,-121,1,.24,690,5);
    for(let i=0;i<11;i++){
      for(let j=0;j<29;j++){
        const x = side*(37+i*23+random()*3);
        const z = 155-j*22+random()*3;
        const w = 9+random()*9;
        const d = 10+random()*8;
        const h = 7+Math.pow(random(),1.4)*(i===0?48:80) + (random()<.1 && i>0 ? 30:0);
        const cap = random()<.63 ? h*.74 : h;
        block(x,cap/2+.98,z,w,cap,d,0);
        if(cap<h) block(x,(h+cap)/2+.98,z,w*.80,h-cap,d*.82,0);
        const top = h+1;
        block(x,top+.09,z,w*.83,.29,d*.83,5);
        if(i>6 || j>21) continue;
        if(random()<.7) block(x,top+.8,z,w*.55,1.75,d*.52);
        if(random()<.74) {
          receiver(x+w*.28,top,z+d*.25,.48+random()*1.36);
        }
        if(random()<.5) {
          const trim = random()<.65 ? 2:4;
          block(x-side*w*.504,cap*.57,z+d*.31,.1,cap*.71,.18,trim);
          block(x,cap+.85,z+d*.502,w*.94,.17,.09,trim);
        }
        if(i<4) {
          block(x-side*w*.45,cap*.49,z-d*.48,w*.27,cap*.97,d*.16);
          for(let r=0;r<3;r++){
            block(x+(random()-.5)*w*.71,top+.4,z+(random()-.5)*d*.7,1.65,1.1,1.37,5);
          }
        }
      }
    }
  }

  // A communication tower straddles the river; individual outriggers hold the iris.
  const cz = -182;
  const eyeY = 104;
  for(const side of [-1,1]) {
    block(side*14,37,cz,13,74,24,0);
    block(side*13,72,cz,10,22,15);
    for(let k=0;k<5;k++){
      const h = 87-k*4.6;
      const x = side*(11.1+k*2.32);
      block(x,h/2,cz+10.9,1.52,h,5,5);
      block(x,h/2,cz+13.52,.21,h,.12,3);
    }
    block(side*14,91,cz,1,17,2,5);
    receiver(side*14,99,cz,1.4);
  }
  block(0,61,cz,39,7,24,0);
  block(0,83,cz,29,3,12);
  const wheel = new THREE.Group();
  wheel.position.set(0,eyeY,cz);
  const lens = new THREE.Mesh(new THREE.SphereGeometry(8.7,52,28),shader(spatialVertex, /* glsl */`
    varying vec3 world;
    `+ common +`
    void main() {
      vec3 n = normalize(world-vec3(0.,104.,-182.));
      vec3 view = normalize(cameraPosition-world);
      float fres = 1.-abs(dot(view,n));
      float pulse = (.6+.4*sin(clock*3.1))*gridPower;
      vec3 rgb = vec3(.014,.035,.045)+haze(view)*(.08+.34*fres);
      rgb += (1.-morning)*vec3(1.3,.094,.035)*exp(-18.*abs(fres-.19))*(pulse+takeover);
      rgb = mist(rgb,world);
    `+output+'}'));
  wheel.add(lens);
  const gyros = [];
  for(let i=0;i<4;i++){
    const frame = new THREE.Group();
    const radius = 10.+i*1.93;
    const rim = new THREE.Mesh(new THREE.TorusGeometry(radius,.28,6,120),
      new THREE.MeshBasicMaterial({color:0x213c48}));
    const arc = new THREE.Mesh(new THREE.TorusGeometry(radius,.14,6,90,tau*.74),
      new THREE.MeshBasicMaterial({color:i%2?0xc95d42:0x94e1ed}));
    arc.position.z=.25;
    frame.add(rim,arc);
    wheel.add(frame);
    gyros.push(frame);
  }
  scene.add(wheel);
  // Rail segments overlap very slightly across the curve.
  for(let z=165;z>=-390;z-=3) {
    const x=railX(z), yaw=railYaw(z), stride=3.08/Math.cos(yaw);
    block(x,9.6,z,4.96,.74,stride,1,yaw);
    for(const side of [-1,1]){
      block(x+side*2.32,9.82,z,.10,.13,stride,2,yaw);
      block(x+side*1.11,10.02,z,.36,.16,stride,5,yaw);
    }
    if(z%18===0) {
      block(x,4.54,z,1.16,9.4,1.96,1,yaw);
      block(x,8.74,z,4.1,1.28,2.,5,yaw);
    }
  }
  emitBlocks(boxes);
  const cars = [];
  for(let i=0;i<9;i++){
    const start=boxes.length;
    block(0,.73,0,1.96,1.39,5.64,6);
    block(0,1.39,0,1.74,.27,5.48,5);
    block(0,1.56,0,1.12,.19,2.);
    block(0,.18,0,1.65,.36,5.76);
    for(const s of [-1,1]) block(.68*s,.44,2.835,.34,.22,.09,3);
    cars.push(emitBlocks(boxes.splice(start)));
  }

  const sparks = new THREE.InstancedBufferGeometry();
  sparks.copy(new THREE.PlaneGeometry(1,1));
  sparks.setAttribute('lamp',new THREE.InstancedBufferAttribute(new Float32Array(beacons.flat()),4));
  sparks.instanceCount=beacons.length;
  const lamps = new THREE.Mesh(sparks,shader(/* glsl */`
    attribute vec4 lamp;
    varying vec2 st;
    varying float power;
    uniform float clock, takeover, gridPower;
    void main(){
      vec4 v = viewMatrix*vec4(lamp.xyz,1.);
      vec2 scale = vec2(1.)*max(3.*lamp.w,abs(v.z)*.036);
      v.xy += scale*position.xy;
      gl_Position=projectionMatrix*v;
      st=uv-.5;
      float wave = smoothstep(0.,.3,clock-43.94-length(lamp.xz-vec2(0.,-148.))*.011);
      power = (gridPower*(.62+.36*sin(lamp.x+clock*3.5))+takeover*wave)*exp(-.004*abs(v.z));
    }`, /* glsl */`
    varying vec2 st;
    varying float power;
    void main(){
      float flare = exp(-length(st)*9.) + 1.8*exp(-length(st)*34.);
      gl_FragColor = vec4(1.,.066,.018,flare*power);
      #include <colorspace_fragment>
    }`,{transparent:true,depthWrite:false,blending:THREE.AdditiveBlending}));
  lamps.frustumCulled=false;
  scene.add(lamps);

  // Successive wavefronts leave a luminous leading edge and a tapering wake.
  const waves = [];
  const rippleMaterial = shader(spatialVertex,/* glsl */`
    varying vec3 world;
    `+common+`
    void main(){
      float d = distance(vec3(0.,104.,-182.),world);
      float alpha = smoothstep(9.,26.,d)*(1.-smoothstep(114.,220.,d));
      gl_FragColor = vec4(.13,.72,1.,alpha*.66);
      #include <colorspace_fragment>
    }`, {transparent:true,side:THREE.DoubleSide,depthWrite:false,blending:THREE.AdditiveBlending});
  const hoop = new THREE.RingGeometry(.994,1,180);
  for(let n=0;n<8;n++){
    const ring = new THREE.Mesh(hoop,rippleMaterial);
    ring.rotation.x = -Math.PI/2;
    scene.add(ring);
    waves.push(ring);
  }

  // A flock in the final quiet crossing. Each bird has a separate wing beat.
  const birds = [];
  const wingMaterial = new THREE.MeshBasicMaterial({color:0x3b555e,side:THREE.DoubleSide});
  const wingGeometry = new THREE.BufferGeometry();
  wingGeometry.setAttribute('position',new THREE.Float32BufferAttribute([
    0,0,.09, .16,.08,.43, .75,.02,.65, 0,0,.09, .75,.02,.65, .39,.09,.29,
    0,0,.09, .39,.09,.29, .49,0,0,
  ],3));
  for(let i=0;i<16;i++){
    const bird=new THREE.Group();
    const a = new THREE.Mesh(wingGeometry,wingMaterial);
    const b = new THREE.Mesh(wingGeometry,wingMaterial);
    b.scale.z=-1;
    bird.add(a,b);
    birds.push({bird,x:random()*21,y:random()*2.4,z:random()*12});
    scene.add(bird);
  }

  function update(t) {
    const dawn=t>=64;
    const outage=t>=43 && t<64;
    const smooth=THREE.MathUtils.smoothstep;
    uniforms.clock.value=t;
    uniforms.morning.value=dawn?1:0;
    uniforms.gridPower.value=outage?1-smooth(t,43.09,43.62):1;
    uniforms.takeover.value=outage?smooth(t,43.90,44.45):0;
    lamps.visible = !dawn;
    for(let i=0;i<gyros.length;i++){
      const group=gyros[i];
      group.rotation.set(.21*Math.sin(t*.48+i), .84*Math.sin(t*.59+i*1.62), i*1.94+t*.53);
      group.children[1].visible=!dawn;
    }
    for(let i=0;i<waves.length;i++){
      const r = ((t-20)*42+i*28)%224;
      waves[i].visible = !outage && !dawn;
      waves[i].position.set(0,eyeY-r*.32,cz);
      waves[i].scale.setScalar(r);
    }
    const front=dawn?9+9*(t-64):27-17.6*(t-22);
    cars.forEach((car,i)=>{
      const z=front+i*5.96;
      car.visible=!outage && z<157 && z>-382;
      car.position.set(railX(z)+1.13,10.22,z);
      car.rotation.y=railYaw(z);
    });
    birds.forEach(({bird,x,y,z},i)=>{
      bird.visible=dawn;
      if(!dawn) return;
      bird.position.set(18-x-(t-64)*3.35,7.4+y+Math.sin(t*1.6+i)*.36,44+z);
      const flap=Math.sin(t*(5.+i*.105)+i*4.97)*.51;
      bird.children[0].rotation.x=flap;
      bird.children[1].rotation.x=-flap;
      bird.rotation.y=-.24;
    });

    if(dawn){
      const u=(t-64)/5;
      camera.fov=54;
      camera.position.set(-14+4*u,3.35+1.25*u,82-12*u);
      camera.lookAt(-4,9,-3);
    } else if(outage){
      const u=(t-43)/5;
      camera.fov=48;
      camera.position.set(18-14*u,74-12*u,51-20*u);
      camera.lookAt(-38,24,-43);
    } else if(t<28){
      const u=(t-22)/6;
      const z=108-109*u;
      camera.fov=56+2*u;
      camera.position.set(railX(z)-7.,19+7*u,z);
      camera.lookAt(railX(z-80)*.55-5,24+10*u,z-100);
      camera.rotateZ(.028*Math.cos(u*Math.PI));
    } else {
      const u=(t-28)/6;
      camera.fov=49+7*u;
      camera.position.set(21+70*u,103+70*u,-102+126*u);
      camera.lookAt(0,91-35*u,cz+24*u);
    }
    sky.position.copy(camera.position);
    camera.updateProjectionMatrix();
    camera.updateMatrixWorld();
  }
  update(22);
  return {scene,camera,update};
}
