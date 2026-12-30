import io
import math
from multiprocessing import get_context

import numpy as np
from PIL import Image
from pmtiles.tile import TileType
from scipy.ndimage import gaussian_filter

from common import (BASE_Z, DEM_CREDIT, EAST, NORTH, OUT, RAW, SOUTH, WEST, extent,
                    pixel_lat, tile_x, tile_y, write_pmtiles)

COLOR = (104, 72, 42)
MAX_ALPHA = 0.66
ALTITUDE = math.radians(45)
LIGHTS = ((315, 0.55), (270, 0.2), (360, 0.2), (225, 0.05))
EXAGGERATION = {13: 1.25, 12: 1.3, 11: 1.45, 10: 1.7, 9: 2.1, 8: 2.6, 7: 3.2, 6: 3.8}
SMOOTHING = {13: 1.6, 12: 1.1}


def block_mean(a, f):
    h, w = a.shape[0] // f * f, a.shape[1] // f * f
    return a[:h, :w].reshape(h // f, f, w // f, f).mean((1, 3))


def alpha_for(dem, z, ox, oy):
    dem = gaussian_filter(dem, SMOOTHING.get(z, 0.8))
    h, w = dem.shape
    lat = pixel_lat(oy + np.arange(h) + 0.5, z)
    ground = (40075016.686 / (256 * 2**z) * np.cos(np.radians(lat))).astype(np.float32)[:, None]
    gy, gx = np.gradient(dem)
    gx *= EXAGGERATION[z] / ground
    gy *= EXAGGERATION[z] / ground
    del dem
    norm = np.sqrt(gx * gx + gy * gy + 1)
    flat = math.sin(ALTITUDE)
    shade = np.zeros((h, w), np.float32)
    for azimuth, weight in LIGHTS:
        a = math.radians(azimuth)
        lx = math.sin(a) * math.cos(ALTITUDE)
        ly = -math.cos(a) * math.cos(ALTITUDE)
        lit = np.clip((-gx * lx - gy * ly + flat) / norm, 0, 1)
        shade += weight * lit
    dark = np.clip((flat - shade) / flat, 0, 1)
    slope = 1 - 1 / norm
    alpha = np.clip(dark**0.9 * 0.82 + slope * 0.22, 0, 1) * MAX_ALPHA
    return (alpha * 255).astype(np.float32)


def alpha_strips(mosaic, f, z, ox, oy, step=1536, pad=16):
    rows = mosaic.shape[0] // f
    out = np.empty((rows, mosaic.shape[1] // f), np.float32)
    for top in range(0, rows, step):
        a, b = max(top - pad, 0), min(top + step + pad, rows)
        dem = mosaic[a * f : b * f]
        dem = np.array(dem) if f == 1 else block_mean(dem, f)
        out[top : top + step] = alpha_for(dem, z, ox, oy + a)[top - a : top - a + step]
    return out


def feather(alpha, z, ox, oy):
    h, w = alpha.shape
    n = 256 * 2**z
    edge = (tile_x(WEST, 0) * n, tile_y(NORTH, 0) * n, tile_x(EAST, 0) * n, tile_y(SOUTH, 0) * n)
    ramp = 0.05 * n / 360
    px = ox + np.arange(w) + 0.5
    py = oy + np.arange(h) + 0.5
    fx = np.clip(1 + np.minimum(px - edge[0], edge[2] - px) / ramp, 0, 1).astype(np.float32)
    fy = np.clip(1 + np.minimum(py - edge[1], edge[3] - py) / ramp, 0, 1).astype(np.float32)
    alpha *= fx[None, :]
    alpha *= fy[:, None]
    return alpha


def encode(job):
    z, x, y, a = job
    rgba = np.empty((256, 256, 4), np.uint8)
    rgba[..., :3] = COLOR
    rgba[..., 3] = a
    b = io.BytesIO()
    Image.fromarray(rgba).save(b, "WEBP", quality=72, alpha_quality=72, method=4)
    return z, x, y, b.getvalue()


def jobs(mosaic, z):
    f = 2 ** (BASE_Z - z)
    x0, y0, _, _ = extent()
    ox, oy = x0 * 256 // f, y0 * 256 // f
    alpha = feather(alpha_strips(mosaic, f, z, ox, oy), z, ox, oy)
    alpha = np.rint(alpha).astype(np.uint8)
    h, w = alpha.shape
    for tx in range(ox // 256, (ox + w - 1) // 256 + 1):
        for ty in range(oy // 256, (oy + h - 1) // 256 + 1):
            canvas = np.zeros((256, 256), np.uint8)
            left, top = tx * 256 - ox, ty * 256 - oy
            src = alpha[max(top, 0) : top + 256, max(left, 0) : left + 256]
            canvas[max(-top, 0) : max(-top, 0) + src.shape[0],
                   max(-left, 0) : max(-left, 0) + src.shape[1]] = src
            if canvas.any():
                yield z, tx, ty, canvas


if __name__ == "__main__":
    mosaic = np.load(RAW / "mosaic.npy", mmap_mode="r")
    tiles = []
    with get_context("spawn").Pool(2) as pool:
        for z in range(BASE_Z, 5, -1):
            tiles += pool.map(encode, list(jobs(mosaic, z)), chunksize=8)
            print("relief zoom", z, len(tiles), flush=True)
    write_pmtiles(OUT / "relief.pmtiles", tiles, TileType.WEBP, "relief", DEM_CREDIT)
