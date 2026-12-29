#!/bin/sh
mkdir -p "$(dirname "$0")/../../raw/oldmaps/src"
cd "$(dirname "$0")/../../raw/oldmaps/src"
ia() { curl -sfL -o "$1_jp2.zip" "https://archive.org/download/$1/$1_jp2.zip"; }
printf '%s\n' CAT31437373 CAT10675198 CAT31437458 CAT31437457 CAT31437791 | xargs -P4 -I{} curl -sfL -o {}_jp2.zip https://archive.org/download/{}/{}_jp2.zip
curl -sfL -o lake1892.jp2 https://tile.loc.gov/storage-services/service/gmd/gmd436/g4363/g4363l/la000021.jp2
curl -sfL -o tehama1878.jp2 https://tile.loc.gov/storage-services/service/gmd/gmd436/g4363/g4363t/la000047.jp2
curl -sfL -o colusa1885.jp2 https://tile.loc.gov/storage-services/service/gmd/gmd436/g4363/g4363c/la000016.jp2
for f in *_jp2.zip; do unzip -oqj "$f" -d "${f%_jp2.zip}"; done
