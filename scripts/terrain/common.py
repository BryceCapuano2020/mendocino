import io
import math
from pathlib import Path

import numpy as np
from PIL import Image
from pmtiles.tile import Compression, TileType, zxy_to_tileid
from pmtiles.writer import Writer

ROOT = Path(__file__).resolve().parents[2]
RAW = ROOT / "raw" / "terrain"
OUT = ROOT / "web" / "public" / "tiles"
WEST, SOUTH, EAST, NORTH = -123.40, 38.90, -122.35, 40.32
BASE_Z = 13
SNAP_Z = 11


def tile_x(lon, z):
    return (lon + 180) / 360 * 2**z


def tile_y(lat, z):
    r = math.radians(lat)
    return (1 - math.asinh(math.tan(r)) / math.pi) / 2 * 2**z


def tiles_for(z):
    return [
        (x, y)
        for x in range(int(tile_x(WEST, z)), int(tile_x(EAST, z)) + 1)
        for y in range(int(tile_y(NORTH, z)), int(tile_y(SOUTH, z)) + 1)
    ]


def extent():
    xs, ys = zip(*tiles_for(SNAP_Z))
    f = 2 ** (BASE_Z - SNAP_Z)
    return min(xs) * f, min(ys) * f, (max(xs) + 1) * f, (max(ys) + 1) * f


def pixel_lon(px, z):
    return px / (256 * 2**z) * 360 - 180


def pixel_lat(py, z):
    return np.degrees(np.arctan(np.sinh(math.pi * (1 - 2 * py / (256 * 2**z)))))


def raw_tile(z, x, y):
    return RAW / "tiles" / f"{z}-{x}-{y}.png"


def decode(path_or_bytes):
    src = io.BytesIO(path_or_bytes) if isinstance(path_or_bytes, bytes) else path_or_bytes
    rgb = np.asarray(Image.open(src).convert("RGB"), dtype=np.float32)
    return rgb[..., 0] * 256 + rgb[..., 1] + rgb[..., 2] / 256 - 32768


def write_pmtiles(path, tiles, tile_type, name, attribution):
    tiles = sorted(tiles, key=lambda t: zxy_to_tileid(*t[:3]))
    zooms = [t[0] for t in tiles]
    with open(path, "wb") as f:
        w = Writer(f)
        for z, x, y, data in tiles:
            w.write_tile(zxy_to_tileid(z, x, y), data)
        w.finalize(
            {
                "tile_type": tile_type,
                "tile_compression": Compression.NONE,
                "min_zoom": min(zooms),
                "max_zoom": max(zooms),
                "min_lon_e7": int(WEST * 1e7),
                "min_lat_e7": int(SOUTH * 1e7),
                "max_lon_e7": int(EAST * 1e7),
                "max_lat_e7": int(NORTH * 1e7),
                "center_zoom": 9,
                "center_lon_e7": int((WEST + EAST) / 2 * 1e7),
                "center_lat_e7": int((SOUTH + NORTH) / 2 * 1e7),
            },
            {"name": name, "attribution": attribution},
        )


DEM_CREDIT = "Elevation: USGS 3DEP via AWS Terrain Tiles"
