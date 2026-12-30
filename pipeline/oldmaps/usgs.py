import json, re, urllib.request, subprocess, pathlib
from concurrent.futures import ThreadPoolExecutor

import area
from area import HOME, OUT

RAW = area.RAW / 'oldmaps'
BOX = area.BBOX
HERE = pathlib.Path(__file__).resolve().parent
SCANS = json.loads(next(p for p in (HOME / 'scans.json', HERE / 'default-scans.json') if p.exists()).read_text())
API = ('https://tnmaccess.nationalmap.gov/api/v1/products?datasets=Historical%20Topographic%20Maps'
       f'&bbox={BOX[0]},{BOX[1]},{BOX[2]},{BOX[3]}&max=1000')
ERAS = {str(e['year']): e['usgs'] for e in SCANS['eras'] if 'usgs' in e}

def catalog():
    path = RAW / 'tnm.json'
    if not path.exists():
        items = []
        while True:
            with urllib.request.urlopen(f'{API}&offset={len(items)}', timeout=180) as reply:
                page = json.load(reply)
            items += page['items']
            if not page['items'] or len(items) >= page['total']:
                break
        path.write_text(json.dumps({'items': items}))
    for item in json.loads(path.read_text())['items']:
        m = re.search(r'1:(\d+)-scale Quadrangle for (.*), [A-Z]{2} (\d{4})', item['title'])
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
    (RAW / 'src').mkdir(parents=True, exist_ok=True)
    (RAW / 'work').mkdir(exist_ok=True)
    chosen = select()
    (RAW / 'usgs-sheets.json').write_text(json.dumps(chosen, indent=1))
    for era, sheets in chosen.items():
        print(era, len(sheets), [f"{s['name']} {s['year']} {s['scale']}" for s in sheets])
    with ThreadPoolExecutor(4) as pool:
        list(pool.map(fetch, sorted({s['url'] for v in chosen.values() for s in v})))
    print('done')
