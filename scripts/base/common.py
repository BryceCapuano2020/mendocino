import json
import time
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parents[2]
RAW = ROOT / "raw" / "base"
TILES = ROOT / "web" / "public" / "tiles"
BBOX = (-123.40, 38.90, -122.35, 40.32)
EDW = "https://apps.fs.usda.gov/arcx/rest/services/EDW"
HEADERS = {"User-Agent": "forest-map-builder/1.0"}


def request(url, params=None, data=None, timeout=240):
    for attempt in range(5):
        try:
            if data is None:
                reply = requests.get(url, params=params, headers=HEADERS, timeout=timeout)
            else:
                reply = requests.post(url, data=data, headers=HEADERS, timeout=timeout)
            reply.raise_for_status()
            payload = reply.json()
            if "error" in payload:
                raise RuntimeError(payload["error"])
            return payload
        except Exception as error:
            print("retry", url, str(error)[:200], flush=True)
            time.sleep(10 * (attempt + 1))
    raise RuntimeError("gave up: " + url)


def save(path, payload):
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_suffix(".tmp")
    temp.write_text(json.dumps(payload))
    temp.replace(path)


def load(name):
    return json.loads((RAW / f"{name}.geojson").read_text())["features"]


def arcgis(name, layer_url, fields="*", simplify=None, size=1000, where="1=1"):
    target = RAW / f"{name}.geojson"
    if target.exists():
        return
    features, offset, page = [], 0, 0
    while True:
        cache = RAW / "pages" / f"{name}-{page}.json"
        if cache.exists():
            payload = json.loads(cache.read_text())
        else:
            params = dict(where=where, geometry=",".join(map(str, BBOX)), geometryType="esriGeometryEnvelope",
                          inSR=4326, outSR=4326, spatialRel="esriSpatialRelIntersects", outFields=fields,
                          f="geojson", resultOffset=offset, resultRecordCount=size)
            if simplify:
                params["maxAllowableOffset"] = simplify
            payload = request(layer_url + "/query", data=params)
            save(cache, payload)
        got = payload.get("features", [])
        features += got
        offset += len(got)
        page += 1
        more = payload.get("exceededTransferLimit") or payload.get("properties", {}).get("exceededTransferLimit")
        if not got or not (more or len(got) == size):
            break
    save(target, {"type": "FeatureCollection", "features": features})
    print(name, len(features), flush=True)
