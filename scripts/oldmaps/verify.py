import sys
from PIL import Image, ImageDraw
from preview import crop
from usgs import RAW

FEATURES = [
    ('Anthony Peak', -122.964579, 39.846150),
    ('Hull Mountain', -122.936819, 39.521924),
    ('Black Butte', -122.872459, 39.726759),
    ('St John Mountain', -122.693413, 39.434509),
    ('Leech Lake Mountain', -123.084371, 39.923684),
    ('Mount Linn', -122.854321, 40.036417),
    ('Sanhedrin Mountain', -123.064295, 39.496224),
    ('Mount Konocti', -122.765843, 38.974647),
]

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
