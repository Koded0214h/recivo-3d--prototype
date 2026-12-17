#!/bin/sh
# Rebuilds public/models/*.glb from the Blender scripts. Needs Blender 4.2 or newer.
# All of them:  npm run models      Just one:  npm run models -- roof
set -e
cd "$(dirname "$0")/.."
if [ -z "$BLENDER" ]; then
  for app in "/Applications/Blender 2.app" "/Applications/Blender.app"; do
    [ -x "$app/Contents/MacOS/Blender" ] && BLENDER="$app/Contents/MacOS/Blender" && break
  done
fi
mkdir -p blender/build public/models

# build <model> <script> [more options for the optimizer]
build() {
  model=$1 script=$2
  shift 2
  "$BLENDER" -b --factory-startup --python-exit-code 1 -P "blender/$script.py" 2>&1 | grep -E "EXPORTED|Error|line "
  # Pieces must stay separate objects, so joining and flattening are off.
  npx -y @gltf-transform/cli@4 optimize "blender/build/$model.glb" "public/models/$model.glb" \
    --compress meshopt --texture-compress webp --join false --flatten false --instance false --palette false --simplify false "$@" \
    | grep -v "Skipping TEXCOORD"
}

# The phone's artwork is painted by a script too. Delete the folder to repaint it.
paint_phone() {
  [ -d blender/build/phone_textures ] && return
  [ -d blender/build/venv ] || { python3 -m venv blender/build/venv && blender/build/venv/bin/pip -q install pillow numpy scipy; }
  blender/build/venv/bin/python blender/phone_kit/textures.py
}

case "${1:-all}" in sink | all) build sink plumbing ;; esac
case "${1:-all}" in roof | all) build roof roofing ;; esac
case "${1:-all}" in phone | all) paint_phone && build phone phone --texture-size 4096 ;; esac
