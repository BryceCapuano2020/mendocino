import json
import re
import subprocess
from collections import defaultdict

from common import RAW, TILES, save

CHECKS = {"Lake Pillsbury": ("name", r"^Lake Pillsbury$"), "Hull Mountain": ("name", r"^Hull Mountain$"),
          "Black Butte": ("name", r"^Black Butte$"), "Plaskett Meadows": ("name", r"Plaskett"),
          "M1": ("ref", r"(^|;)(NF )?M1($|;)"), "FH7": ("ref", r"(^|;)(NF|FH) ?7($|;)"),
          "Snow Mountain": ("name", r"^Snow Mountain"), "Covelo": ("name", r"^Covelo$"),
          "Stonyford": ("name", r"^Stonyford$"), "Paskenta": ("name", r"^Paskenta$")}


def decode(path):
    text = subprocess.run(["tippecanoe-decode", "-Z14", "-z14", str(path)], capture_output=True, check=True).stdout
    found = defaultdict(set)
    spots = {}

    def walk(node, layer):
        if node["type"] == "FeatureCollection":
            layer = node.get("properties", {}).get("layer", layer)
            for child in node["features"]:
                walk(child, layer)
        else:
            key = json.dumps(node["properties"], sort_keys=True)
            found[layer].add(key)
            spot = node["geometry"]["coordinates"]
            while isinstance(spot[0], list):
                spot = spot[0]
            spots.setdefault((layer, key), [round(spot[0], 4), round(spot[1], 4)])

    walk(json.loads(text), None)
    return found, spots


def main():
    report = {"layers": {}, "places": {}}
    everything = []
    for tileset in ("base", "fires"):
        found, spots = decode(TILES / f"{tileset}.pmtiles")
        for layer, keys in sorted(found.items()):
            source = (RAW / "layers" / f"{layer}.geojsonl").read_text().splitlines()
            wanted = {json.dumps(json.loads(row)["properties"], sort_keys=True) for row in source}
            report["layers"][layer] = dict(features=len(source), distinct=len(wanted),
                                           distinct_in_z14_tiles=len(keys))
            everything += [(layer, json.loads(k), spots[layer, k]) for k in keys if layer != "fire"]
    for place, (field, pattern) in CHECKS.items():
        hits = [(layer, p, at) for layer, p, at in everything if re.search(pattern, str(p.get(field, "")))]
        report["places"][place] = dict(count=len(hits), layers=sorted({h[0] for h in hits}), sample=hits[:4])
    save(RAW / "verify.json", report)
    for layer, row in report["layers"].items():
        print(layer, row)
    for place, row in report["places"].items():
        print(place, row["count"], row["layers"], row["sample"][:3])


if __name__ == "__main__":
    main()
