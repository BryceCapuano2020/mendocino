import json
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import date

import requests
from pyproj import Transformer

from area import EAST, NORTH, RAW, SOUTH, WEST

OUT = RAW / "burn"
URL = "https://imagery.geoplatform.gov/iipp/rest/services/Fire_Aviation/USFS_EDW_MTBS_CONUS/ImageServer/exportImage"
PIXEL = 38.21851414258813
to_mercator = Transformer.from_crs(4326, 3857, always_xy=True).transform
(west, south), (east, north) = to_mercator(WEST, SOUTH), to_mercator(EAST, NORTH)
THIS_YEAR = date.today().year
WIDTH, HEIGHT = round((east - west) / PIXEL), round((north - south) / PIXEL)


def fetch(year):
    path = OUT / f"mtbs-{year}.tif"
    if path.exists():
        return year, "kept"
    rule = {"mosaicMethod": "esriMosaicAttribute", "where": f"year={year}", "sortField": "year"}
    query = {
        "bbox": f"{west},{south},{east},{north}", "bboxSR": 3857, "imageSR": 3857, "size": f"{WIDTH},{HEIGHT}",
        "format": "tiff", "pixelType": "U8", "interpolation": "RSP_NearestNeighbor", "mosaicRule": json.dumps(rule),
        "renderingRule": json.dumps({"rasterFunction": "None"}), "f": "image"}
    problem = ""
    for attempt in range(4):
        try:
            reply = requests.get(URL, timeout=60, params=query)
            if reply.headers.get("content-type", "").startswith("image/tiff"):
                path.write_bytes(reply.content)
                return year, len(reply.content)
            problem = reply.text[:200]
        except requests.RequestException as error:
            problem = str(error)[:200]
        time.sleep(3 * (attempt + 1))
    return year, None if year < THIS_YEAR - 2 else f"not out yet: {problem}"


with ThreadPoolExecutor(4) as pool:
    results = list(pool.map(fetch, range(1984, THIS_YEAR)))
for result in results:
    print(*result, flush=True)
if missing := [year for year, found in results if found is None]:
    raise SystemExit(f"no burn picture for {missing}, run it again")
