#version 330
uniform float time;
uniform sampler2D grain;
in vec3 position;
in vec3 model;
in vec3 coords;
out vec4 color;

float flecks(vec2 st, float frequency, float threshold){
    vec2 cell = st * frequency;
    vec3 rnd = texture(grain, (floor(cell)+.5)/512.).rgb;
    vec2 local = fract(cell) - .15 - .7*rnd.xy;
    float size = .017 + .08*pow(rnd.x, 5.);
    return step(threshold, rnd.z) * (.70+.3*sin(rnd.y*46.+time*3.)) *
       (1.-smoothstep(.0, size+.052, length(local))) * (.4 + 1.4*rnd.x);
}

void main(){
    vec3 normal = normalize(cross(dFdx(position), dFdy(position)));
    if(normal.z < 0.) normal = -normal;
    float edge = pow(1.-clamp(normal.z, 0., 1.), 2.4);
    float x = model.x;
    float y = model.y;
    float kind = coords.z;
    vec2 map = vec2(x, y) + model.z * vec2(.065, .32);
    float base = texture(grain, map/26500.).r;
    float grainy = texture(grain, map/660.).g;
    float cloudy = .56*base+.28*texture(grain, map/7200.).b+.16*texture(grain,map/2150.).r;
    float belly = smoothstep(-.05, .89, normal.y);
    vec3 deep = vec3(.016,.084,.20);
    vec3 light = vec3(.22,.88,.96);
    vec3 col = mix(deep,vec3(.043,.33,.54),.36+1.1*(cloudy-.35));
    col += vec3(.17,.30,.45) * max(0., dot(normal,normalize(vec3(-.38,-1.,.2))));
    col = mix(col,vec3(.33,.77,.83),belly*.75);
    col += vec3(.035,.044,.062)*(grainy-.42);
    if(kind == 0.){
        float jaw = -25. + 26.*smoothstep(-20.,205.,x) - 5.*sin(x*.014);
        float lower = y - jaw;
        float throat = (1.-smoothstep(305., 530., x))*smoothstep(0.,6.,lower);
        float grooves = lower/(.56+.64*smoothstep(0.,270.,x))*.65;
        col += throat * (.11*pow(.5+.5*sin(grooves), 8.) + .05) * light;
        col *= 1. - throat*.42*pow(.5+.5*cos(grooves+.68), 5.);
        col *= 1.-.9*(1.-smoothstep(.3,2.4,abs(lower)))*(1.-smoothstep(148.,203.,x));
        col += .42*(1.-smoothstep(.0,1.35,abs(lower-2.3)))*(1.-smoothstep(150.,195.,x))*light;
        // Dark orbital recess, concentric iris, soft eyelid.
        vec2 d = (model.xy-vec2(210.,4.))*vec2(.79,1.);
        float r = length(d);
        col *= .33+.67*smoothstep(7.,17.,r);
        col += vec3(.30,.90,.94)*exp(-abs(r-9.8)*1.4);
        col = mix(col, vec3(.015,.045,.076), 1.-smoothstep(6.,8.,r));
        col += vec3(1.4,1.1,.58)*exp(-abs(r-4.)*1.3) + 1.3*exp(-length(d+vec2(2.,2.))*.8);
    }else{
        col += .09*light + .17*pow(coords.x,3.)*light;
        float rays = (model.x-.78*model.z-61.*coords.x)*.18;
        col += .08*light*pow(.5+.5*sin(rays),4.);
        if(kind < 0.) col *= .58;
    }
    float stripe = y+26.+17.*sin(x*.014)+12.*sin(x*.021+1.);
    float galaxy = exp(-.0013*stripe*stripe) * smoothstep(.34,.89,cloudy);
    col += vec3(.20,.54,.82)*galaxy;
    col += vec3(.32,.16,.32)*pow(1.-cloudy,3.)*1.4;
    col += vec3(.36,.78,.96)*edge;
    float stars = flecks(map,.089,.63) + .58*flecks(map,.205,.67)
                  + 1.12*flecks(map,.045,.83);
    col += vec3(.82,1.,1.)*stars*(.55+galaxy);
    color = vec4(col, 1.);
}
