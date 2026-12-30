import numpy as np

from common import BASE_Z, RAW, decode, extent, raw_tile

x0, y0, x1, y1 = extent()
out = np.lib.format.open_memmap(
    RAW / "mosaic.npy", "w+", np.float32, ((y1 - y0) * 256, (x1 - x0) * 256)
)
for x in range(x0, x1):
    for y in range(y0, y1):
        out[(y - y0) * 256 : (y - y0 + 1) * 256, (x - x0) * 256 : (x - x0 + 1) * 256] = decode(
            raw_tile(BASE_Z, x, y)
        )
out.flush()
print(out.shape, float(out.min()), float(out.max()))
