#version 330
in vec2 uv;
out vec4 color;
uniform sampler2D shore;
uniform sampler2D whale;
uniform sampler2D grain;
uniform vec2 eye;
uniform float time;
uniform vec3 camera;
const vec2 extent = vec2(1672., 941.);
const vec2 bulb = vec2(334.,358.);
const vec3 cyan = vec3(.37,.88,1.);
const vec3 gold = vec3(1.,.57,.13);

float noise(vec2 p){
    return texture(grain,(p+.5)/512.).r;
}
float pulse(float age, float hold){
    return smoothstep(-.014,.056,age) * (1.-smoothstep(hold,hold+.18,age));
}
float notes(float t){
    return pulse(t,.10) + pulse(t-.5,.10) + pulse(t-1.,.36);
}
float gleam(vec2 p, float radius){
    float r = length(p)/radius;
    vec2 a = abs(p)/radius;
    return 1.5*exp(-r*r*2.) + .55*exp(-r*.45)
           + .48*exp(-a.y*6.-a.x*.15) + .35*exp(-a.x*6.-a.y*.26);
}
float sparks(vec2 p, float units, float cutoff){
    vec2 d = p/units;
    vec3 seed = texture(grain,(floor(d)+.5)/512.).rgb;
    vec2 off = fract(d) - .1 - .8*seed.xy;
    float flash = .6+.4*sin(time*(2.+seed.y*3.)+seed.x*193.);
    float r = (.021+.039*seed.y)*flash;
    return step(cutoff,seed.z) * flash * (1.-smoothstep(.0,r,length(off)));
}
float foam(vec2 p){
    vec2 st = vec2(p.x*.023, p.y*.31);
    float a = noise(st - vec2(time*.62,time*1.65));
    float b = noise(st*vec2(1.6,.45)+vec2(time,time*.95));
    return pow(max(.0, a*.5+b*.5), 4.);
}
vec3 bloom(vec2 pos, float level){
    vec2 r = vec2(exp2(level))*.48/extent;
    vec3 result = textureLod(whale,pos,level).rgb*2.;
    result += textureLod(whale,pos+r,level).rgb + textureLod(whale,pos-r,level).rgb;
    r.x *= -1.;
    result += textureLod(whale,pos+r,level).rgb + textureLod(whale,pos-r,level).rgb;
    return result / 6.;
}

void main(){
    vec2 p = (uv - .5) * extent / camera.z + camera.xy;
    vec2 st = p/extent;
    vec3 base = texture(shore,st).rgb;
    float calling = notes(time-.86) + .79*pulse(time-9.,.38);
    float answer = notes(time-4.12);
    float awake = smoothstep(5.12, 6.64, time);
    vec2 lamp = p - bulb;
    vec2 toEye = p - eye;
    float lat = p.y - 573.;
    float coast = 490.+smoothstep(610.,900.,p.y)*555.;
    float ocean = smoothstep(-1.,6.,lat)*smoothstep(coast,coast+44.,p.x);
    float surf = foam(p);
    float sky = 1.-smoothstep(484.,572.,p.y);
    float starfield = sparks(p,46.,.73) + .65*sparks(p,28.,.87);
    vec3 col = base;
    // The glow of the lamp travels across the enamel and wet basalt.
    col += gold * calling * (gleam(lamp,17.)+.39*exp(-length(lamp)/95.));
    col += vec3(.8,.95,1.) * calling * exp(-length(lamp)*.072);
    col += calling * smoothstep(.13,.60,base.r) * vec3(.46,.30,.10)
            * exp(-length((p-vec2(376.,433.))/100.));
    col += gold * calling * exp(-length((p-vec2(373.,838.))/vec2(19.,54.))) * (.22+surf);
    // Glints run along the painted wave crests, with a thinner band in the distance.
    float glints = smoothstep(.175,.55,base.g) * (surf*.96-.088);
    col += ocean * cyan * glints;
    float line = exp(-abs(p.x-eye.x-30.*sin(p.y*.19+time))/max(27.,128.+lat*.19));
    col += ocean * cyan * (awake*.39+answer*.85) * (surf*2.7+.052) * line;
    col += sky * starfield * vec3(.68,.82,.97) * smoothstep(335.,505.,p.x);
    float clouds = noise(p/vec2(113.,53.)+time*vec2(.14,-.03))*.54
             +.33*noise(p/vec2(47.,26.)-time*.1)+.13*noise(p/17.+time*.09);
    col += cyan*exp(-abs(lat+47.)*.009)*(.035+awake*.13)*(clouds-.22);
    col += cyan*answer*.16*exp(-length(toEye)/124.);
    if(time>4.55){
        vec4 body = texture(whale,st);
        float arrival = length(toEye)+75.*(clouds-.5);
        float wave = 625.*(time-5.08)-arrival;
        float reveal = smoothstep(-45.,225.,wave);
        float distant = smoothstep(4.55, 5.8, time) * step(.65,body.b) * .43;
        float show = max(reveal, distant);
        vec3 mist = bloom(st,5.85)*.52 + bloom(st,3.8)*.32;
        col += mist*reveal*vec3(.33,.58,.74);
        col = mix(col, body.rgb + col*.15, (.83*show)*body.a);
        col += cyan*body.a*exp(-abs(wave-81.)*.011)*.26;
        vec2 moving = p+vec2(time*29.,-time*18.);
        float trail = smoothstep(365.,610.,p.x) * exp(-abs(p.y-284.+60.*sin(p.x*.008-time))/178.);
        float dust = sparks(moving,22.,.57)+sparks(moving*1.6,17.,.66)+sparks(moving*.54,34.,.74);
        col += trail * sky * (.11*clouds+dust*2.1) * reveal * cyan;
        // A ribbon of glowing spray follows the wake of the flukes.
        float wake = p.y-eye.y+57. + 48.*sin(p.x*.010+time*1.5);
        float veil = exp(-abs(wake)*.016)*smoothstep(110.,590.,toEye.x);
        col += veil * reveal * (.18*clouds + 1.8*dust) * vec3(.69,.87,1.);
        col += vec3(1.,.81,.48)*awake*.55*gleam(toEye,5.);
    }
    col += vec3(.62,.91,1.) * answer * (gleam(toEye,17.)+.48*exp(-length(toEye)/70.));
    col *= 1.0 - .18 * dot(uv-.5,uv-.5);
    col += (noise(uv*extent+floor(time*24.))-.5)*.012;
    color = vec4(col * (1.-smoothstep(9.65,10.03,time)),1.);
}
