import json
import numpy as np
import georef
from usgs import RAW

class Sheet:
    def __init__(self, poly, node, field):
        self.poly, self.node, self.field = poly, node, field

    @staticmethod
    def weights(pix, node, shape):
        u = np.clip(pix / node, 0, np.array(shape[::-1]) - 1.001)
        i = u.astype(int)
        f = u - i
        ids = np.stack([(i[:, 1] + dy) * shape[1] + i[:, 0] + dx for dy in (0, 1) for dx in (0, 1)], 1)
        w = np.stack([(f[:, 1] if dy else 1 - f[:, 1]) * (f[:, 0] if dx else 1 - f[:, 0]) for dy in (0, 1) for dx in (0, 1)], 1)
        return ids, w

    def __call__(self, world):
        pix = self.poly(world)
        ids, w = self.weights(pix, self.node, self.field.shape[:2])
        flat = self.field.reshape(-1, 2)
        return pix + (flat[ids] * w[..., None]).sum(1)

    def save(self, name, stats):
        data = dict(order=self.poly.order, centre=self.poly.centre.tolist(), scale=float(self.poly.scale),
                    coef=self.poly.coef.tolist(), node=self.node, field=np.round(self.field, 3).tolist(), stats=stats)
        (RAW.parents[1] / f'scripts/oldmaps/control/{name}.model.json').write_text(json.dumps(data))

def load(name):
    d = georef.load(f'{name}.model')
    poly = georef.Poly.__new__(georef.Poly)
    poly.order, poly.centre, poly.scale, poly.coef = d['order'], np.array(d['centre']), d['scale'], np.array(d['coef'])
    return Sheet(poly, d['node'], np.array(d['field'])), d['stats']

def bend(name, dark, poly, inside, edges, node, stiffness, reaches, floor):
    h, w = dark.shape
    shape = (h // node + 2, w // node + 2)
    count = shape[0] * shape[1]
    model = Sheet(poly, node, np.zeros((*shape, 2)))
    a, b = georef.metres(edges[:, 0]), georef.metres(edges[:, 1])
    ids = np.arange(count).reshape(shape)
    smooth = []
    for line in (ids, ids.T):
        for row in line:
            for i in range(1, len(row) - 1):
                r = np.zeros(count)
                r[[row[i - 1], row[i], row[i + 1]]] = 1, -2, 1
                smooth.append(r)
    smooth = np.array(smooth) * stiffness
    smooth = np.block([[smooth, np.zeros_like(smooth)], [np.zeros_like(smooth), smooth]])
    anchor = np.eye(count * 2) * .02
    for reach in reaches:
        pa, pb = model(a), model(b)
        mid = ((pa + pb) / 2).astype(int)
        ok = (mid >= 60).all(1) & (mid[:, 0] < w - 60) & (mid[:, 1] < h - 60)
        ok[ok] = inside[mid[ok, 1], mid[ok, 0]]
        shift, score, normal = georef.snap(dark, pa[ok], pb[ok], reach)
        good = (score >= floor) & (np.abs(shift) < reach)
        normal = np.concatenate([normal[good]] * 2)
        base = np.concatenate([poly(a[ok][good] * (1 - t) + b[ok][good] * t) for t in (.25, .75)])
        now = np.concatenate([pa[ok][good] * (1 - t) + pb[ok][good] * t for t in (.25, .75)])
        target = (now * normal).sum(1) + np.concatenate([shift[good]] * 2) - (base * normal).sum(1)
        node_ids, nw = Sheet.weights(base, node, shape)
        rows = np.zeros((len(base), count * 2))
        for k in range(4):
            np.add.at(rows, (np.arange(len(base)), node_ids[:, k]), nw[:, k] * normal[:, 0])
            np.add.at(rows, (np.arange(len(base)), node_ids[:, k] + count), nw[:, k] * normal[:, 1])
        weight = np.ones(len(base))
        for _ in range(8):
            wr = rows * weight[:, None]
            lhs = wr.T @ wr + smooth.T @ smooth + anchor
            sol = np.linalg.solve(lhs, wr.T @ (target * weight))
            res = rows @ sol - target
            cut = max(2.5, 2.5 * np.median(np.abs(res)))
            weight = np.clip(1 - (res / cut) ** 2, 0, 1)
        model.field = np.stack([sol[:count], sol[count:]], 1).reshape(*shape, 2)
        inl = np.abs(res) < cut
        stats = dict(edges=int(good.sum()), inlierShare=round(float(inl.mean()), 2),
                     rmsPx=round(float(np.sqrt((res[inl] ** 2).mean())), 2), rmsAllPx=round(float(np.sqrt((res ** 2).mean())), 2))
        print(name, 'bend reach', reach, stats, flush=True)
    return model, stats
