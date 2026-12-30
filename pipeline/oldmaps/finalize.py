import json
from pmtiles.reader import Reader, MmapSource
from usgs import OUT, RAW, SCANS

chosen = json.loads((RAW / 'usgs-sheets.json').read_text())
out = []
for era in SCANS['eras']:
    path = OUT / f"old-{era['year']}.pmtiles"
    if not path.exists():
        continue
    with open(path, 'rb') as f:
        h = Reader(MmapSource(f)).header()
    sheets = era.get('sheets') or [dict(name=s['name'], year=s['year'], url=s['url']) for s in chosen[str(era['year'])]]
    out.append(dict(id=path.stem, year=era['year'], yearTo=era.get('yearTo') or max(s['year'] for s in sheets), title=era['title'],
                    maker=era['maker'], scale=era['scale'], url=era['url'], rights='public-domain',
                    bounds=[h[k] / 1e7 for k in ('min_lon_e7', 'min_lat_e7', 'max_lon_e7', 'max_lat_e7')],
                    minzoom=h['min_zoom'], maxzoom=h['max_zoom'], errorMeters=era['errorMeters'], sheets=sheets))
    print(path.stem, era['year'], len(sheets), round(path.stat().st_size / 1e6, 1))
(OUT / 'oldmaps.json').write_text(json.dumps(out, indent=1) + '\n')
