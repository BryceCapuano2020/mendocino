import re

import shapely
from pyproj import Transformer
from shapely.geometry import box, mapping, shape
from shapely.strtree import STRtree

from area import BBOX, METERS

FORWARD = Transformer.from_crs(4326, METERS, always_xy=True)
BACKWARD = Transformer.from_crs(METERS, 4326, always_xy=True)
AREA = box(*BBOX)
MILE = 1609.344


def meters(geometry):
    return shapely.transform(geometry, FORWARD.transform, interleaved=False)


def degrees(geometry):
    return shapely.transform(geometry, BACKWARD.transform, interleaved=False)


def geom(feature):
    return shape(feature["geometry"])


def clipped(geometry):
    return shapely.make_valid(geometry).intersection(AREA)


def parts(geometry, kind):
    if geometry.geom_type == kind:
        return [] if geometry.is_empty else [geometry]
    return [p for g in getattr(geometry, "geoms", []) for p in parts(g, kind)]


def feature(geometry, properties, minzoom=None):
    out = {"type": "Feature", "geometry": mapping(geometry),
           "properties": {k: v for k, v in properties.items() if v not in (None, "")}}
    if minzoom is not None:
        out["tippecanoe"] = {"minzoom": minzoom}
    return out


def title(text):
    if not text:
        return None
    if text != text.upper():
        return text.strip()
    words = text.strip().lower().split()
    keep = {"cg": "Campground", "th": "Trailhead", "ohv": "OHV", "rd": "Road", "mt": "Mt", "nf": "NF"}
    return " ".join(keep.get(w, re.sub(r"(^|[-/(.])([a-z])", lambda m: m[1] + m[2].upper(), w)) for w in words)


def route_key(ref):
    text = re.sub(r"\b(NF|FR|FS|FSR|FH|CR)\b", lambda m: "FH" if m[1] == "FH" else "", (ref or "").upper())
    return re.sub(r"[^A-Z0-9]", "", text)


class Corridor:
    def __init__(self, lines, width):
        self.lines, self.width = list(lines), width
        self.tree = STRtree(self.lines)

    def around(self, line):
        found = self.tree.query(line, predicate="dwithin", distance=self.width)
        return shapely.union_all([self.lines[i].buffer(self.width, quad_segs=3) for i in found])

    def outside(self, line, shortest=80):
        return [p for p in parts(line.difference(self.around(line)), "LineString") if p.length > shortest]
