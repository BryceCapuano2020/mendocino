#!/bin/sh
set -eu
cd "$(dirname "$0")"
PY=../../.venv/bin/python
mkdir -p ../../raw/terrain ../../web/public/tiles
$PY fetch.py dem &
dem=$!
$PY fetch.py landcover &
land=$!
wait $dem
wait $land
$PY dem.py
$PY mosaic.py
$PY relief.py
$PY contours.py
$PY forest.py
$PY verify.py
