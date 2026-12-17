#version 330
in vec3 rest;
in vec3 param;
uniform float time;
uniform vec2 eye;
uniform float size;
out vec3 model;
out vec3 position;
out vec3 coords;

void main(){
    vec3 p = rest;
    float span = param.x;
    float kind = param.z;
    float stroke = (time - 5.3) * 1.86;
    float station = p.x;
    if(abs(kind) == 1.0){
        station = mix(p.x, 295., smoothstep(0., .45, span));
        float sweep = sin(stroke - span * 1.75);
        p.y += (64.*sweep - 18.) * pow(span, 1.3);
        p.x -= 27. * span * cos(stroke - span);
        if(kind < 0.0){
            p.x -= 165. * span;
            p.y += 19. * span;
        }
    }
    if(abs(kind) == 2.0) station = mix(p.x, 870. + 85.*span, span);

    float spine = (station - 210.) / 690.;
    float bend = 1.62*stroke - 4.6*spine;
    float bank = 0.19 + 0.10*sin(stroke*.8) + smoothstep(470., 920., station)*(.53 + .21*cos(stroke - 2.));
    float cs = cos(bank), sn = sin(bank);
    p.yz = mat2(cs, -sn, sn, cs) * p.yz;
    p.y += (spine*spine * 60. + spine * 20.) * sin(bend) - 33.*spine;
    p.z += 54.*spine*spine*cos(bend * .8);
    // Tilt the head down to return the child's greeting.
    p.y += spine * 38.*sin(stroke*.75 + .7);
    p.x -= 0.08 * p.z;
    float eyeBank = 0.19 + 0.10*sin(stroke*.8);
    vec3 origin = vec3(210.-.08*108., 4.*cos(eyeBank) + 108.*sin(eyeBank), 0.);
    position = p - origin;
    vec2 screen = eye + size*position.xy;
    gl_Position = vec4(screen / vec2(836., 470.5) - 1., -p.z/550., 1.);
    model = rest;
    coords = param;
}
