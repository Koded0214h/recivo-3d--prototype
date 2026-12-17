#!/bin/sh
# Rebuilds public/models/*.glb from the Blender scripts. Needs Blender 4.2.
# All of them:  npm run models      Just one:  npm run models -- roof
set -e
cd "$(dirname "$0")/.."
BLENDER="${BLENDER:-/Applications/Blender 2.app/Contents/MacOS/Blender}"
mkdir -p blender/build public/models

build() {
  "$BLENDER" -b --factory-startup --python-exit-code 1 -P "blender/$2.py" 2>&1 | grep -E "EXPORTED|Error|line "
  # Pieces must stay separate objects, so joining and flattening are off.
  npx -y @gltf-transform/cli@4 optimize "blender/build/$1.glb" "public/models/$1.glb" \
    --compress meshopt --texture-compress webp --join false --flatten false --instance false --palette false --simplify false \
    | grep -v "Skipping TEXCOORD"
}

case "${1:-all}" in sink | all) build sink plumbing ;; esac
case "${1:-all}" in roof | all) build roof roofing ;; esac
