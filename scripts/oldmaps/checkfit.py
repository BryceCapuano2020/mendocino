import json, sys
import numpy as np
from PIL import Image, ImageDraw
import georef, sections, sheet
from usgs import RAW

Image.MAX_IMAGE_PIXELS = None

def show(name, size=300, out=600):
    forward = sheet.load(name)[0]
    edges = sections.edges()
    a, b = forward(georef.metres(edges[:, 0])), forward(georef.metres(edges[:, 1]))
    im = Image.open(RAW / f'work/{name}.png').convert('RGB')
    mids = (a + b) / 2
    inside = (mids > 150).all(1) & (mids[:, 0] < im.width - 150) & (mids[:, 1] < im.height - 150)
    xy = mids[inside]
    lo, hi = np.percentile(xy, 8, 0), np.percentile(xy, 92, 0)
    page = Image.new('RGB', (out * 4, out * 2), 'white')
    for i in range(8):
        target = lo + (hi - lo) * ((i % 4) / 3 * .8 + .1, (i // 4) * .6 + .2)
        x0, y0 = (xy[np.hypot(*(xy - target).T).argmin()] - size / 2).astype(int)
        part = im.crop((x0, y0, x0 + size, y0 + size))
        layer = part.copy()
        d = ImageDraw.Draw(layer)
        near = (np.abs(a - (x0 + size / 2, y0 + size / 2)) < size).all(1)
        for p, q in zip(a[near], b[near]):
            d.line((p[0] - x0, p[1] - y0, q[0] - x0, q[1] - y0), fill=(0, 140, 255), width=1)
        page.paste(Image.blend(part, layer, .7).resize((out, out), Image.LANCZOS), (i % 4 * out, i // 4 * out))
    page.save(RAW / 'work/peek.png')

if __name__ == '__main__':
    show(sys.argv[1], *map(int, sys.argv[2:]))
