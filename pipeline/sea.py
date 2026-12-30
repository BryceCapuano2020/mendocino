import json

import shapely
import shapely.ops
from shapely.geometry import LineString, Point, box

from area import BBOX, RAW


def water_side(line, polygon):
    middle = line.interpolate(0.5, normalized=True)
    after = line.interpolate(min(line.project(middle) + line.length * 0.001, line.length))
    dx, dy = after.x - middle.x, after.y - middle.y
    length = (dx * dx + dy * dy) ** 0.5
    if not length:
        return None
    step = 1e-6
    return polygon.covers(Point(middle.x + dy / length * step, middle.y - dx / length * step))


def sea_from(ways, area):
    lines = [piece for way in ways for piece in shapely.get_parts(way.intersection(area)) if piece.geom_type == "LineString" and piece.length]
    if not lines:
        return shapely.Polygon()
    faces = shapely.ops.polygonize(shapely.union_all([*lines, area.boundary]))
    sea = []
    for face in faces:
        votes = [water_side(line, face) for line in lines if line.interpolate(0.5, normalized=True).distance(face.boundary) < 1e-9]
        if votes.count(True) > votes.count(False):
            sea.append(face)
    return shapely.union_all(sea)


def sea():
    elements = json.loads((RAW / "base/osm_coast.json").read_text())["elements"]
    ways = [LineString([(n["lon"], n["lat"]) for n in e["geometry"]]) for e in elements if len(e.get("geometry", [])) > 1]
    return sea_from(ways, box(*BBOX))
