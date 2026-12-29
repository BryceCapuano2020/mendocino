import json
import subprocess
from pathlib import Path

import shapely
from pyproj import Transformer
from shapely.geometry import Point, box, mapping, shape
from shapely.ops import transform, unary_union

ROOT = Path(__file__).resolve().parents[2]
RAW, OUT = ROOT / "raw/base", ROOT / "raw/land"
MILE = 1609.344
to_meters = Transformer.from_crs(4326, 3310, always_xy=True).transform
to_degrees = Transformer.from_crs(3310, 4326, always_xy=True).transform
AREA = transform(to_meters, box(-123.40, 38.90, -122.35, 40.32))
AGENCY = {"BLM": "blm", "ST": "state", "BIA": "tribal", "USBR": "federal", "USACE": "federal", "LG": "local"}
DISPERSED = ("lower nye", "grizzly flat", "surveyors")


def grouped(name, key):
    groups = {}
    for f in json.loads((RAW / f"{name}.geojson").read_text())["features"]:
        g = shapely.make_valid(transform(to_meters, shape(f["geometry"]))).intersection(AREA)
        if not g.is_empty:
            groups.setdefault(key(f["properties"]), []).append(g)
    return {k: unary_union(v) for k, v in groups.items()}


def developed_sites():
    for f in json.loads((RAW / "usfs_recsite.geojson").read_text())["features"]:
        p = f["properties"]
        name = p["public_site_name"] or p["site_name"]
        if p["security_id"] == "0508" and not name.lower().startswith(DISPERSED):
            yield name, Point(to_meters(p["longitude"], p["latitude"]))
    for p in json.loads((ROOT / "data/places/nature.json").read_text()):
        developed = p["id"].startswith(("nature-cg-", "nature-th-", "nature-pic-", "nature-interp-"))
        if developed and not p["name"].lower().startswith(DISPERSED):
            yield p["name"], Point(to_meters(p["lon"], p["lat"]))


def main():
    forest = grouped("usfs_ownership", lambda p: (p["ownerclassification"] == "USDA FOREST SERVICE", p["forestname"]))
    survey = grouped("blm_sma", lambda p: p["ADMIN_AGENCY_CODE"])
    owned = {name: g for (mine, name), g in forest.items() if mine}
    all_forest = unary_union(list(owned.values()))
    second_opinion = survey["USFS"]
    land = [("nfs", name, g.intersection(second_opinion)) for name, g in owned.items()]
    taken = all_forest
    doubtful = [all_forest.difference(second_opinion), second_opinion.difference(all_forest)]
    land.append(("check", None, unary_union(doubtful)))
    taken = unary_union([taken, second_opinion])
    for code, kind in AGENCY.items():
        if code in survey:
            g = survey[code].difference(taken)
            taken = unary_union([taken, g])
            land.append((kind, {"USBR": "Bureau of Reclamation", "USACE": "Army Corps of Engineers"}.get(code), g))
    land.append(("private", None, AREA.difference(taken)))
    mendocino = next(g for name, g in owned.items() if "Mendocino" in name)
    sites = list(developed_sites())
    circles = unary_union([p.buffer(MILE, 48) for _, p in sites]).intersection(mendocino)
    print(len(sites), "site records;", round(circles.area / 4046.86), "acres within a mile, of", round(mendocino.area / 4046.86))
    write("land", [(g, {"kind": kind, **({"name": name} if name else {})}) for kind, name, g in land])
    write("nocamp", [(circles, {"kind": "nocamp"})])
    for kind, name, g in land:
        print(kind, name, round(g.area / 4046.86))
    subprocess.run(["tippecanoe", "-q", "-f", "-o", ROOT / "web/public/tiles/land.pmtiles", "-Z6", "-z13", "--detect-shared-borders",
                    "--no-tiny-polygon-reduction", "--no-feature-limit", "--no-tile-size-limit", "-S4", OUT / "land.geojson", OUT / "nocamp.geojson"], check=True)


def write(layer, items):
    features = []
    for g, properties in items:
        for part in getattr(shapely.make_valid(g), "geoms", [g]):
            if part.geom_type.endswith("Polygon") and part.area > 400:
                features.append({"type": "Feature", "properties": properties, "geometry": mapping(transform(to_degrees, part))})
    (OUT / f"{layer}.geojson").write_text(json.dumps({"type": "FeatureCollection", "features": features}))


main()
