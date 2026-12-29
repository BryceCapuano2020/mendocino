import json
import re

import shapely

from common import RAW, load
from geo import AREA, MILE, Corridor, clipped, degrees, feature, geom, meters, parts, route_key, title
from match import Index, split

ROAD_TAGS = {"motorway", "motorway_link", "trunk", "trunk_link", "primary", "primary_link", "secondary",
             "secondary_link", "tertiary", "tertiary_link", "unclassified", "residential", "service", "track",
             "road", "living_street"}
HIGHWAY = {"motorway", "motorway_link", "trunk", "trunk_link", "primary", "primary_link", "secondary", "secondary_link"}
MAIN_ROADS = HIGHWAY | {"tertiary", "tertiary_link"}
MINOR_SERVICE = {"driveway", "parking_aisle", "drive-through", "alley", "emergency_access"}
OSM_SURFACE = {"paved": ["asphalt", "paved", "concrete", "chipseal", "concrete:plates"],
               "gravel": ["gravel", "compacted", "fine_gravel", "pebblestone"],
               "dirt": ["dirt", "ground", "earth", "unpaved", "natural", "sand", "mud", "rocky", "grass"]}
OSM_SURFACE = {value: cls for cls, values in OSM_SURFACE.items() for value in values}
USFS_USE = {"1": "hike", "2": "horse", "3": "bike", "4": "moto", "5": "atv", "6": "4wd"}


def lines(features):
    for f in features:
        if f["geometry"]:
            for line in parts(clipped(geom(f)), "LineString"):
                yield f["properties"], meters(line)


def dates(text):
    text = (text or "").strip()
    return text if text and text != "None" else None


def usfs_record(p, veh, season=None, seasonal=False):
    level = str(p.get("operationalmaintlevel") or p.get("oper_maint_level") or "")[:1]
    surface = (p.get("surfacetype") or p.get("surface_type") or "")[:3]
    cls = {"AC ": "paved", "BST": "paved", "AGG": "gravel"}.get(surface)
    if not cls:
        cls = "track" if level == "2" or veh == "closed" else "dirt"
    return dict(ref=p.get("id"), name=title(p.get("name")), cls=cls, veh=veh, season=season, seasonal=seasonal,
                surface={"AC ": "asphalt", "BST": "chipseal", "AGG": "gravel", "NAT": "native",
                         "IMP": "improved native"}.get(surface), level=level)


def mvum_record(p):
    street = p.get("passengervehicle") == "open"
    offroad = p.get("atv") == "open"
    veh = "all" if street and offroad else "highway_legal" if street else "ohv" if offroad else None
    season = dates(p.get("passengervehicle_datesopen")) or dates(p.get("atv_datesopen"))
    return usfs_record(p, veh, season, p.get("seasonal") == "seasonal")


def usfs_roads():
    out = [(line, mvum_record(p)) for p, line in lines(load("mvum_road"))]
    for source, veh in (("usfs_road", None), ("usfs_road_closed", "closed")):
        corridor = Corridor([line for line, _ in out], 20)
        out += [(rest, usfs_record(p, veh)) for p, line in lines(load(source)) for rest in corridor.outside(line)]
    return out


def osm_ways(wanted):
    for way in json.loads((RAW / "osm_highway.json").read_text())["elements"]:
        tags = way.get("tags", {})
        if wanted(tags) and len(way.get("geometry", [])) > 1:
            line = shapely.LineString([(n["lon"], n["lat"]) for n in way["geometry"]])
            for piece in parts(line.intersection(AREA), "LineString"):
                yield tags, meters(piece)


def road_wanted(tags):
    return tags.get("highway") in ROAD_TAGS and tags.get("service") not in MINOR_SERVICE and tags.get("area") != "yes"


def road_properties(tags, usfs):
    highway = tags.get("highway") if tags else None
    osm_surface = OSM_SURFACE.get(tags.get("surface")) if tags else None
    surface = tags.get("surface") if tags else None
    unpaved = usfs and usfs["surface"] in ("gravel", "native", "improved native") or osm_surface in ("gravel", "dirt")
    if highway in HIGHWAY and not unpaved:
        cls = "highway"
    elif usfs and usfs["surface"] in ("asphalt", "chipseal"):
        cls = "paved"
    elif osm_surface == "paved":
        cls = "paved"
    elif usfs and usfs["surface"] == "gravel" or osm_surface == "gravel":
        cls = "gravel"
    elif usfs:
        cls = usfs["cls"]
    elif highway == "track":
        cls = "track"
    elif osm_surface:
        cls = "dirt"
    else:
        cls = "paved" if highway in ("tertiary", "tertiary_link", "residential", "living_street") else "dirt"
    usfs = usfs or {}
    tags = tags or {}
    ref = re.sub(r"\bNF (?=M\d)", "", tags.get("ref") or usfs.get("ref") or "") or None
    return dict(name=tags.get("name") or usfs.get("name"), ref=ref, cls=cls,
                surface=surface or usfs.get("surface"), veh=usfs.get("veh"), season=usfs.get("season"),
                seasonal=bool(usfs.get("seasonal")) or tags.get("seasonal") == "yes")


def road_zoom(properties, highway):
    cls, ref = properties["cls"], properties.get("ref") or ""
    if cls == "highway" or highway in HIGHWAY:
        return 6
    if ref.replace("NF ", "").startswith(("M", "FH")) or highway == "tertiary":
        return 7
    if highway == "service":
        return 12
    return {"paved": 9, "gravel": 9, "dirt": 10, "track": 11}[cls]


def build_roads():
    usfs = usfs_roads()
    usfs_index = Index([line for line, _ in usfs], [r["ref"] for _, r in usfs])
    out, osm_lines, osm_refs = [], [], []
    matched_miles = 0.0
    for tags, line in osm_ways(road_wanted):
        osm_lines.append(line)
        osm_refs.append(tags.get("ref"))
        for label, piece in split(line, tags.get("ref"), usfs_index):
            record = usfs[label][1] if label >= 0 else None
            if record and record["veh"] == "closed" and tags["highway"] in MAIN_ROADS:
                record = None
            properties = road_properties(tags, record)
            properties["src"] = "both" if record else "osm"
            matched_miles += piece.length / MILE if record else 0
            out.append((piece, properties, road_zoom(properties, tags["highway"])))
    osm_index = Index(osm_lines, osm_refs)
    added = []
    total = 0.0
    for line, record in usfs:
        total += line.length / MILE
        for label, piece in split(line, record["ref"], osm_index):
            if label < 0 and piece.length >= MIN_ADD:
                properties = road_properties(None, record)
                properties["src"] = "usfs"
                added.append(piece)
                out.append((piece, properties, road_zoom(properties, None)))
    added_miles = sum(p.length for p in added) / MILE
    near = Corridor(osm_lines, 80)
    doubles = sum(p.intersection(near.around(p)).length for p in added) / MILE
    stats = dict(usfs_miles=round(total, 1), usfs_miles_covered_by_osm=round(total - added_miles, 1),
                 usfs_miles_added=round(added_miles, 1), osm_miles_tagged_usfs=round(matched_miles, 1),
                 added_miles_within_80m_of_osm=round(doubles, 1),
                 mvum_miles=round(sum(line.length for line, r in usfs if r["veh"] in ("all", "highway_legal", "ohv")) / MILE, 1))
    return [feature(degrees(line), p, z) for line, p, z in out], stats


def usfs_uses(p):
    codes = str(p.get("allowed_terra_use") or "")
    return ",".join(v for k, v in USFS_USE.items() if k in codes and codes != "N/A") or None


def mvum_uses(p):
    name = p.get("mvum_symbol_name") or ""
    return "4wd,atv,moto" if "all vehicles" in name else "atv,moto" if "50" in name else "moto"


def usfs_trails():
    out = [(line, dict(name=title(p.get("trail_name")), ref=p.get("trail_no"), use=usfs_uses(p), src="usfs"))
           for p, line in lines(load("usfs_trail"))]
    mvum = [(line, dict(name=title(p.get("name")), ref=p.get("id"), use=mvum_uses(p), src="usfs"))
            for p, line in lines(load("mvum_trail"))]
    by_ref = {route_key(r["ref"]): r for _, r in mvum}
    for _, record in out:
        other = by_ref.get(route_key(record["ref"]))
        if other and not record["use"]:
            record["use"] = other["use"]
    corridor = Corridor([line for line, _ in out], 30)
    out += [(rest, record) for line, record in mvum for rest in corridor.outside(line)]
    return out


def trail_wanted(tags):
    highway = tags.get("highway")
    if tags.get("footway") in ("sidewalk", "crossing"):
        return False
    return highway in ("path", "bridleway") or highway in ("footway", "cycleway") and "name" in tags


def osm_use(tags):
    uses = ["hike"]
    if tags.get("highway") == "bridleway" or tags.get("horse") in ("yes", "designated"):
        uses.append("horse")
    if tags.get("highway") == "cycleway" or tags.get("bicycle") in ("yes", "designated"):
        uses.append("bike")
    if tags.get("motorcycle") in ("yes", "designated"):
        uses.append("moto")
    return ",".join(uses)


def build_trails():
    usfs = usfs_trails()
    index = Index([line for line, _ in usfs], [r["ref"] for _, r in usfs])
    out, osm_lines, osm_refs = [], [], []
    for tags, line in osm_ways(trail_wanted):
        osm_lines.append(line)
        osm_refs.append(tags.get("ref"))
        for label, piece in split(line, tags.get("ref"), index):
            record = usfs[label][1] if label >= 0 else {}
            out.append((piece, dict(name=tags.get("name") or record.get("name"), ref=tags.get("ref") or record.get("ref"),
                                    use=record.get("use") or osm_use(tags), src="both" if record else "osm")))
    osm_index = Index(osm_lines, osm_refs)
    for line, record in usfs:
        out += [(piece, record) for label, piece in split(line, record["ref"], osm_index)
                if label < 0 and piece.length >= MIN_ADD]
    known = Corridor([line for line, _ in usfs] + osm_lines, 30)
    for p, line in lines(load("blm_trail_public")):
        name = title((p.get("ROUTE_PRMRY_NM") or "").split(": ")[-1])
        name = None if name == "None" else name
        out += [(rest, dict(name=name, src="blm")) for rest in known.outside(line)]
    return [feature(degrees(line), p, 10 if p.get("name") else 11) for line, p in out]


MIN_ADD = 60.0
