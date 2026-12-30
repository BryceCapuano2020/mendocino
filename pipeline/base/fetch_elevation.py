import json
import math
from concurrent.futures import ThreadPoolExecutor

import requests

from common import HEADERS, OUT, RAW, load, save

CACHE = RAW / "elevation.json"


def osm_peaks():
    elements = json.loads((RAW / "osm_points.json").read_text())["elements"]
    return [(e["lon"], e["lat"]) for e in elements
            if e.get("tags", {}).get("natural") in ("peak", "saddle") and "ele" not in e["tags"]]


def gnis_peaks():
    out = []
    for f in load("gnis_landforms"):
        if f["properties"]["gaz_featureclass"] in ("Summit", "Gap"):
            c = f["geometry"]["coordinates"]
            out.append(tuple(c[0] if f["geometry"]["type"] == "MultiPoint" else c))
    return out


def key(point):
    return f"{point[0]:.5f},{point[1]:.5f}"


def elevation(point):
    try:
        reply = requests.get("https://epqs.nationalmap.gov/v1/json", headers=HEADERS, timeout=30,
                             params=dict(x=point[0], y=point[1], units="Feet", wkid=4326))
        value = float(reply.json()["value"])
    except (requests.RequestException, ValueError, KeyError, TypeError):
        return key(point), False
    return key(point), None if math.isnan(value) or value < -1000 else round(value)


cache = json.loads(CACHE.read_text()) if CACHE.exists() else {}
todo = [p for p in gnis_peaks() + osm_peaks() if key(p) not in cache]
failed = 0
with ThreadPoolExecutor(10) as pool:
    for index, (k, value) in enumerate(pool.map(elevation, todo)):
        if value is not False:
            cache[k] = value
        else:
            failed += 1
        if index % 50 == 49:
            save(CACHE, cache)
save(CACHE, cache)
if failed > len(cache) * 0.05:
    raise SystemExit(f"{failed} heights did not arrive, run it again")
save(OUT / "peaks.json", cache)
print("elevation", len(cache), flush=True)
