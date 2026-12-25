#!/bin/sh
set -eu
cd "$(dirname "$0")"
test -f out/film/0192.png
if [ -f round2.wav ]; then
    set -- -i round2.wav -c:a aac -b:a 256k -ar 48000
else
    set -- -an
fi
ffmpeg -v error -y -framerate 24 -start_number 1 -i out/film/%04d.png "$@" -vf 'scale=out_color_matrix=bt709:out_range=tv,format=yuv420p' -c:v libx264 -preset slow -crf 15 -colorspace bt709 -color_primaries bt709 -color_trc bt709 -movflags +faststart -t 8 M07-II.mp4
if test -f ../M07.mp4 && test -f round2.wav; then
    ffmpeg -loglevel error -y -i ../M07.mp4 -i M07-II.mp4 -filter_complex '[0:v][0:a][1:v][1:a]concat=n=2:v=1:a=1[v][a]' -map '[v]' -map '[a]' -c:v libx264 -crf 15 -pix_fmt yuv420p -c:a aac -b:a 256k -ar 48000 -t 16 -movflags +faststart M07-full.mp4
fi
