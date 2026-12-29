#!/bin/sh
set -e
cd "$(dirname "$0")/../.."
sh scripts/oldmaps/fetch_scans.sh
py=.venv/bin/python
$py scripts/oldmaps/usgs.py
$py scripts/oldmaps/prepare.py
$py scripts/oldmaps/build_usgs.py usgs1920 usgs1951 usgs1981
$py scripts/oldmaps/build_hand.py county1885 usfs1915 usfs1951
$py scripts/oldmaps/finalize.py
