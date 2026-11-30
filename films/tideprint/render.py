"""Render the six-second woodcut seascape with Pillow and FFmpeg."""
from math import cos, exp, sin, tau
from pathlib import Path
import random
import subprocess
from tempfile import TemporaryDirectory

from PIL import Image, ImageDraw

SIZE = (960, 540)
FPS = 30
SECONDS = 6
PAPER = (244, 231, 200)
INK = (23, 53, 66)
SUN = (215, 80, 50)
HORIZON = 252


def paper():
    image = Image.new("RGB", SIZE, PAPER)
    draw = ImageDraw.Draw(image)
    grain = random.Random(868)
    for _ in range(11000):
        x, y = grain.randrange(SIZE[0]), grain.randrange(SIZE[1])
        draw.line((x, y, x + grain.randrange(1, 4), y), fill=(230, 215, 183))
    return image


def wave(x, depth, phase):
    distance = depth ** 1.65
    crest = exp(-((x - 315 - 52 * sin(phase)) / 130) ** 2)
    swell = sin(x / 95 - phase + depth * 6) * (9 + 11 * crest)
    ripples = sin(x / 46 + phase - depth * 8) * 2.5
    return HORIZON + 350 * distance + (swell + ripples) * (0.13 + depth)


def frame(base, index):
    phase = tau * index / (FPS * SECONDS)
    image = base.copy()
    draw = ImageDraw.Draw(image)
    sun_x, sun_y = 624 + 16 * sin(phase), 188 + 34 * cos(phase)
    radius = 80
    draw.ellipse((sun_x-radius, sun_y-radius, sun_x+radius, sun_y+radius), fill=SUN)
    # A low stationary headland anchors the horizon while the sea moves.
    shore = [(0, 236), (52, 230), (81, 218), (123, 224), (174, 210),
             (198, 211), (242, 194), (269, 199), (335, 232),
             (398, 240), (457, 251), (480, 255), (0, 260)]
    draw.polygon(shore, fill=(100, 127, 125))
    xs = range(-4, SIZE[0] + 5, 4)
    horizon = [(x, wave(x, 0, phase)) for x in xs]
    draw.polygon(horizon + [(SIZE[0]+4, SIZE[1]), (-4, SIZE[1])], fill=INK)
    for row in range(1, 48):
        depth = row / 47
        points = [(x, wave(x, depth, phase)) for x in xs]
        tint = tuple(round(a + depth * (b - a))
                     for a, b in zip((138, 161, 148), (235, 215, 171)))
        width = 1 + round(2 * depth)
        draw.line(points, fill=tint, width=width)
        glint_x = sun_x + depth * 34 * sin(row * 1.7 + phase)
        spread = (81 - 44 * depth) * (0.76 + 0.24 * cos(row * 1.23 - phase))
        glint = [(x, y) for x, y in points if abs(x - glint_x) < spread]
        if len(glint) > 1:
            draw.line(glint, fill=(240, 149, 90), width=width + 1)
    return image


def main():
    output = Path(__file__).resolve().with_name("tideprint.mp4")
    base = paper()
    with TemporaryDirectory(dir=output.parent) as temp:
        staged = Path(temp) / output.name
        command = [
            "ffmpeg", "-hide_banner", "-loglevel", "error", "-f", "rawvideo",
            "-pixel_format", "rgb24", "-video_size", f"{SIZE[0]}x{SIZE[1]}",
            "-framerate", str(FPS), "-i", "pipe:0", "-an", "-c:v", "libx264",
            "-crf", "18", "-pix_fmt", "yuv420p", "-movflags", "+faststart", str(staged),
        ]
        with subprocess.Popen(command, stdin=subprocess.PIPE) as encoder:
            with encoder.stdin as stream:
                for index in range(FPS * SECONDS):
                    stream.write(frame(base, index).tobytes())
            if encoder.wait():
                raise RuntimeError("FFmpeg failed to encode the film")
        staged.replace(output)
    print(output)


if __name__ == "__main__":
    main()
