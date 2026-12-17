#!/bin/sh
# Rebuilds public/models/*.glb from the Blender scripts. Needs Blender 4.2.
set -e
cd "$(dirname "$0")/.."
BLENDER="${BLENDER:-/Applications/Blender 2.app/Contents/MacOS/Blender}"
mkdir -p blender/build public/models
"$BLENDER" -b --factory-startup --python-exit-code 1 -P blender/plumbing.py | grep EXPORTED
# Pieces must stay separate objects, so joining and flattening are off.
npx -y @gltf-transform/cli@4 optimize blender/build/sink.glb public/models/sink.glb \
  --compress meshopt --texture-compress webp --join false --flatten false --instance false --palette false --simplify false
