import json, sys
import numpy as np
import georef, plss, sections, sheet

def initial(name, d):
    if d.get('corners', True):
        points = georef.townships_on(name, np.array(d['seed']), 2, d['reach'], d['arm'], d['cutoff'], d['floor'], d['limit'], d.get('grid', d['area']))
    else:
        points = [dict(lon=s[0], lat=s[1], x=s[2], y=s[3]) for s in d['seed']]
    return georef.fit(points, d.get('start_order', 2))[0]

def run(name):
    d = georef.load(name)
    edges = sections.edges()
    poly, _ = georef.lines_on(name, initial(name, d), d.get('order', 3), d['cutoff'], d.get('reaches', [22, 18, 12, 8, 6]),
                              d.get('line_floor', .35), d.get('grid', d['area']), edges)
    dark = georef.darkness(name, d['cutoff'])
    from PIL import Image, ImageDraw
    mask = Image.new('1', (dark.shape[1], dark.shape[0]))
    ImageDraw.Draw(mask).polygon([tuple(p) for p in d.get('grid', d['area'])], fill=1)
    model, stats = sheet.bend(name, dark, poly, np.asarray(mask), edges, d.get('node', 350), d.get('stiffness', 3),
                              d.get('bend_reaches', [16, 14, 10, 8, 6, 5]), d.get('line_floor', .35))
    model.save(name, stats)


if __name__ == '__main__':
    for name in sys.argv[1:]:
        run(name)
