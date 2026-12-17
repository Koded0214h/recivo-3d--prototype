#!/bin/sh
# Rebuilds public/models/*.glb from the Blender scripts. Needs Blender 4.2 or newer.
# Both jobs:  npm run models      One of them:  npm run models phone
set -e
cd "$(dirname "$0")/.."
if [ -z "$BLENDER" ]; then
  for app in "/Applications/Blender 2.app" "/Applications/Blender.app"; do
    [ -x "$app/Contents/MacOS/Blender" ] && BLENDER="$app/Contents/MacOS/Blender" && break
  done
fi
mkdir -p blender/build public/models
# Pieces must stay separate objects, so joining and flattening are off.
OPTIMIZE="npx -y @gltf-transform/cli@4 optimize"
KEEP="--compress meshopt --texture-compress webp --join false --flatten false --instance false --palette false --simplify false"

if [ "${1:-sink}" = "sink" ]; then
  "$BLENDER" -b --factory-startup --python-exit-code 1 -P blender/plumbing.py | grep EXPORTED
  $OPTIMIZE blender/build/sink.glb public/models/sink.glb $KEEP
fi

if [ "${1:-phone}" = "phone" ]; then
  # The phone's artwork is painted by a script too. Delete the folder to repaint it.
  if [ ! -d blender/build/phone_textures ]; then
    [ -d blender/build/venv ] || { python3 -m venv blender/build/venv && blender/build/venv/bin/pip -q install pillow numpy scipy; }
    blender/build/venv/bin/python blender/phone_kit/textures.py
  fi
  "$BLENDER" -b --factory-startup --python-exit-code 1 -P blender/phone.py | grep EXPORTED
  $OPTIMIZE blender/build/phone.glb public/models/phone.glb $KEEP --texture-size 4096
fi
