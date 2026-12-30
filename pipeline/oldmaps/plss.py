import json, math, urllib.parse, urllib.request
from area import CENTER
from usgs import RAW, BOX, SCANS

URL = 'https://gis.blm.gov/arcgis/rest/services/Cadastral/BLM_Natl_PLSS_CadNSDI/MapServer/1/query'

def townships():
    path = RAW / 'plss.json'
    if not path.exists():
        feats, offset = [], 0
        while True:
            q = urllib.parse.urlencode(dict(where='1=1', geometry=f'{BOX[0]-.4},{BOX[1]-.4},{BOX[2]+.6},{BOX[3]+.3}',
                geometryType='esriGeometryEnvelope', inSR=4326, outSR=4326, f='geojson', resultOffset=offset,
                outFields='TWNSHPNO,TWNSHPDIR,RANGENO,RANGEDIR,PRINMERCD,TWNSHPLAB'))
            page = json.load(urllib.request.urlopen(f'{URL}?{q}', timeout=180))['features']
            feats += page
            offset += len(page)
            if not page or len(page) < 100:
                break
        path.write_text(json.dumps(feats))
    return json.loads(path.read_text())

NARROW = math.cos(math.radians(CENTER[1]))

def rings(g):
    return [g['coordinates'][0]] if g['type'] == 'Polygon' else [p[0] for p in g['coordinates']]

def corners():
    out = {}
    for f in townships():
        p = f['properties']
        if p['PRINMERCD'] != SCANS['meridian']:
            continue
        t = int(p['TWNSHPNO']) * (1 if p['TWNSHPDIR'] == 'N' else -1)
        r = int(p['RANGENO']) * (1 if p['RANGEDIR'] == 'E' else -1)
        pts = [pt for ring in rings(f['geometry']) for pt in ring]
        lons, lats = [q[0] for q in pts], [q[1] for q in pts]
        for name, sx, sy in (('nw', -1, 1), ('ne', 1, 1), ('sw', -1, -1), ('se', 1, -1)):
            best = max(pts, key=lambda q: sx * q[0] * NARROW + sy * q[1])
            out.setdefault((t, r), {})[name] = best
    return out

def corner(table, t, r):
    around = ((t, -r, 'nw'), (t, -r - 1, 'ne'), (t + 1, -r, 'sw'), (t + 1, -r - 1, 'se'))
    found = [table[t2, r2][k] for t2, r2, k in around if (t2, r2) in table]
    lon, lat = (sorted(p[i] for p in found) for i in (0, 1))
    mid = len(found) // 2
    return (lon[mid] + lon[~mid]) / 2, (lat[mid] + lat[~mid]) / 2, len(found), max(lon[-1] - lon[0], lat[-1] - lat[0])


if __name__ == '__main__':
    c = corners()
    print(len(c), sorted(c)[:5])
