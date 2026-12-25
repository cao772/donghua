#!/bin/sh
set -eu
cd "$(dirname "$0")"
mkdir -p out/film
"${BLENDER:-/Applications/Blender.app/Contents/MacOS/Blender}" -b M07.blend -o //out/film/ -s "${1:-1}" -e "${2:-192}" -a
