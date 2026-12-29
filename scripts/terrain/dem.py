import io

from PIL import Image
from pmtiles.tile import TileType

from common import DEM_CREDIT, OUT, raw_tile, tiles_for, write_pmtiles


def encode(z, x, y):
    b = io.BytesIO()
    Image.open(raw_tile(z, x, y)).convert("RGB").save(b, "WEBP", lossless=True, method=4)
    return z, x, y, b.getvalue()


tiles = [encode(z, x, y) for z in range(6, 12) for x, y in tiles_for(z)]
write_pmtiles(OUT / "dem.pmtiles", tiles, TileType.WEBP, "dem", DEM_CREDIT)
