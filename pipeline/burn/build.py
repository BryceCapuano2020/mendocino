import io
import json
import math
import re

import numpy
import rasterio
from PIL import Image
from pmtiles.tile import Compression, TileType, zxy_to_tileid
from pmtiles.writer import Writer

from area import CENTER, EAST, NORTH, OUT, RAW, SOUTH, WEST
from firedata import records

WORK = RAW / "burn"
HALF = 20037508.342789244
TOP = 12
COLORS = [0, 0, 0, 158, 178, 132, 242, 205, 96, 226, 124, 44, 128, 22, 22]
ALPHA = bytes([0, 150, 215, 230, 235])
SHOWN = 5000


def read(year):
    with rasterio.open(WORK / f"mtbs-{year}.tif") as source:
        a = source.read(1)
        a[a > 4] = 0
        return a, source.bounds


def write(name, grid, bounds):
    size = 256 * 2 ** TOP
    pixel = 2 * HALF / size
    left, top = round((bounds.left + HALF) / pixel), round((HALF - bounds.top) / pixel)
    tiles = {}
    for z in range(TOP, 6, -1):
        rows, columns = grid.shape
        for ty in range(top // 256, (top + rows) // 256 + 1):
            for tx in range(left // 256, (left + columns) // 256 + 1):
                y0, x0 = ty * 256 - top, tx * 256 - left
                part = grid[max(y0, 0):max(y0 + 256, 0), max(x0, 0):max(x0 + 256, 0)]
                if not part.any():
                    continue
                tile = numpy.zeros((256, 256), numpy.uint8)
                oy, ox = max(-y0, 0), max(-x0, 0)
                tile[oy:oy + part.shape[0], ox:ox + part.shape[1]] = part
                image = Image.fromarray(tile, "P")
                image.putpalette(COLORS)
                buffer = io.BytesIO()
                image.save(buffer, "PNG", transparency=ALPHA, optimize=True)
                tiles[zxy_to_tileid(z, tx, ty)] = buffer.getvalue()
        padded = numpy.pad(grid, ((top % 2, (top + rows) % 2), (left % 2, (left + columns) % 2)))
        blocks = padded.reshape(padded.shape[0] // 2, 2, -1, 2).transpose(0, 2, 1, 3).reshape(padded.shape[0] // 2, -1, 4)
        grid = numpy.sort(blocks, axis=2)[:, :, 2]
        left, top = left // 2, top // 2
    with open(OUT / f"burn-{name}.pmtiles", "wb") as file:
        writer = Writer(file)
        for key in sorted(tiles):
            writer.write_tile(key, tiles[key])
        e7 = lambda v: round(v * 1e7)
        writer.finalize({"tile_type": TileType.PNG, "tile_compression": Compression.NONE, "min_zoom": 7, "max_zoom": TOP,
                         "min_lon_e7": e7(WEST), "min_lat_e7": e7(SOUTH), "max_lon_e7": e7(EAST), "max_lat_e7": e7(NORTH),
                         "center_zoom": 9, "center_lon_e7": e7(CENTER[0]), "center_lat_e7": e7(CENTER[1])}, {"attribution": "MTBS"})


def row_acres(bounds, rows):
    pixel = (bounds.top - bounds.bottom) / rows
    y = bounds.top - (numpy.arange(rows) + 0.5) * pixel
    return (pixel / numpy.cosh(y / 6378137)) ** 2 / 4046.86


def names():
    years = {}
    for fire, _ in records():
        name = re.sub(r"\bMc([a-z])", lambda m: "Mc" + m[1].upper(), (fire["name"] or "").strip().title())
        whole = (fire["complex"] or "").strip().title()
        if (name or whole) and fire["year"]:
            group = years.setdefault(fire["year"], {}).setdefault(whole or name, {})
            group[name] = group.get(name, 0) + (fire["acres"] or 0)
    out = {}
    for year, groups in years.items():
        ranked = sorted(groups.items(), key=lambda i: -sum(i[1].values()))
        most = sum(ranked[0][1].values())
        labels = []
        for whole, parts in ranked[:2]:
            if sum(parts.values()) < most * 0.15:
                continue
            main_part = max(parts, key=parts.get)
            labels.append(whole if main_part in (whole, "") or main_part in whole else f"{whole} ({main_part})")
        out[year] = labels
    return out


def main():
    fires = names()
    years = sorted(int(p.stem[5:]) for p in WORK.glob("mtbs-*.tif"))
    latest, shown = None, []
    for year in years:
        grid, bounds = read(year)
        latest = grid.copy() if latest is None else numpy.where(grid > 0, grid, latest)
        each = row_acres(bounds, len(grid))
        acres = [round(float((grid == level).sum(axis=1) @ each)) for level in range(1, 5)]
        if sum(acres) >= SHOWN:
            write(year, grid, bounds)
            shown.append({"year": year, "names": fires.get(year, []), "acres": acres})
    if shown:
        write("latest", latest, bounds)
    (OUT / "burns.json").write_text(json.dumps(shown))
    for s in shown:
        print(s)


main()
