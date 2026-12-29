#!/bin/sh
set -e
cd "$(dirname "$0")"
python=../../.venv/bin/python
mkdir -p ../../raw/base
pids=""
for source in usfs blm fires counties osm gnis; do
  $python fetch_$source.py & pids="$pids $!"
done
for pid in $pids; do wait $pid; done
$python fetch_elevation.py
$python build.py
$python verify.py
