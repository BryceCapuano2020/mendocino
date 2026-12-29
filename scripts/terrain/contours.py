import json
import subprocess
from multiprocessing import get_context

import contourpy
import numpy as np
import shapely
from scipy.ndimage import gaussian_filter

from common import BASE_Z, DEM_CREDIT, EAST, NORTH, OUT, RAW, SOUTH, WEST, extent, pixel_lat, pixel_lon, tile_x, tile_y

FEET = 3.28084
SETS = {
    "low": {"interval": 200, "factor": 3, "sigma": 1.0, "tolerance": 0.5, "zooms": (10, 11)},
    "high": {"interval": 80, "factor": 1, "sigma": 1.8, "tolerance": 0.7, "zooms": (12, 14)},
}


def window(factor):
    x0, y0, _, _ = extent()
    n = 256 * 2**BASE_Z
    left = int(tile_x(WEST, 0) * n - x0 * 256)
    right = int(tile_x(EAST, 0) * n - x0 * 256) + 1
    top = int(tile_y(NORTH, 0) * n - y0 * 256)
    bottom = int(tile_y(SOUTH, 0) * n - y0 * 256) + 1
    return x0 * 256 + left, y0 * 256 + top, (slice(top, bottom), slice(left, right))


def prepare(name):
    cfg = SETS[name]
    f = cfg["factor"]
    _, _, sl = window(f)
    dem = np.array(np.load(RAW / "mosaic.npy", mmap_mode="r")[sl])
    if f > 1:
        h, w = dem.shape[0] // f * f, dem.shape[1] // f * f
        dem = dem[:h, :w].reshape(h // f, f, w // f, f).mean((1, 3))
    dem = gaussian_filter(dem, cfg["sigma"]) * np.float32(FEET)
    np.save(RAW / f"smooth-{name}.npy", dem)
    interval = cfg["interval"]
    return [int(v) for v in range(int(np.ceil(dem.min() / interval)) * interval, int(dem.max()) + 1, interval) if v > 0]


def trace(job):
    name, ft = job
    cfg = SETS[name]
    f = cfg["factor"]
    left, top, _ = window(f)
    dem = np.load(RAW / f"smooth-{name}.npy", mmap_mode="r")
    lines = contourpy.contour_generator(z=dem, name="serial").lines(ft)
    lines = [shapely.linestrings(l) for l in lines if len(l) > 3]
    out = []
    lo, hi = cfg["zooms"]
    idx = int(ft % (cfg["interval"] * 5) == 0)
    for g in shapely.simplify(np.array(lines, dtype=object), cfg["tolerance"]):
        if shapely.length(g) < 14:
            continue
        p = shapely.get_coordinates(g)
        lon = pixel_lon(left + (p[:, 0] + 0.5) * f, BASE_Z)
        lat = pixel_lat(top + (p[:, 1] + 0.5) * f, BASE_Z)
        out.append(json.dumps({
            "type": "Feature",
            "tippecanoe": {"minzoom": lo, "maxzoom": hi},
            "properties": {"ft": ft, "idx": idx},
            "geometry": {"type": "LineString", "coordinates": np.round(np.stack([lon, lat], 1), 5).tolist()},
        }, separators=(",", ":")))
    return out


if __name__ == "__main__":
    seq = RAW / "contours.geojsonl"
    with get_context("spawn").Pool(3) as pool, open(seq, "w") as fh:
        for name in SETS:
            levels = prepare(name)
            for out in pool.imap(trace, [(name, v) for v in levels]):
                fh.writelines(line + "\n" for line in out)
            print(name, len(levels), "levels", flush=True)
    subprocess.run([
        "tippecanoe", "-f", "-q", "-o", str(OUT / "contours.pmtiles"), "-l", "contour",
        "-Z10", "-z14", "--clip-bounding-box", f"{WEST},{SOUTH},{EAST},{NORTH}",
        "--no-feature-limit", "--no-tile-size-limit", "--simplification=4",
        "--attribution", DEM_CREDIT, "-P", str(seq),
    ], check=True)
