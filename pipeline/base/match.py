import numpy
import shapely
from shapely.geometry import LineString
from shapely.strtree import STRtree

from geo import route_key

STEP = 20.0
NEAR = 30.0
NEAR_SAME_REF = 90.0
MAX_ANGLE = 35.0
MIN_RUN = 60.0


def pieces(line):
    dense = shapely.get_coordinates(shapely.segmentize(line, STEP))
    start, end = dense[:-1], dense[1:]
    delta = end - start
    keep = numpy.hypot(delta[:, 0], delta[:, 1]) > 0
    return start[keep], end[keep]


class Index:
    def __init__(self, lines, refs):
        starts, ends, owners = [numpy.empty((0, 2))], [numpy.empty((0, 2))], [numpy.empty(0, int)]
        for owner, line in enumerate(lines):
            start, end = pieces(line)
            starts.append(start)
            ends.append(end)
            owners.append(numpy.full(len(start), owner))
        start, end = numpy.concatenate(starts), numpy.concatenate(ends)
        self.owners = numpy.concatenate(owners)
        self.angles = bearing(start, end)
        self.geometries = shapely.linestrings(numpy.stack([start, end], axis=1))
        self.tree = STRtree(self.geometries)
        self.keys = [{route_key(part) for part in (ref or "").split(";")} - {""} for ref in refs]

    def nearest(self, start, end, refs):
        middles = shapely.points((start + end) / 2)
        angles = bearing(start, end)
        keys = {route_key(part) for part in (refs or "").split(";")} - {""}
        query, hit = self.tree.query(middles, predicate="dwithin", distance=NEAR_SAME_REF if keys else NEAR)
        best = numpy.full(len(start), -1)
        if not len(query):
            return best
        distance = shapely.distance(middles[query], self.geometries[hit])
        turn = numpy.abs((angles[query] - self.angles[hit] + 90) % 180 - 90)
        same = numpy.array([bool(keys & self.keys[o]) for o in self.owners[hit]])
        valid = (turn <= MAX_ANGLE) & ((distance <= NEAR) | same)
        score = numpy.where(same, distance / 4, distance)
        order = numpy.lexsort((score[valid], query[valid]))
        q, h = query[valid][order], hit[valid][order]
        first = numpy.unique(q, return_index=True)[1]
        best[q[first]] = self.owners[h[first]]
        return best


def bearing(start, end):
    return numpy.degrees(numpy.arctan2(end[:, 1] - start[:, 1], end[:, 0] - start[:, 0]))


def runs(start, end, labels):
    lengths = numpy.hypot(*(end - start).T)
    groups = []
    for i, label in enumerate(labels):
        if groups and groups[-1][0] == label:
            groups[-1][2] = i + 1
            groups[-1][3] += lengths[i]
        else:
            groups.append([label, i, i + 1, lengths[i]])
    while len(groups) > 1:
        index = min(range(len(groups)), key=lambda i: groups[i][3])
        if groups[index][3] >= MIN_RUN:
            break
        neighbors = [i for i in (index - 1, index + 1) if 0 <= i < len(groups)]
        target = max(neighbors, key=lambda i: groups[i][3])
        groups[target][1] = min(groups[target][1], groups[index][1])
        groups[target][2] = max(groups[target][2], groups[index][2])
        groups[target][3] += groups[index][3]
        del groups[index]
        merged = []
        for group in groups:
            if merged and merged[-1][0] == group[0]:
                merged[-1][2] = group[2]
                merged[-1][3] += group[3]
            else:
                merged.append(group)
        groups = merged
    for label, first, last, _ in groups:
        coordinates = numpy.vstack([start[first:last], end[last - 1:last]])
        yield int(label), LineString(coordinates)


def split(line, ref, index):
    start, end = pieces(line)
    if not len(start):
        return []
    return list(runs(start, end, index.nearest(start, end, ref)))
