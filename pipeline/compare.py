import hashlib
import sys
from pathlib import Path

from pmtiles.reader import MmapSource, Reader, all_tiles


def contents(path):
    with open(path, "rb") as f:
        return {place: hashlib.md5(data).digest() for place, data in all_tiles(Reader(MmapSource(f)).get_bytes)}


def same(before, after):
    return contents(before) == contents(after)


if __name__ == "__main__":
    before, after = Path(sys.argv[1]), Path(sys.argv[2])
    for name in sys.argv[3:] or sorted(f.stem for f in before.glob("*.pmtiles")):
        a, b = contents(before / f"{name}.pmtiles"), contents(after / f"{name}.pmtiles")
        changed = sum(a[k] != b[k] for k in a.keys() & b.keys())
        print(name, "same" if a == b else f"{changed} changed, {len(a.keys() - b.keys())} lost, {len(b.keys() - a.keys())} gained, of {len(a)} tiles", flush=True)
