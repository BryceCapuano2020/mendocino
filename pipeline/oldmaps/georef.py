import json, sys
import numpy as np
from PIL import Image, ImageFilter
import mosaic, plss
from area import HOME
from usgs import RAW, SCANS

Image.MAX_IMAGE_PIXELS = None
CONTROL = HOME / 'scans'

def load(name):
    return json.loads((CONTROL / f'{name}.json').read_text())

def design(xy, order, centre, scale):
    u = (xy - centre) / scale
    return np.stack([u[:, 0] ** i * u[:, 1] ** (n - i) for n in range(order + 1) for i in range(n + 1)], 1)

class Poly:
    def __init__(self, src, dst, order):
        self.order, self.centre = order, src.mean(0)
        self.scale = np.abs(src - self.centre).max() or 1
        self.coef = np.linalg.lstsq(design(src, order, self.centre, self.scale), dst, rcond=None)[0]

    def __call__(self, src):
        return design(src, self.order, self.centre, self.scale) @ self.coef

def metres(lonlat):
    return np.array([mosaic.merc(*p) for p in lonlat])

def darkness(name, cutoff):
    a = np.asarray(Image.open(RAW / f'work/{name}.png').convert('RGB'))[..., 0]
    if cutoff == 'local':
        base = np.asarray(Image.fromarray(a).filter(ImageFilter.BoxBlur(12)), np.int16)
        ink = np.clip((base - a - 18) * 6, 0, 255).astype(np.uint8)
    else:
        ink = np.clip((cutoff - a.astype(np.int16)) * 4, 0, 255).astype(np.uint8)
    return np.asarray(Image.fromarray(ink).filter(ImageFilter.MaxFilter(3)), np.float32) / 255

def line(win, reach, arm, slopes=np.linspace(-.035, .035, 15)):
    along = np.arange(-arm, arm + 1)
    mid = win.shape[0] // 2
    rows = mid + np.arange(-reach, reach + 1)[:, None] + np.round(slopes[:, None] * along).astype(int)[:, None, :]
    profile = win[rows, win.shape[1] // 2 + along].mean(2)
    k, i = np.unravel_index(profile.argmax(), profile.shape)
    return i - reach, slopes[k], profile[k, i]

def cross(dark, x, y, reach, arm):
    x, y = int(round(x)), int(round(y))
    pad = max(reach + int(arm * .04) + 2, arm)
    if not (pad <= x < dark.shape[1] - pad and pad <= y < dark.shape[0] - pad):
        return None
    win = dark[y - pad:y + pad + 1, x - pad:x + pad + 1]
    dy, _, sh = line(win, reach, arm)
    dx, _, sv = line(win.T, reach, arm)
    return x + dx, y + dy, min(sh, sv)

def townships_on(name, seed, order, reach, arm, cutoff, floor, limit, area):
    dark = darkness(name, cutoff)
    table = plss.corners()
    ids, ground = [], []
    for t in range(*SCANS['townships']):
        for r in range(*SCANS['ranges']):
            try:
                lon, lat, _, spread = plss.corner(table, t, r)
            except (IndexError, ValueError):
                continue
            if spread < 0.002:
                ids.append(f'T{t}N R{r}W')
                ground.append((lon, lat))
    ground = np.array(ground)
    world = metres(ground)
    model = Poly(metres(seed[:, :2]), seed[:, 2:], 1)
    from PIL import ImageDraw
    mask = Image.new('1', (dark.shape[1], dark.shape[0]))
    ImageDraw.Draw(mask).polygon([tuple(p) for p in area], fill=1)
    for step, wide in enumerate((reach, reach // 2, reach // 3)):
        src, dst, used = [], [], []
        for i, (x, y) in enumerate(model(world)):
            if not (0 <= x < dark.shape[1] and 0 <= y < dark.shape[0]) or not mask.getpixel((int(x), int(y))):
                continue
            hit = cross(dark, x, y, wide, arm)
            if hit and hit[2] >= floor:
                src.append(world[i])
                dst.append(hit[:2])
                used.append(i)
        src, dst, used = np.array(src), np.array(dst, float), np.array(used)
        model, keep = consensus(src, dst, order, limit)
        err = np.hypot(*(model(src) - dst).T)
        print(name, 'pass', step, 'found', len(src), 'kept', int(keep.sum()), 'rms px', float(np.sqrt((err[keep] ** 2).mean())))
    return [dict(label=ids[i], lon=float(ground[i][0]), lat=float(ground[i][1]), x=float(x), y=float(y))
            for i, (x, y), k in zip(used, dst, keep) if k]

def consensus(src, dst, order, limit, tries=4000):
    rng = np.random.default_rng(1)
    need = (order + 1) * (order + 2) // 2
    best = np.zeros(len(src), bool)
    for _ in range(tries):
        pick = rng.choice(len(src), need + 1, replace=False)
        model = Poly(src[pick], dst[pick], order)
        keep = np.hypot(*(model(src) - dst).T) <= limit
        if keep.sum() > best.sum():
            best = keep
    for _ in range(4):
        model = Poly(src[best], dst[best], order)
        best = np.hypot(*(model(src) - dst).T) <= limit
    return model, best

def fit(points, order):
    ground = np.array([(p['lon'], p['lat']) for p in points])
    world = metres(ground)
    pix = np.array([(p['x'], p['y']) for p in points], float)
    forward = Poly(world, pix, order)
    back = Poly(pix, world, order)
    loo = []
    for i in range(len(points)):
        m = np.arange(len(points)) != i
        d = Poly(pix[m], world[m], order)(pix[i:i + 1])[0] - world[i]
        loo.append(np.hypot(*d) * np.cos(np.radians(ground[i, 1])))
    loo = np.array(loo)
    return forward, back, float(np.sqrt((loo ** 2).mean())), loo

def snap(dark, a, b, reach):
    span = b - a
    length = np.hypot(*span.T)
    normal = np.stack([-span[:, 1], span[:, 0]], 1) / length[:, None]
    along = np.linspace(.12, .88, 40)
    off = np.arange(-reach, reach + 1)
    pts = a[:, None, None, :] + span[:, None, None, :] * along[None, None, :, None] + normal[:, None, None, :] * off[None, :, None, None]
    x = np.clip(pts[..., 0] + .5, 0, dark.shape[1] - 1).astype(int)
    y = np.clip(pts[..., 1] + .5, 0, dark.shape[0] - 1).astype(int)
    profile = dark[y, x].mean(2)
    best = profile.argmax(1)
    return off[best], profile[np.arange(len(a)), best], normal

def solve(world, order, pix, normal, target, weight):
    centre = world.mean(0)
    scale = np.abs(world - centre).max()
    basis = design(world, order, centre, scale)
    rows = np.concatenate([basis * normal[:, :1], basis * normal[:, 1:]], 1)
    coef = np.linalg.lstsq(rows * weight[:, None], (target * weight), rcond=1e-8)[0]
    model = Poly.__new__(Poly)
    model.order, model.centre, model.scale = order, centre, scale
    model.coef = coef.reshape(2, -1).T
    return model

def lines_on(name, start, order, cutoff, reaches, floor, area, edges):
    from PIL import ImageDraw
    dark = darkness(name, cutoff)
    mask = Image.new('1', (dark.shape[1], dark.shape[0]))
    ImageDraw.Draw(mask).polygon([tuple(p) for p in area], fill=1)
    inside = np.asarray(mask)
    a, b = metres(edges[:, 0]), metres(edges[:, 1])
    model = start
    for step, reach in enumerate(reaches):
        pa, pb = model(a), model(b)
        mid = ((pa + pb) / 2).astype(int)
        ok = (mid >= 60).all(1) & (mid[:, 0] < dark.shape[1] - 60) & (mid[:, 1] < dark.shape[0] - 60)
        ok[ok] = inside[mid[ok, 1], mid[ok, 0]]
        shift, score, normal = snap(dark, pa[ok], pb[ok], reach)
        good = (score >= floor) & (np.abs(shift) < reach)
        normal = normal[good]
        world = np.concatenate([a[ok][good] * (1 - t) + b[ok][good] * t for t in (.25, .75)])
        pix = np.concatenate([pa[ok][good] * (1 - t) + pb[ok][good] * t for t in (.25, .75)])
        normal = np.concatenate([normal, normal])
        target = (pix * normal).sum(1) + np.concatenate([shift[good], shift[good]])
        weight = np.ones(len(world))
        n = min(order, 2) if step < 2 else order
        for _ in range(15):
            model = solve(world, n, pix, normal, target, weight)
            res = (model(world) * normal).sum(1) - target
            cut = max(3.0, 2.5 * np.median(np.abs(res)))
            weight = np.clip(1 - (res / cut) ** 2, 0, 1)
        inl = np.abs(res) < cut
        print(name, 'lines pass', step, 'reach', reach, 'edges', int(ok.sum()), 'matched', int(good.sum()),
              'inlier share', round(float(inl.mean()), 2), 'rms px', round(float(np.sqrt((res[inl] ** 2).mean())), 2), flush=True)
    return model, float(inl.mean())
