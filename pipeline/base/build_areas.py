import json
import re
from collections import Counter, defaultdict

import shapely
import shapely.ops
from shapely.geometry import LineString, Point

from area import SETTINGS
from common import RAW, load
from sea import sea
from geo import AREA, MILE, clipped, feature, geom, meters, parts, title


def elements(name):
    return json.loads((RAW / f"osm_{name}.json").read_text())["elements"]


def polygons(features):
    for f in features:
        if f["geometry"]:
            shaped = shapely.union_all(parts(clipped(geom(f)), "Polygon"))
            if not shaped.is_empty:
                yield f["properties"], shaped


SMALL = 1.5e6


def outline(g):
    kept = [shapely.Polygon(p.exterior, [r for r in p.interiors if meters(shapely.Polygon(r)).area > SMALL])
            for p in parts(g, "Polygon") if meters(p).area > SMALL]
    return shapely.union_all(kept)


def boundary():
    out = []
    for source, kind, key in [("usfs_forest", "forest", "forestname"), ("nps_boundary", "park", "UNIT_NAME"), ("counties", "county", "NAME")]:
        for p, g in polygons(load(source)):
            shown = outline(g) if kind == "park" else g
            if not shown.is_empty:
                out.append(feature(shown, {"kind": kind, "name": title(p[key])}, 6))
    return out


def wilderness():
    out = []
    seen = set()
    for p, g in polygons(load("usfs_wilderness")):
        name = p["wildernessname"]
        seen.add(name.replace(" Wilderness", ""))
        out.append(feature(g, {"name": name}))
    for p, g in polygons(load("blm_wilderness")):
        name = title(p["NLCS_NAME"]).replace(" Wilderness", "")
        if name in seen:
            continue
        out.append(feature(g, {"name": name + " Wilderness"}))
    out += [feature(g, {"name": p["NAME"]}) for p, g in polygons(load("wilderness")) if p["Agency"] in ("NPS", "FWS")]
    return out


def plss():
    out = []
    for p, g in polygons(load("usfs_section")):
        number = str(p["sectionnumber"]).strip()
        out.append(feature(g, {"township": p["township"].replace(" ", ""), "range": p["range"].replace(" ", ""),
                               "section": int(number) if number.isdigit() else number}, 11))
    return out


def way_line(geometry):
    return LineString([(n["lon"], n["lat"]) for n in geometry]) if len(geometry) > 1 else None


def rings(members, role):
    lines = [way_line(m.get("geometry", [])) for m in members if m.get("role", "") == role and m.get("geometry")]
    lines = [line for line in lines if line]
    return shapely.union_all(list(shapely.ops.polygonize(shapely.union_all(lines)))) if lines else shapely.Polygon()


def water():
    out = [feature(polygon, {}, 6) for polygon in parts(sea(), "Polygon")]
    for e in elements("water"):
        tags = e.get("tags", {})
        if tags.get("water") in ("wastewater", "basin") or "waterway" in tags:
            continue
        if e["type"] == "way":
            line = way_line(e.get("geometry", []))
            if not line or not line.is_ring:
                continue
            shaped = shapely.Polygon(line.coords)
        elif e["type"] == "relation":
            members = e.get("members", [])
            shaped = rings(members, "outer").union(rings(members, "")).difference(rings(members, "inner"))
        else:
            continue
        for polygon in parts(clipped(shaped), "Polygon"):
            square_km = meters(polygon).area / 1e6
            out.append(feature(polygon, {"name": tags.get("name")}, 6 if square_km > 1 else 10 if square_km > 0.05 else 12))
    return out


def streams():
    ways = []
    lengths = Counter()
    for e in elements("water"):
        tags = e.get("tags", {})
        if e["type"] != "way" or tags.get("waterway") not in ("river", "stream"):
            continue
        line = way_line(e.get("geometry", []))
        if not line:
            continue
        for piece in parts(clipped(line), "LineString"):
            ways.append((tags, piece))
            lengths[tags.get("name")] += meters(piece).length / MILE
    out = []
    for tags, line in ways:
        name = tags.get("name")
        intermittent = tags.get("intermittent") == "yes"
        kind = tags["waterway"]
        if kind == "river":
            zoom = 6
        elif name:
            zoom = 8 if lengths[name] > 10 else 11 if intermittent else 10
        else:
            zoom = 13 if intermittent else 12
        out.append(feature(line, {"name": name, "kind": kind, "intermittent": intermittent}, zoom))
    return out, {name: length for name, length in lengths.items() if name}


def normal(name):
    return re.sub(r"[^a-z0-9]", "", name.lower().replace("mountain", "mtn").replace("mount", "mt"))


def feet(text):
    found = re.match(r"\s*(\d+(\.\d+)?)", text or "")
    return round(float(found[1]) * 3.28084) if found else None


GNIS_KINDS = {"Summit": "peak", "Spring": "spring", "Valley": "valley", "Basin": "valley", "Ridge": "ridge",
              "Flat": "flat", "Gap": "gap", "Stream": "creek", "Populated Place": "locale", "Crossing": "locale"}


def gnis_points():
    for source in ["populated", "landforms", "streams", "hydro", "crossings", "hist_cultural", "hist_hydro",
                   "hist_physical"]:
        for f in load(f"gnis_{source}"):
            p = f["properties"]
            kind = GNIS_KINDS.get(p["gaz_featureclass"], "locale" if source == "hist_cultural" else None)
            if not kind or not f["geometry"]:
                continue
            c = f["geometry"]["coordinates"]
            lon, lat = c[0] if f["geometry"]["type"] == "MultiPoint" else c
            yield dict(name=p["gaz_name"], kind=kind, lon=lon, lat=lat, fid=int(p["gaz_id"]), ele=None, place=None)


def osm_points():
    natural = {"peak": "peak", "spring": "spring", "saddle": "gap", "valley": "valley", "ridge": "ridge"}
    for e in elements("points"):
        tags = e.get("tags", {})
        place = tags.get("place")
        kind = natural.get(tags.get("natural")) or (
            "town" if place in ("city", "town", "village", "hamlet") else "locale" if place else None)
        if not kind or "name" not in tags:
            continue
        where = e.get("center", e)
        fid = tags.get("gnis:feature_id", "").split(";")[0]
        yield dict(name=tags["name"], kind=kind, lon=where["lon"], lat=where["lat"],
                   fid=int(fid) if fid.isdigit() else None, ele=feet(tags.get("ele")), place=place)


def peak_steps(points):
    if "peakFeet" in SETTINGS:
        return SETTINGS["peakFeet"]
    heights = sorted((p["ele"] for p in points if p["kind"] == "peak" and p["ele"]), reverse=True)
    return [heights[int(len(heights) * share)] for share in (0.02, 0.08, 0.25, 0.5)] if heights else [0, 0, 0, 0]


def rank(point, lengths, steps):
    kind, place, ele = point["kind"], point["place"], point["ele"] or 0
    if kind == "town":
        return {"city": 1, "town": 1, "village": 2}.get(place, 3)
    if kind == "peak":
        return next((level for level, feet_up in enumerate(steps, 1) if ele >= feet_up), 5)
    if kind == "creek":
        return 3 if lengths.get(point["name"], 0) > 15 else 5
    return {"valley": 3, "ridge": 4, "flat": 4, "gap": 4, "spring": 5, "locale": 4}[kind]


def names(lengths):
    elevation = json.loads((RAW / "elevation.json").read_text())
    merged = []
    by_name = defaultdict(list)
    by_fid = {}
    for point in list(gnis_points()) + list(osm_points()):
        xy = meters(Point(point["lon"], point["lat"]))
        reach = 6000 if point["kind"] in ("ridge", "valley", "creek") else 2000
        twin = by_fid.get(point["fid"]) if point["fid"] else None
        twin = twin or next((o for o, at in by_name[normal(point["name"])] if at.distance(xy) < reach), None)
        if twin:
            twin["ele"] = twin["ele"] or point["ele"]
            twin["place"] = twin["place"] or point["place"]
            if point["kind"] == "town":
                twin["kind"] = "town"
            continue
        by_name[normal(point["name"])].append((point, xy))
        if point["fid"]:
            by_fid[point["fid"]] = point
        merged.append(point)
    for point in merged:
        if not point["ele"] and point["kind"] in ("peak", "gap"):
            point["ele"] = elevation.get(f"{point['lon']:.5f},{point['lat']:.5f}")
    steps = peak_steps(merged)
    out = []
    for point in merged:
        level = rank(point, lengths, steps)
        properties = {k: point[k] for k in ("name", "kind", "ele", "fid")}
        properties["rank"] = level
        location = Point(point["lon"], point["lat"])
        if not clipped(location).is_empty:
            out.append(feature(location, properties, {1: 6, 2: 8, 3: 9, 4: 10, 5: 11}[level]))
    return out


USFS_SITES = {"CAMPGROUND": "campground", "GROUP CAMPGROUND": "campground", "CAMPING AREA": "campground",
              "HORSE CAMP": "campground", "TRAILHEAD": "trailhead", "PICNIC SITE": "picnic"}


def usfs_site_kind(p):
    name = (p.get("public_site_name") or p.get("site_name") or "").upper()
    if "OHV" in name or "STAGING" in name:
        return "ohv"
    if "GUARD STATION" in name or "RANGER" in name or "WORK CENTER" in name:
        return "ranger"
    if p["site_subtype"] == "LOOKOUT/CABIN":
        return "cabin" if "CABIN" in name else "lookout"
    return USFS_SITES.get(p["site_subtype"])


def osm_site_kind(tags):
    if tags.get("tourism") == "camp_site":
        return "campground"
    if tags.get("tourism") == "picnic_site":
        return "picnic"
    if tags.get("amenity") == "ranger_station":
        return "ranger"
    if tags.get("emergency") == "fire_lookout" or tags.get("tower:type") in ("observation", "fire_lookout"):
        return "lookout"
    if tags.get("highway") == "trailhead":
        return "trailhead"
    if tags.get("barrier") == "gate":
        return "gate"
    if "ford" in tags and tags["ford"] != "no":
        return "ford"
    if tags.get("tourism") in ("wilderness_hut", "alpine_hut") or tags.get("building") == "cabin":
        return "cabin"
    if tags.get("aeroway") in ("aerodrome", "airstrip", "runway"):
        return "airstrip"
    if tags.get("sport") == "motocross":
        return "ohv"
    return None


def sites():
    forests = [g for p, g in polygons(load("usfs_forest")) if p["forestname"] in SETTINGS["forests"]]
    public = [g for name in ("nps_boundary", "holdings") for _, g in polygons(load(name))]
    forest = shapely.union_all(forests).buffer(0.05) if forests else shapely.union_all(public) if public else AREA
    shapely.prepare(forest)
    kept = []
    for f in load("usfs_recsite"):
        kind = usfs_site_kind(f["properties"])
        if kind and f["geometry"]:
            p = f["properties"]
            kept.append(dict(name=title(p.get("public_site_name") or p.get("site_name")), kind=kind, src="usfs",
                             point=geom(f), at=meters(geom(f))))
    order = sorted(elements("points"), key=lambda e: e.get("tags", {}).get("aeroway") == "runway")
    for e in order:
        tags = e.get("tags", {})
        kind = osm_site_kind(tags)
        where = e.get("center", e)
        if not kind or "lon" not in where:
            continue
        point = Point(where["lon"], where["lat"])
        if kind in ("gate", "ford") and not forest.contains(point):
            continue
        at = meters(point)
        reach = {"gate": 10, "ford": 10, "airstrip": 1500}.get(kind, 300)
        twin = next((s for s in kept if s["kind"] == kind and s["at"].distance(at) < reach), None)
        if twin:
            twin["name"] = twin["name"] or tags.get("name")
            twin["src"] = "both" if twin["src"] == "usfs" else twin["src"]
            continue
        kept.append(dict(name=tags.get("name"), kind=kind, src="osm", point=point, at=at))
    zoom = {"gate": 12, "ford": 12, "ranger": 9, "lookout": 9, "airstrip": 9}
    return [feature(s["point"], {k: s[k] for k in ("name", "kind", "src")}, zoom.get(s["kind"], 10))
            for s in kept if not clipped(s["point"]).is_empty]
