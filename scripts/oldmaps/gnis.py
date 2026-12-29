import json, sys, urllib.parse, urllib.request
from usgs import BOX

URL = 'https://carto.nationalmap.gov/arcgis/rest/services/geonames/MapServer'

def find(name, layer=5):
    q = urllib.parse.urlencode(dict(where=f"gaz_name='{name}'", geometry=','.join(map(str, BOX)),
        geometryType='esriGeometryEnvelope', inSR=4326, outSR=4326, outFields='gaz_name', f='geojson'))
    feats = json.load(urllib.request.urlopen(f'{URL}/{layer}/query?{q}', timeout=60))['features']
    return [f['geometry']['coordinates'] for f in feats]

if __name__ == '__main__':
    for n in sys.argv[1:]:
        print(n, find(n))
