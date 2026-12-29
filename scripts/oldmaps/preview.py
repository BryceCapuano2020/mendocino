import io, json, sys, urllib.parse, urllib.request
import numpy as np
from PIL import Image, ImageDraw
import mosaic
from usgs import RAW, BOX

NHD = 'https://hydro.nationalmap.gov/arcgis/rest/services/nhd/MapServer'

def nhd(layer, where):
    path = RAW / f'work/nhd{layer}.json'
    if not path.exists():
        feats, offset = [], 0
        while True:
            q = urllib.parse.urlencode(dict(where=where, geometry=','.join(map(str, BOX)), geometryType='esriGeometryEnvelope',
                inSR=4326, outSR=4326, outFields='gnis_name', f='geojson', resultOffset=offset, maxAllowableOffset=0.0001))
            page = json.load(urllib.request.urlopen(f'{NHD}/{layer}/query?{q}', timeout=180)).get('features', [])
            feats += page
            offset += len(page)
            if len(page) < 1000:
                break
        path.write_text(json.dumps(feats))
    return json.loads(path.read_text())

def lines(geometry):
    c, t = geometry['coordinates'], geometry['type']
    if t == 'LineString':
        return [c]
    if t in ('MultiLineString', 'Polygon'):
        return c
    return [r for p in c for r in p]

def modern():
    return nhd(6, 'streamorder > 4') if False else nhd(6, "gnis_name LIKE '%River%' OR gnis_name LIKE 'Stony Creek' OR gnis_name LIKE 'Grindstone Creek' OR gnis_name LIKE 'Thomes Creek'") + nhd(12, 'areasqkm > 1')

def overlay(img, x0, y0, scale, meta):
    d = ImageDraw.Draw(img)
    for feature in modern():
        for line in lines(feature['geometry']):
            pts = []
            for lon, lat, *_ in line:
                x, y = mosaic.merc(lon, lat)
                pts.append((((x - meta['left']) / meta['res'] - x0) * scale, ((meta['top'] - y) / meta['res'] - y0) * scale))
            d.line(pts, fill=(255, 0, 200), width=1)

def composite(data):
    bg = np.full((*data.shape[:2], 3), 128, np.uint8)
    m = data[..., 3] > 0
    bg[m] = data[..., :3][m]
    return Image.fromarray(bg)

def preview(era, width=1400):
    data = np.load(RAW / f'work/{era}.npy', mmap_mode='r')
    meta = json.loads((RAW / f'work/{era}.json').read_text())
    k = data.shape[1] // width
    img = composite(np.asarray(data[::k, ::k]))
    overlay(img, 0, 0, 1 / k, meta)
    img.save(RAW / f'preview-{era}.png')

def crop(era, lon, lat, size=200, out=400):
    data = np.load(RAW / f'work/{era}.npy', mmap_mode='r')
    meta = json.loads((RAW / f'work/{era}.json').read_text())
    x, y = mosaic.merc(lon, lat)
    x0, y0 = int((x - meta['left']) / meta['res']) - size // 2, int((meta['top'] - y) / meta['res']) - size // 2
    part = np.zeros((size, size, 4), np.uint8)
    sub = data[max(y0, 0):max(y0 + size, 0), max(x0, 0):max(x0 + size, 0)]
    part[max(-y0, 0):max(-y0, 0) + sub.shape[0], max(-x0, 0):max(-x0, 0) + sub.shape[1]] = sub
    img = composite(part).resize((out, out), Image.LANCZOS)
    overlay(img, x0, y0, out / size, meta)
    d = ImageDraw.Draw(img)
    c, k = out / 2, out / size
    for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        d.line((c + dx * 8, c + dy * 8, c + dx * 22, c + dy * 22), fill=(255, 0, 0), width=2)
    bar = 500 / (meta['res'] * 0.77) * k
    d.line((10, out - 10, 10 + bar, out - 10), fill=(0, 0, 0), width=3)
    d.text((10, out - 24), '500 m', fill=(0, 0, 0))
    return img

if __name__ == '__main__':
    for era in sys.argv[1:]:
        preview(era)
