import json
from pmtiles.reader import Reader, MmapSource
from usgs import RAW, ROOT

TILES = ROOT / 'web/public/tiles'
TOPOVIEW = 'https://ngmdb.usgs.gov/topoview/'
IA = 'https://archive.org/details/'
LOC = 'https://www.loc.gov/item/'
LOC_SHEETS = [
    ('Official map of the County of Tehama, California', 1878, LOC + '2012592106/'),
    ('Official map of Colusa County, California', 1885, LOC + '2012590107/'),
    ('Official map of Lake County, California', 1892, LOC + '2004629222/'),
]
USFS = 'U.S. Forest Service'
USGS = 'U.S. Geological Survey'

def scans(rows):
    return [dict(name=n, year=y, url=u) for n, y, u in rows]

def topo(era):
    chosen = json.loads((RAW / 'usgs-sheets.json').read_text())[era]
    return [dict(name=s['name'], year=s['year'], url=s['url']) for s in chosen]

ERAS = [
    ('county1885', 1885, 1892, 'Official map of the County of Tehama / Official map of Colusa County / Official map of Lake County',
     'H. B. Shackelford & F. J. Nugent; De Jarnatt & Crane; S. H. Rice', '1:79,200 (Colusa)', LOC + '2012590107/', 340, scans(LOC_SHEETS)),
    ('usfs1915', 1915, 1915, 'California National Forest, California : 1915 / Trinity National Forest, California : 1915', USFS, None,
     IA + 'CAT31437373', 490, scans([('California National Forest, California : 1915', 1915, IA + 'CAT31437373'),
                                     ('Trinity National Forest, California : 1915', 1915, IA + 'CAT31437791')])),
    ('usgs1920', 1920, 1935, 'USGS Topographic Quadrangles, California', USGS, '1:62,500 and 1:125,000', TOPOVIEW, 80, topo('usgs1920')),
    ('usfs1951', 1951, 1951, 'Mendocino National Forest, California, 1951', USFS, None, IA + 'CAT31437457', 350,
     scans([('Mendocino National Forest, California, 1951', 1951, IA + 'CAT31437457')])),
    ('usgs1951', 1952, 1961, 'USGS Topographic Quadrangles, California, 15 Minute Series', USGS, '1:62,500', TOPOVIEW, 30, topo('usgs1951')),
    ('usgs1981', 1981, 1994, 'USGS Topographic Maps, California, 30 x 60 Minute Series', USGS, '1:100,000', TOPOVIEW, 40, topo('usgs1981')),
]

out = []
for key, year, until, title, maker, scale, url, error, sheets in ERAS:
    source, path = TILES / f'old-{key}.pmtiles', TILES / f'old-{year}.pmtiles'
    if source.exists():
        source.replace(path)
    with open(path, 'rb') as f:
        h = Reader(MmapSource(f)).header()
    out.append(dict(id=f'old-{year}', file=f'tiles/old-{year}.pmtiles', year=year, yearTo=until, title=title, maker=maker,
                    scale=scale, url=url, rights='public-domain',
                    bounds=[h[k] / 1e7 for k in ('min_lon_e7', 'min_lat_e7', 'max_lon_e7', 'max_lat_e7')],
                    minzoom=h['min_zoom'], maxzoom=h['max_zoom'], errorMeters=error, sheets=sheets))
    preview = RAW / f'preview-{key}.png'
    if preview.exists():
        preview.replace(RAW / f'preview-old-{year}.png')
(ROOT / 'data/oldmaps.json').write_text(json.dumps(out, indent=1) + '\n')
for e in out:
    print(e['id'], e['year'], e['yearTo'], round((TILES / f"old-{e['year']}.pmtiles").stat().st_size / 1e6, 1), e['errorMeters'], len(e['sheets']), e['bounds'])
