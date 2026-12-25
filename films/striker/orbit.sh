#!/bin/sh
set -eu
cd "$(dirname "$0")"
mkdir -p out/orbit
"${BLENDER:-/Applications/Blender.app/Contents/MacOS/Blender}" -b M07.blend --python-exit-code 1 -P turntable.py -o //out/orbit/ -a
ffmpeg -loglevel error -y -framerate 24 -start_number 1 -i out/orbit/%04d.png -vf 'scale=out_color_matrix=bt709:out_range=tv,format=yuv420p' -c:v libx264 -preset slow -crf 15 -colorspace bt709 -color_primaries bt709 -color_trc bt709 -movflags +faststart M07-360.mp4
ffprobe -loglevel error -show_entries stream=codec_name,width,height,r_frame_rate,duration,nb_frames -of compact M07-360.mp4
