import json, re, sys, urllib.request, subprocess, pathlib
from concurrent.futures import ThreadPoolExecutor

ROOT = pathlib.Path(__file__).resolve().parents[2]
RAW = ROOT / 'raw/oldmaps'
BOX = (-123.40, 38.90, -122.35, 40.32)
API = ('https://tnmaccess.nationalmap.gov/api/v1/products?datasets=Historical%20Topographic%20Maps'
       f'&bbox={BOX[0]},{BOX[1]},{BOX[2]},{BOX[3]}&max=1000')
ERAS = {
    'usgs1920': dict(scales=(62500, 125000), years=(1914, 1936), near=1920),
    'usgs1951': dict(scales=(62500,), years=(1938, 1962), near=1951),
    'usgs1981': dict(scales=(100000,), years=(1970, 1995), near=1981),
}

def catalog():
    path = RAW / 'tnm.json'
    if not path.exists():
        urllib.request.urlretrieve(API, path)
    for item in json.loads(path.read_text())['items']:
        m = re.search(r'1:(\d+)-scale Quadrangle for (.*), CA (\d{4})', item['title'])
        url = item['urls'].get('GeoTIFF')
        if m and url:
            b = item['boundingBox']
            yield dict(scale=int(m[1]), name=m[2], year=int(m[3]), url=url,
                       box=(b['minX'], b['minY'], b['maxX'], b['maxY']), size=item['sizeInBytes'])

def overlaps(a, b):
    return min(a[2], b[2]) - max(a[0], b[0]) > 0.02 and min(a[3], b[3]) - max(a[1], b[1]) > 0.02

def select():
    sheets = list(catalog())
    out = {}
    for era, rule in ERAS.items():
        best = {}
        for s in sheets:
            if s['scale'] not in rule['scales'] or not rule['years'][0] <= s['year'] <= rule['years'][1]:
                continue
            if not overlaps(s['box'], BOX):
                continue
            rank = (s['scale'], abs(s['year'] - rule['near']), -s['size'])
            if s['box'] not in best or rank < best[s['box']][0]:
                best[s['box']] = (rank, s)
        out[era] = sorted((v[1] for v in best.values()), key=lambda s: (-s['box'][3], s['box'][0]))
    return out

def fetch(url):
    dest = RAW / 'src' / url.rsplit('/', 1)[1]
    if not dest.exists():
        subprocess.run(['curl', '-sfL', '--retry', '3', '-o', str(dest) + '.part', url], check=True)
        pathlib.Path(str(dest) + '.part').rename(dest)
    return dest

if __name__ == '__main__':
    chosen = select()
    (RAW / 'usgs-sheets.json').write_text(json.dumps(chosen, indent=1))
    for era, sheets in chosen.items():
        print(era, len(sheets), [f"{s['name']} {s['year']} {s['scale']}" for s in sheets])
    with ThreadPoolExecutor(4) as pool:
        list(pool.map(fetch, sorted({s['url'] for v in chosen.values() for s in v})))
    print('done')
