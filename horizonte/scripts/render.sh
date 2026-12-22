#!/usr/bin/env bash
# De las dos tomas al MP4 final:  bash scripts/render.sh toma1.mp4 toma2.mp4
# Necesita ffmpeg, bun install, y PY = un Python con: opencv-python-headless numpy scipy soundfile pyloudnorm numba
# y los samples CC0 https://github.com/sgossner/VSCO-2-CE en .cache/samples/vsco
# Sin argumentos solo repite el ultimo paso (textos), con la imagen y el audio ya generados.
set -euo pipefail
cd "$(dirname "$0")/.."
PY="${PY:-python3}"
W=.cache/trabajo
if [ $# -ge 2 ]; then
	mkdir -p $W/fr $W/fg public/media/fg public/audio
	cp "$1" $W/v1.mp4
	cp "$2" $W/v2.mp4
	"$PY" scripts/track.py $W
	"$PY" scripts/lamp.py $W
	"$PY" scripts/plates.py $W render
	cp $W/plate.mp4 public/media/
	cp $W/fg/*.webp public/media/fg/
	"$PY" "scripts/${MUSICA:-compose_misterio}.py" # MUSICA=compose para la primera version
fi
mkdir -p out
bunx remotion render src/index.ts IdaYVuelta out/tmp.mp4 --codec=h264 --crf=17 --pixel-format=yuv420p --color-space=bt709 --audio-codec=aac --audio-bitrate=256k ${REMOTION_BROWSER_EXECUTABLE:+--browser-executable=$REMOTION_BROWSER_EXECUTABLE}
ffmpeg -y -v error -i out/tmp.mp4 -c copy -movflags +faststart out/ida-y-vuelta.mp4
rm out/tmp.mp4
