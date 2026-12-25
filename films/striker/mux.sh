#!/bin/sh
set -eu
cd "$(dirname "$0")"
test -f out/film/0192.png
test -f impact.wav
ffmpeg -loglevel error -y -framerate 24 -start_number 1 -i out/film/%04d.png -i impact.wav -vf 'scale=out_color_matrix=bt709:out_range=tv,format=yuv420p' -c:v libx264 -preset slow -crf 15 -colorspace bt709 -color_primaries bt709 -color_trc bt709 -c:a aac -b:a 256k -ar 48000 -movflags +faststart -t 8 M07.mp4
ffprobe -loglevel error -show_entries stream=codec_name,width,height,r_frame_rate,sample_rate,channels,duration,nb_frames -of compact M07.mp4
