#!/bin/sh
set -eu
cd "$(dirname "$0")"
mkdir -p out
blender="${BLENDER:-/Applications/Blender.app/Contents/MacOS/Blender}"
"$blender" -b --factory-startup --python-exit-code 1 -P build.py
