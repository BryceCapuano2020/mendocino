import json
import subprocess

import shapely
from pyproj import Transformer
from shapely.geometry import Point, box, mapping, shape
from shapely.ops import transform, unary_union

from area import BBOX, HOME, METERS, OUT, RAW, RULES

BASE, WORK = RAW / "base", RAW / "land"
MILE, ACRE = 1609.344, 4046.86
to_meters = Transformer.from_crs(4326, METERS, always_xy=True).transform
to_degrees = Transformer.from_crs(METERS, 4326, always_xy=True).transform
AREA = transform(to_meters, box(*BBOX))
AGENCY = {
    "BLM": ("blm", None), "ST": ("state", None), "BIA": ("tribal", None), "NTVALL": ("tribal", None), "NTVPIC": ("tribal", None),
    "NPS": ("nps", None), "FWS": ("federal", "Fish and Wildlife Service"), "USBR": ("federal", "Bureau of Reclamation"),
    "USACE": ("federal", "Army Corps of Engineers"), "DOD": ("federal", "Department of Defense"), "ARMY": ("federal", "Army"),
    "USAF": ("federal", "Air Force"), "NAVY": ("federal", "Navy"), "USMC": ("federal", "Marine Corps"),
    "DOE": ("federal", "Department of Energy"), "LG": ("local", None),
}
PRIVATE = {"PVT", "UND"}
FOREST = "USFS"


def grouped(name, key):
    groups = {}
    for f in json.loads((BASE / f"{name}.geojson").read_text())["features"]:
        g = shapely.make_valid(transform(to_meters, shape(f["geometry"]))).intersection(AREA)
        if not g.is_empty:
            groups.setdefault(key(f["properties"]), []).append(g)
    return {k: unary_union(v) for k, v in groups.items()}


def developed_sites(rule):
    skipped = tuple(rule["except"])
    for f in json.loads((BASE / "usfs_recsite.geojson").read_text())["features"]:
        p = f["properties"]
        name = p["public_site_name"] or p["site_name"] or ""
        if p["security_id"] == rule["org"] and not name.lower().startswith(skipped):
            yield Point(to_meters(p["longitude"], p["latitude"]))
    for file in sorted((HOME / "places").glob("*.json")):
        for p in json.loads(file.read_text()):
            if p["id"].startswith(tuple(rule["places"])) and not p["name"].lower().startswith(skipped):
                yield Point(to_meters(p["lon"], p["lat"]))


def ownership():
    nothing = shapely.Polygon()
    forest = grouped("usfs_ownership", lambda p: (p["ownerclassification"] == "USDA FOREST SERVICE", p["forestname"]))
    survey = grouped("blm_sma", lambda p: p["ADMIN_AGENCY_CODE"])
    owned = {name: g for (mine, name), g in forest.items() if mine}
    all_forest, second_opinion = unary_union(list(owned.values())), survey.get(FOREST, nothing)
    land = [("nfs", name, g.intersection(second_opinion)) for name, g in owned.items()]
    land.append(("check", None, all_forest.symmetric_difference(second_opinion)))
    taken = unary_union([all_forest, second_opinion])
    for code in [*AGENCY, *sorted(set(survey) - set(AGENCY) - PRIVATE - {FOREST})]:
        if code in survey:
            kind, name = AGENCY.get(code, ("check", None))
            land.append((kind, name, survey[code].difference(taken)))
            taken = unary_union([taken, survey[code]])
    land.append(("private", None, AREA.difference(taken)))
    return owned, [entry for entry in land if entry[2].area > ACRE]


def main():
    owned, land = ownership()
    circles = [unary_union([p.buffer(rule["siteBuffer"]["miles"] * MILE, 48) for p in developed_sites(rule["siteBuffer"])]).intersection(owned[rule["name"]])
               for rule in RULES if "siteBuffer" in rule and rule["name"] in owned]
    write("land", [(g, {"kind": kind, **({"name": name} if name else {})}) for kind, name, g in land])
    write("nocamp", [(g, {"kind": "nocamp"}) for g in circles])
    for kind, name, g in land:
        print(kind, name, round(g.area / 4046.86))
    print("nocamp", [round(g.area / 4046.86) for g in circles])
    subprocess.run(["tippecanoe", "-q", "-f", "-o", OUT / "land.pmtiles", "-Z6", "-z13", "--detect-shared-borders",
                    "--no-tiny-polygon-reduction", "--no-feature-limit", "--no-tile-size-limit", "-S4", WORK / "land.geojson", WORK / "nocamp.geojson"], check=True)
    (OUT / "land.json").write_text(json.dumps(sorted({kind for kind, _, _ in land})) + "\n")


def write(layer, items):
    features = []
    for g, properties in items:
        for part in getattr(shapely.make_valid(g), "geoms", [g]):
            if part.geom_type.endswith("Polygon") and part.area > 400:
                features.append({"type": "Feature", "properties": properties, "geometry": mapping(transform(to_degrees, part))})
    (WORK / f"{layer}.geojson").write_text(json.dumps({"type": "FeatureCollection", "features": features}))


main()
