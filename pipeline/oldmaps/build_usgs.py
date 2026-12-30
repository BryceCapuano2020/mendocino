import json
import numpy as np
import rasterio
from rasterio.features import rasterize
from rasterio.transform import Affine
from rasterio.warp import reproject, Resampling, transform as warp_points
import mosaic
from usgs import OUT, RAW, SCANS, fetch

ZOOM = {str(e['year']): e['zoom'] for e in SCANS['eras'] if 'zoom' in e}

def neatline(box, step=64):
    w, s, e, n = box
    t = np.linspace(0, 1, step)
    lon = np.concatenate([w + (e - w) * t, np.full(step, e), e - (e - w) * t, np.full(step, w)])
    lat = np.concatenate([np.full(step, n), n - (n - s) * t, np.full(step, s), s + (n - s) * t])
    return lon, lat

def add(grid, sheet):
    lon, lat = neatline(sheet['box'])
    xs, ys = warp_points('EPSG:4267', 'EPSG:3857', list(lon), list(lat))
    ring = [grid.pixel(x, y) for x, y in zip(xs, ys)]
    cols, rows = zip(*ring)
    c0, c1 = max(0, int(min(cols))), min(grid.width, int(max(cols)) + 2)
    r0, r1 = max(0, int(min(rows))), min(grid.height, int(max(rows)) + 2)
    if c1 <= c0 or r1 <= r0:
        return
    shape = (r1 - r0, c1 - c0)
    local = [(c - c0, r - r0) for c, r in ring]
    mask = rasterize([({'type': 'Polygon', 'coordinates': [local + local[:1]]}, 1)],
                     out_shape=shape, transform=Affine.identity()).astype(bool)
    out = np.zeros((3, *shape), np.uint8)
    target = Affine(grid.res, 0, grid.left + c0 * grid.res, 0, -grid.res, grid.top - r0 * grid.res)
    with rasterio.open(fetch(sheet['url'])) as src:
        reproject(rasterio.band(src, [1, 2, 3]), out, dst_transform=target, dst_crs='EPSG:3857',
                  resampling=Resampling.lanczos, num_threads=2)
    rgb = out.transpose(1, 2, 0)
    grid.paste(c0, r0, rgb, mask & rgb.any(2))

if __name__ == '__main__':
    chosen = json.loads((RAW / 'usgs-sheets.json').read_text())
    for era in chosen:
        if not chosen[era]:
            continue
        grid = mosaic.Grid(z=ZOOM.get(era, mosaic.MAXZ))
        for sheet in sorted(chosen[era], key=lambda s: (-s['scale'], s['year'])):
            add(grid, sheet)
        path = OUT / f'old-{era}.pmtiles'
        bounds = mosaic.write(grid, path)
        np.save(RAW / f'work/{era}.npy', grid.data)
        (RAW / f'work/{era}.json').write_text(json.dumps(dict(bounds=bounds, left=grid.left, top=grid.top, res=grid.res)))
        print(era, bounds, path.stat().st_size / 1e6, flush=True)
