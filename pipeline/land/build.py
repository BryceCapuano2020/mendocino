import json
import subprocess

import shapely
from pyproj import Transformer
from shapely.geometry import Point, box, mapping, shape
from shapely.ops import transform, unary_union

from area import BBOX, HOME, METERS, OUT, RAW, RULES
from sea import sea

BASE, WORK = RAW / "base", RAW / "land"
MILE, ACRE, GAP = 1609.344, 4046.86, 15
to_meters = Transformer.from_crs(4326, METERS, always_xy=True).transform
to_degrees = Transformer.from_crs(METERS, 4326, always_xy=True).transform
AREA = transform(to_meters, shapely.segmentize(box(*BBOX), 0.01))
AGENCY = {
    "BLM": ("blm", None), "ST": ("state", None), "BIA": ("tribal", None), "NTVALL": ("tribal", None), "NTVPIC": ("tribal", None),
    "NPS": ("nps", None), "FWS": ("federal", "Fish and Wildlife Service"), "USBR": ("federal", "Bureau of Reclamation"),
    "USACE": ("federal", "Army Corps of Engineers"), "DOD": ("federal", "Department of Defense"), "ARMY": ("federal", "Army"),
    "USAF": ("federal", "Air Force"), "NAVY": ("federal", "Navy"), "USMC": ("federal", "Marine Corps"),
    "DOE": ("federal", "Department of Energy"), "LG": ("local", None),
}
HOLDERS = {"State": "state", "County": "local", "City": "local", "Special District": "local", "Non Profit": "trust", "Federal": "federal", "Private": "trust"}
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


def plain_name(holder):
    first, _, rest = holder.removeprefix("United States ").partition(", ")
    return f"{rest} {first}" if rest.endswith(" of") else first if not rest else holder


def by_state(ground):
    for state, g in sorted(grouped("counties", lambda p: p["STATE"]).items()):
        yield state, ground.intersection(g)


def ownership():
    nothing = shapely.Polygon()
    water = transform(to_meters, sea())
    country = unary_union(list(grouped("counties", lambda p: p["STATE"]).values())).difference(water)
    forest = grouped("usfs_ownership", lambda p: (p["ownerclassification"] == "USDA FOREST SERVICE", p["forestname"]))
    survey = grouped("blm_sma", lambda p: p["ADMIN_AGENCY_CODE"])
    covered = unary_union(list(survey.values()))
    if covered.intersection(country).area < country.area * 0.9:
        raise SystemExit("the ownership survey covers too little of this area")
    owned = {name: g for (mine, name), g in forest.items() if mine}
    all_forest, second_opinion = unary_union(list(owned.values())), survey.get(FOREST, nothing)
    land = [("nfs", name, g.intersection(second_opinion)) for name, g in owned.items()]
    land.append(("check", None, all_forest.symmetric_difference(second_opinion)))
    taken, later = unary_union([all_forest, second_opinion]), []
    for code in [*AGENCY, *sorted(set(survey) - set(AGENCY) - PRIVATE - {FOREST})]:
        if code in survey:
            kind, name = AGENCY.get(code, ("check", None))
            mine = survey[code].difference(taken)
            if code == "NPS":
                for unit, g in sorted(grouped("nps_boundary", lambda p: p["UNIT_NAME"]).items(), key=lambda i: i[1].area):
                    land.append((kind, unit, mine.intersection(g)))
                    mine = mine.difference(g)
            if code not in ("ST", "LG"):
                land.append((kind, name, mine))
            else:
                later.append((kind, name, mine))
                continue
            taken = unary_union([taken, survey[code]])
    for (level, holder), g in sorted(grouped("holdings", lambda p: (p["AGNCY_LEV"], p["AGNCY_NAME"])).items()):
        land.append(("nps" if holder == "United States National Park Service" else HOLDERS.get(level, "check"), plain_name(holder), g.difference(taken)))
        taken = unary_union([taken, g])
    for kind, name, mine in later:
        land.append((kind, name, mine.difference(taken)))
        taken = unary_union([taken, mine])
    private = unary_union([survey[code] for code in PRIVATE if code in survey]).difference(taken)
    land.append(("private", None, private))
    gaps = country.difference(unary_union([taken, private]))
    land.append(("check", None, gaps.buffer(-GAP).buffer(GAP).intersection(gaps)))
    return owned, [(kind, name, g.difference(water)) for kind, name, g in land if g.difference(water).area > ACRE]


def main():
    owned, land = ownership()
    circles = [unary_union([p.buffer(rule["siteBuffer"]["miles"] * MILE, 48) for p in developed_sites(rule["siteBuffer"])]).intersection(owned[rule["name"]])
               for rule in RULES if "siteBuffer" in rule and rule["name"] in owned]
    parts = [(g, {"kind": kind, **({"name": name} if name else {})}) for kind, name, g in land if kind != "blm"]
    parts += [(g, {"kind": "blm", "state": state}) for kind, _, whole in land if kind == "blm" for state, g in by_state(whole)]
    write("land", parts)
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
