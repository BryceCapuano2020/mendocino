import json, urllib.parse, urllib.request
import numpy as np
from concurrent.futures import ThreadPoolExecutor
from area import CENTER
from usgs import RAW, BOX

URL = 'https://gis.blm.gov/arcgis/rest/services/Cadastral/BLM_Natl_PLSS_CadNSDI/MapServer/2/query'

def page(offset):
    q = urllib.parse.urlencode(dict(where='1=1', geometry=f'{BOX[0]-.1},{BOX[1]-.1},{BOX[2]+.3},{BOX[3]+.1}',
        geometryType='esriGeometryEnvelope', inSR=4326, outSR=4326, f='geojson', resultOffset=offset,
        resultRecordCount=1000, outFields='FRSTDIVNO', geometryPrecision=6, orderByFields='OBJECTID'))
    return json.load(urllib.request.urlopen(f'{URL}?{q}', timeout=300))['features']

def fetch():
    path = RAW / 'sections.json'
    if not path.exists():
        feats, offset = [], 0
        with ThreadPoolExecutor(4) as pool:
            while True:
                pages = list(pool.map(page, range(offset, offset + 4000, 1000)))
                feats += [f for p in pages for f in p]
                offset += 4000
                if any(len(p) < 1000 for p in pages):
                    break
        path.write_text(json.dumps(feats))
    return json.loads(path.read_text())

EAST_METRES = 111320 * np.cos(np.radians(CENTER[1]))

def runs(ring, bend=np.radians(7)):
    pts = np.array(ring)[:, :2] * (EAST_METRES, 111000)
    start, heading = 0, None
    for i in range(1, len(pts)):
        step = pts[i] - pts[i - 1]
        if np.hypot(*step) < 1:
            continue
        angle = np.arctan2(step[1], step[0])
        if heading is None:
            heading = angle
        elif abs(np.angle(np.exp(1j * (angle - heading)))) > bend:
            yield ring[start], ring[i - 1]
            start, heading = i - 1, angle
    yield ring[start], ring[-1]

def edges(longest=1900, shortest=600):
    out = {}
    for f in fetch():
        g = f.get('geometry')
        if not g:
            continue
        for poly in ([g['coordinates']] if g['type'] == 'Polygon' else g['coordinates']):
            for a, b in runs(poly[0]):
                if shortest <= np.hypot((b[0] - a[0]) * EAST_METRES, (b[1] - a[1]) * 111000) <= longest:
                    a2, b2 = sorted([tuple(a[:2]), tuple(b[:2])])
                    out[(round(a2[0], 3), round(a2[1], 3), round(b2[0], 3), round(b2[1], 3))] = (a2, b2)
    return np.array(list(out.values()))

if __name__ == '__main__':
    print(len(fetch()), len(edges()))
