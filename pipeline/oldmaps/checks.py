import json, sys
import numpy as np
import georef, sheet
from area import CENTER

def measure(name):
    d = georef.load(name)
    model = sheet.load(name)[0]
    ground = np.array([(c[1], c[2]) for c in d['checks']])
    pix = np.array([c[3:5] for c in d['checks']], float)
    step = model(georef.metres([CENTER, (CENTER[0] + .01, CENTER[1])]))
    metres_per_px = 1113.2 * np.cos(np.radians(CENTER[1])) / np.hypot(*(step[1] - step[0]))
    err = np.hypot(*(model(georef.metres(ground)) - pix).T) * metres_per_px
    return dict(n=len(err), rms=int(round(float(np.sqrt((err ** 2).mean())))), median=int(round(float(np.median(err)))),
                max=int(round(float(err.max()))))

if __name__ == '__main__':
    for name in sys.argv[1:]:
        print(name, measure(name))
