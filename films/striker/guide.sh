#!/bin/sh
set -eu
cd "$(dirname "$0")"
"${BLENDER:-/Applications/Blender.app/Contents/MacOS/Blender}" -b --factory-startup --python-exit-code 1 -P proportions.py
ffmpeg -y -loglevel error -framerate 24 -i out/guide%04d.png -pix_fmt yuv420p -c:v libx264 -crf 13 out/guide.mp4
mkdir -p out/sections
ffmpeg -y -loglevel error -i out/guide.mp4 -vf 'select=not(mod(n\,9))' -fps_mode vfr out/sections/%02d.png
