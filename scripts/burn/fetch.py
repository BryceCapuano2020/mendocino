import json
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import requests
from pyproj import Transformer

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "raw/burn"
URL = "https://imagery.geoplatform.gov/iipp/rest/services/Fire_Aviation/USFS_EDW_MTBS_CONUS/ImageServer/exportImage"
PIXEL = 38.21851414258813
to_mercator = Transformer.from_crs(4326, 3857, always_xy=True).transform
(west, south), (east, north) = to_mercator(-123.40, 38.90), to_mercator(-122.35, 40.32)
WIDTH, HEIGHT = round((east - west) / PIXEL), round((north - south) / PIXEL)


def fetch(year):
    path = OUT / f"mtbs-{year}.tif"
    if path.exists():
        return year, "kept"
    rule = {"mosaicMethod": "esriMosaicAttribute", "where": f"year={year}", "sortField": "year"}
    reply = requests.get(URL, timeout=110, params={
        "bbox": f"{west},{south},{east},{north}", "bboxSR": 3857, "imageSR": 3857, "size": f"{WIDTH},{HEIGHT}",
        "format": "tiff", "pixelType": "U8", "interpolation": "RSP_NearestNeighbor", "mosaicRule": json.dumps(rule),
        "renderingRule": json.dumps({"rasterFunction": "None"}), "f": "image"})
    if not reply.headers.get("content-type", "").startswith("image/tiff"):
        return year, reply.text[:200]
    path.write_bytes(reply.content)
    return year, len(reply.content)


if __name__ == "__main__":
    years = [int(y) for y in sys.argv[1:]] or range(1984, 2025)
    with ThreadPoolExecutor(4) as pool:
        for result in pool.map(fetch, years):
            print(*result, flush=True)
