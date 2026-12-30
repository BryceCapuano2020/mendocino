import json
import subprocess
from collections import defaultdict

from common import OUT, RAW, save


def decode(path):
    text = subprocess.run(["tippecanoe-decode", "-Z14", "-z14", str(path)], capture_output=True, check=True).stdout
    found = defaultdict(set)

    def walk(node, layer):
        if node["type"] == "FeatureCollection":
            layer = node.get("properties", {}).get("layer", layer)
            for child in node["features"]:
                walk(child, layer)
        else:
            found[layer].add(json.dumps(node["properties"], sort_keys=True))

    walk(json.loads(text), None)
    return found


def main():
    report, lost = {}, []
    for tileset in ("base", "fires"):
        if not (OUT / f"{tileset}.pmtiles").exists():
            continue
        found = decode(OUT / f"{tileset}.pmtiles")
        for path in sorted((RAW / "layers").glob("*.geojsonl")):
            layer = path.stem
            if (layer == "fire") != (tileset == "fires"):
                continue
            rows = path.read_text().splitlines()
            wanted = {json.dumps(json.loads(row)["properties"], sort_keys=True) for row in rows}
            report[layer] = dict(features=len(rows), distinct=len(wanted), in_tiles=len(found[layer]))
            if len(found[layer]) < len(wanted) * 0.9:
                lost.append(layer)
            print(layer, report[layer])
    save(RAW / "verify.json", report)
    if lost:
        raise SystemExit(f"features missing from the tiles: {', '.join(lost)}")


if __name__ == "__main__":
    main()
