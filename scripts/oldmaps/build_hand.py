import json, sys
import numpy as np
from PIL import Image, ImageDraw
import mosaic, sheet, georef
from usgs import RAW, ROOT

Image.MAX_IMAGE_PIXELS = None

def add(grid, name):
    model = sheet.load(name)[0]
    d = georef.load(name)
    im = Image.open(RAW / f'work/{name}.png').convert('RGB')
    mask = Image.new('L', im.size)
    for ring in [d['area']]:
        ImageDraw.Draw(mask).polygon([tuple(p) for p in ring], fill=255)
    for ring in d.get('holes', []):
        ImageDraw.Draw(mask).polygon([tuple(p) for p in ring], fill=0)
    mpp = np.hypot(*(model(georef.metres([(-122.9, 39.6)])) - model(georef.metres([(-122.89, 39.6)])))[0])
    mpp = 1113.2 / mpp
    factor = max(1, int(grid.res / mpp))
    small = im.reduce(factor) if factor > 1 else im
    a = np.asarray(small).astype(np.float32)
    m = np.asarray(mask)
    step = 512
    for r0 in range(0, grid.height, step):
        rows = np.arange(r0, min(r0 + step, grid.height))
        x = grid.left + (np.arange(grid.width) + .5) * grid.res
        y = grid.top - (rows + .5) * grid.res
        world = np.stack(np.meshgrid(x, y), -1).reshape(-1, 2)
        pix = model(world)
        inside = (pix >= 1).all(1) & (pix[:, 0] < im.width - 2) & (pix[:, 1] < im.height - 2)
        idx = np.nonzero(inside)[0]
        p = pix[idx].astype(int)
        idx = idx[m[p[:, 1], p[:, 0]] > 0]
        if not len(idx):
            continue
        q = np.clip((pix[idx] + .5) / factor - .5, 0, np.array([a.shape[1], a.shape[0]]) - 1.001)
        i = q.astype(int)
        f = (q - i).astype(np.float32)
        top = a[i[:, 1], i[:, 0]] * (1 - f[:, :1]) + a[i[:, 1], i[:, 0] + 1] * f[:, :1]
        bottom = a[i[:, 1] + 1, i[:, 0]] * (1 - f[:, :1]) + a[i[:, 1] + 1, i[:, 0] + 1] * f[:, :1]
        values = top * (1 - f[:, 1:]) + bottom * f[:, 1:]
        view = grid.data[rows[0]:rows[-1] + 1].reshape(-1, 4)
        view[idx, :3] = np.clip(values + .5, 0, 255)
        view[idx, 3] = 255
    return mpp

ERAS = {'usfs1951': ['f1951'], 'usfs1915': ['t1915', 'f1915'], 'county1885': ['tehama1878', 'colusa1885s', 'lake1892n', 'lake1892s']}

if __name__ == '__main__':
    for era in sys.argv[1:]:
        grid = mosaic.Grid()
        for name in ERAS[era]:
            print(name, 'm per px', add(grid, name), flush=True)
        path = ROOT / f'web/public/tiles/old-{era}.pmtiles'
        bounds = mosaic.write(grid, path)
        np.save(RAW / f'work/{era}.npy', grid.data)
        (RAW / f'work/{era}.json').write_text(json.dumps(dict(bounds=bounds, left=grid.left, top=grid.top, res=grid.res)))
        print(era, bounds, path.stat().st_size / 1e6, flush=True)
