import io, math
import numpy as np
from PIL import Image
from rasterio.warp import transform as warp_points
from pmtiles.writer import Writer
from pmtiles.tile import zxy_to_tileid, TileType, Compression
from area import EAST, NORTH, SOUTH, WEST

BOX = (WEST - .05, SOUTH - .05, EAST + .05, NORTH + .05)
HALF = 20037508.342789244
MINZ, MAXZ = 7, 13

def merc(lon, lat):
    r = HALF / math.pi
    return lon * math.pi / 180 * r, math.log(math.tan(math.pi / 4 + lat * math.pi / 360)) * r

def lonlat(x, y):
    r = HALF / math.pi
    return math.degrees(x / r), math.degrees(2 * math.atan(math.exp(y / r)) - math.pi / 2)

class Grid:
    def __init__(self, box=BOX, z=MAXZ):
        span = 2 * HALF / 2 ** z
        self.z, self.res = z, span / 256
        x0, y0 = merc(box[0], box[1])
        x1, y1 = merc(box[2], box[3])
        self.tx0, self.tx1 = int((x0 + HALF) // span), int((x1 + HALF) // span)
        self.ty0, self.ty1 = int((HALF - y1) // span), int((HALF - y0) // span)
        self.width = (self.tx1 - self.tx0 + 1) * 256
        self.height = (self.ty1 - self.ty0 + 1) * 256
        self.left = self.tx0 * span - HALF
        self.top = HALF - self.ty0 * span
        self.data = np.zeros((self.height, self.width, 4), np.uint8)

    def pixel(self, x, y):
        return (x - self.left) / self.res, (self.top - y) / self.res

    def window(self, lon, lat):
        xs, ys = warp_points('EPSG:4326', 'EPSG:3857', list(lon), list(lat))
        cols, rows = zip(*(self.pixel(x, y) for x, y in zip(xs, ys)))
        c0, c1 = max(0, int(min(cols))), min(self.width, int(math.ceil(max(cols))))
        r0, r1 = max(0, int(min(rows))), min(self.height, int(math.ceil(max(rows))))
        return (c0, r0, c1, r1) if c1 > c0 and r1 > r0 else None

    def paste(self, c0, r0, rgb, mask):
        view = self.data[r0:r0 + mask.shape[0], c0:c0 + mask.shape[1]]
        view[mask, :3] = rgb[mask]
        view[mask, 3] = 255

def shrink(rgba):
    a = rgba.astype(np.float32)
    a[..., :3] *= a[..., 3:] / 255
    h, w = a.shape[0] // 2 * 2, a.shape[1] // 2 * 2
    a = a[:h, :w]
    s = (a[0::2, 0::2] + a[1::2, 0::2] + a[0::2, 1::2] + a[1::2, 1::2]) / 4
    s[..., :3] *= 255 / np.maximum(s[..., 3:], 1e-3)
    return np.clip(s + .5, 0, 255).astype(np.uint8)

def encode(tile, quality):
    b = io.BytesIO()
    im = Image.fromarray(tile)
    if tile[..., 3].min() == 255:
        im = im.convert('RGB')
    im.save(b, 'WEBP', quality=quality, method=4)
    return b.getvalue()

def levels(grid):
    level, tx, ty = grid.data, grid.tx0, grid.ty0
    for z in range(grid.z, MINZ - 1, -1):
        yield z, tx, ty, level
        if z == MINZ:
            return
        padx, pady = tx % 2 * 256, ty % 2 * 256
        h, w = level.shape[0] + pady, level.shape[1] + padx
        full = np.zeros((h + h % 512, w + w % 512, 4), np.uint8)
        full[pady:h, padx:w] = level
        level, tx, ty = shrink(full), tx // 2, ty // 2

def write(grid, path, quality=60):
    tiles = []
    for z, tx, ty, level in levels(grid):
        for row in range(level.shape[0] // 256):
            for col in range(level.shape[1] // 256):
                tile = level[row * 256:row * 256 + 256, col * 256:col * 256 + 256]
                if tile[..., 3].any():
                    tiles.append((zxy_to_tileid(z, tx + col, ty + row), encode(tile, quality)))
    rows, cols = np.nonzero(grid.data[..., 3].any(1))[0], np.nonzero(grid.data[..., 3].any(0))[0]
    w, n = lonlat(grid.left + cols[0] * grid.res, grid.top - rows[0] * grid.res)
    e, s = lonlat(grid.left + (cols[-1] + 1) * grid.res, grid.top - (rows[-1] + 1) * grid.res)
    with open(path, 'wb') as f:
        writer = Writer(f)
        for tile_id, data in sorted(tiles):
            writer.write_tile(tile_id, data)
        writer.finalize(dict(tile_type=TileType.WEBP, tile_compression=Compression.NONE,
                             min_zoom=MINZ, max_zoom=grid.z,
                             min_lon_e7=int(w * 1e7), min_lat_e7=int(s * 1e7),
                             max_lon_e7=int(e * 1e7), max_lat_e7=int(n * 1e7),
                             center_zoom=9, center_lon_e7=int((w + e) / 2 * 1e7),
                             center_lat_e7=int((s + n) / 2 * 1e7)), {})
    return [round(v, 5) for v in (w, s, e, n)]
