#!/bin/sh
set -eu
cd "$(dirname "$0")"
bb="${BLENDER:-/Applications/Blender.app/Contents/MacOS/Blender}"
mkdir -p out/film
if [ ! -f ../M07.blend ]; then sh ../run.sh; fi
"$bb" -b ../M07.blend --python-exit-code 1 -P round2.py
