import shutil
import numpy as np
from PIL import Image
from usgs import RAW

Image.MAX_IMAGE_PIXELS = None
SRC, WORK = RAW / 'src', RAW / 'work'
SCANS = dict(f1915=('CAT31437373/CAT31437373_0003.jp2', 1), t1915=('CAT31437791/CAT31437791_0003.jp2', 1),
             f1951=('CAT31437457/CAT31437457_0011.jp2', 1), tehama1878=('tehama1878.jp2', 2),
             colusa1885=('colusa1885.jp2', 2), lake1892=('lake1892.jp2', 2))

def gap(ink, lo, hi):
    hits = np.nonzero(ink[lo:hi] > .5)[0]
    return lo + hits.min() - 1, lo + hits.max() + 2

def close_linen_gaps():
    a = np.asarray(Image.open(WORK / 'colusa1885.png').convert('RGB'))
    k = a.shape[0] / 1900
    px = lambda v: int(v * k)
    ink = np.asarray(Image.fromarray(a).convert('L')) < 60
    top_end, bottom_start = gap(ink[:, px(200):px(1600)].mean(1), px(955), px(1000))
    halves = []
    for rows, sample in ((slice(0, top_end), ink[px(150):px(900)]), (slice(bottom_start, None), ink[px(1050):px(1750)])):
        cols = sample.mean(0)
        part = a[rows]
        for start, end in (gap(cols, px(1170), px(1210)), gap(cols, px(565), px(605))):
            part = np.delete(part, np.s_[start:end], 1)
        halves.append(part)
    width = min(h.shape[1] for h in halves)
    Image.fromarray(np.concatenate([h[:, :width] for h in halves])).save(WORK / 'colusa1885s.png', compress_level=1)

if __name__ == '__main__':
    WORK.mkdir(exist_ok=True)
    for name, (path, factor) in SCANS.items():
        Image.open(SRC / path).convert('RGB').reduce(factor).save(WORK / f'{name}.png', compress_level=1)
    close_linen_gaps()
    for half in 'ns':
        shutil.copy(WORK / 'lake1892.png', WORK / f'lake1892{half}.png')
