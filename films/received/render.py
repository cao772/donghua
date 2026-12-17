"""Local animation preview of 收到. Run from this folder with Python 3 and FFmpeg."""
import subprocess
from pathlib import Path
from tempfile import TemporaryDirectory

import moderngl as gl
import numpy as np
from PIL import Image

from score import render_audio
from whale import build_whale

ROOT = Path(__file__).resolve().parent
OUTPUT = (1600, 900)
FPS = 24
PLATE = (1672, 941)
QUAD = """
#version 330
out vec2 uv;
void main(){
    uv = vec2((gl_VertexID<<1)&2, gl_VertexID&2);
    gl_Position = vec4(uv*2.-1., 0., 1.);
}
"""


def ease(start, end, t):
    x = max(0., min(1., (t-start)/(end-start)))
    return x*x*(3.-2.*x)


def framing(t):
    # Cut on the relay click, then drift back as the whole animal comes into view.
    if t < .75:
        return (822 - 52*t, 467., 1.06 + .094*t)
    if t < 2.75:
        return (454 + 21*t, 427.-10*t, 2.23 + .075*t)
    pull = ease(3.03, 7.69, t)
    return (828.+8.*pull, 422.+48.5*pull, 1.155 - .155*pull)


def setup():
    ctx = gl.create_standalone_context(require=330)
    whale = ctx.program(vertex_shader=(ROOT/'whale.vert').read_text(),
                        fragment_shader=(ROOT/'whale.frag').read_text())
    sea = ctx.program(vertex_shader=QUAD, fragment_shader=(ROOT/'sea.frag').read_text())
    verts, indices = build_whale()
    animal = ctx.vertex_array(whale, [(ctx.buffer(verts), '3f 3f', 'rest', 'param')],
                              ctx.buffer(indices))
    screen = ctx.vertex_array(sea, [])
    with Image.open(ROOT/'first-frame.png') as im:
        assert im.size == PLATE
        backdrop = ctx.texture(im.size, 3, im.convert('RGB').tobytes())
    rng = np.random.default_rng(831)
    grain = ctx.texture((512,512), 3, rng.integers(256, size=(512,512,3),dtype='u1'))
    grain.filter = (gl.LINEAR, gl.LINEAR)
    layer = ctx.texture(PLATE, 4, dtype='f2')
    layer.repeat_x = layer.repeat_y = False
    mesh_pass = ctx.framebuffer(layer, ctx.depth_renderbuffer(PLATE))
    film = ctx.simple_framebuffer(OUTPUT, components=3)
    sea['shore'] = 0
    sea['whale'] = 1
    whale['grain'] = sea['grain'] = 2

    def render(t):
        swim = ease(5.25,10.18,t)
        eye = (1046. - 357.*swim, 321. - 56.*np.sin(swim*2.8) + 42.*swim)
        grain.use(2)
        mesh_pass.use()
        mesh_pass.clear(0., 0., 0., 0.)
        if t > 4.55:
            ctx.enable(gl.DEPTH_TEST)
            whale['size'] = .695 + .435*swim
            whale['eye'] = eye
            whale['time'] = t
            animal.render()
        layer.build_mipmaps(max_level=6)
        film.use()
        ctx.disable(gl.DEPTH_TEST)
        backdrop.use(0)
        layer.use(1)
        sea['eye'] = eye
        sea['time'] = t
        sea['camera'] = framing(t)
        screen.render(vertices=3)
        return film.read(components=3, alignment=1)
    return render


def main():
    render = setup()
    with TemporaryDirectory(dir=ROOT) as temp:
        soundtrack = Path(temp)/'signal.wav'
        render_audio(soundtrack)
        output = Path(temp)/'received-preview.mp4'
        command = [
            'ffmpeg','-hide_banner','-loglevel','error','-f','rawvideo',
            '-pixel_format','rgb24','-s',f'{OUTPUT[0]}x{OUTPUT[1]}',
            '-framerate',str(FPS),'-i','pipe:0','-i',str(soundtrack),'-c:v','libx264',
            '-pix_fmt','yuv420p','-crf','16','-c:a','aac','-b:a','224k',
            '-movflags','+faststart',str(output)
        ]
        with subprocess.Popen(command,stdin=subprocess.PIPE) as encoder:
            with encoder.stdin as pipe:
                for index in range(10*FPS):
                    pipe.write(render(index/FPS))
            if encoder.wait():
                raise RuntimeError('FFmpeg could not encode the preview')
        print(output.replace(ROOT/output.name))


if __name__ == '__main__':
    main()
