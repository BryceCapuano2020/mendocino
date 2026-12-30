import json, sys
from PIL import Image, ImageDraw
from area import HOME
from preview import crop
from usgs import RAW

PEAKS = [p for p in json.loads((HOME / 'places/nature.json').read_text()) if p['kind'] == 'peak'] if (HOME / 'places/nature.json').exists() else []
FEATURES = [(p['name'], p['lon'], p['lat']) for p in PEAKS[:8]]

def sheet(name, eras, features, size=150, out=330):
    img = Image.new('RGB', (out * len(features), (out + 14) * len(eras)), 'white')
    d = ImageDraw.Draw(img)
    for row, era in enumerate(eras):
        for col, (label, lon, lat) in enumerate(features):
            img.paste(crop(era, lon, lat, size, out), (col * out, row * (out + 14) + 14))
            d.text((col * out + 4, row * (out + 14) + 2), f'{era} {label}', fill='black')
    img.save(RAW / f'work/{name}.png')

if __name__ == '__main__':
    sheet(sys.argv[1], sys.argv[2:], FEATURES[:4])
    sheet(sys.argv[1] + 'b', sys.argv[2:], FEATURES[4:])
