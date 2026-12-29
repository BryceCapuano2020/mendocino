import json
import subprocess

import numpy as np
import rasterio
import shapely
from rasterio.features import shapes
from rasterio.transform import from_origin
from rasterio.warp import Resampling, reproject
from scipy.ndimage import gaussian_filter

from common import EAST, NORTH, OUT, RAW, SOUTH, WEST

KINDS = ["conifer", "hardwood", "chaparral", "grass", "barren"]
CLASSES = {42: 0, 41: 1, 43: 1, 52: 2, 71: 3, 81: 3, 31: 4}
MERCATOR = 6378137 * np.pi / 180
SETS = [
    {"cell": 15, "sigma": 2.8, "min_cells": 60, "tolerance": 22, "zooms": (11, 12)},
    {"cell": 90, "sigma": 2.4, "min_cells": 70, "tolerance": 130, "zooms": (9, 10)},
    {"cell": 300, "sigma": 1.6, "min_cells": 30, "tolerance": 360, "zooms": (6, 8)},
]


def to_merc(lon, lat):
    return lon * MERCATOR, np.log(np.tan(np.pi / 4 + np.radians(lat) / 2)) * 6378137


def to_lonlat(p):
    lat = np.degrees(2 * np.arctan(np.exp(p[:, 1] / 6378137)) - np.pi / 2)
    return np.round(np.stack([p[:, 0] / MERCATOR, lat], 1), 5)


def classes(cell):
    west, south = to_merc(WEST, SOUTH)
    east, north = to_merc(EAST, NORTH)
    size = (int((north - south) / cell) + 1, int((east - west) / cell) + 1)
    transform = from_origin(west, north, cell, cell)
    out = np.zeros(size, np.uint8)
    with rasterio.open(RAW / "nlcd2021.tif") as src:
        reproject(rasterio.band(src, 1), out, dst_transform=transform, dst_crs="EPSG:3857",
                  resampling=Resampling.mode if cell > 30 else Resampling.nearest)
    return out, transform


def smoothed_argmax(nlcd, sigma):
    best = np.zeros(nlcd.shape, np.float32)
    label = np.zeros(nlcd.shape, np.uint8)
    covered = np.zeros(nlcd.shape, np.float32)
    for k in range(len(KINDS)):
        mask = np.isin(nlcd, [c for c, v in CLASSES.items() if v == k]).astype(np.float32)
        p = gaussian_filter(mask, sigma)
        covered += p
        win = p > best
        best[win] = p[win]
        label[win] = k + 1
    label[covered < 0.5] = 0
    return label


def features(cfg):
    nlcd, transform = classes(cfg["cell"])
    label = smoothed_argmax(nlcd, cfg["sigma"])
    min_area = cfg["min_cells"] * cfg["cell"] ** 2
    lo, hi = cfg["zooms"]
    for geom, value in shapes(label, mask=label > 0, transform=transform):
        poly = shapely.geometry.shape(geom)
        if poly.area < min_area:
            continue
        holes = [r for r in poly.interiors if shapely.Polygon(r).area >= min_area]
        poly = shapely.Polygon(poly.exterior, holes).simplify(cfg["tolerance"])
        if poly.is_empty:
            continue
        yield {
            "type": "Feature",
            "tippecanoe": {"minzoom": lo, "maxzoom": hi},
            "properties": {"kind": KINDS[int(value) - 1]},
            "geometry": shapely.geometry.mapping(shapely.transform(poly, to_lonlat)),
        }


seq = RAW / "forest.geojsonl"
with open(seq, "w") as fh:
    for cfg in SETS:
        for feature in features(cfg):
            fh.write(json.dumps(feature, separators=(",", ":")) + "\n")
        print("forest cell", cfg["cell"], flush=True)
subprocess.run([
    "tippecanoe", "-f", "-q", "-o", str(OUT / "forest.pmtiles"), "-l", "cover",
    "-Z6", "-z12", "--clip-bounding-box", f"{WEST},{SOUTH},{EAST},{NORTH}",
    "--no-feature-limit", "--no-tile-size-limit", "--no-tiny-polygon-reduction",
    "--detect-shared-borders", "--simplification=4",
    "--attribution", "Land cover: USGS MRLC NLCD 2021", "-P", str(seq),
], check=True)
