import gzip
import io
import json
import subprocess

from PIL import Image, ImageDraw
from pmtiles.reader import MmapSource, Reader, all_tiles

from common import OUT, RAW, decode, tile_x, tile_y

PEAKS = {
    "Snow Mountain East": (-122.75215, 39.38348, 7056),
    "Hull Mountain": (-122.93688, 39.52199, 6873),
    "Black Butte": (-122.87242, 39.72677, 7448),
}
CREAM = (242, 232, 207)
TINTS = {"conifer": (190, 203, 160), "hardwood": (208, 214, 170), "chaparral": (222, 212, 172),
         "grass": (238, 229, 186), "barren": (228, 214, 190)}
VIEWS = [("preview.png", 11, -122.86, 39.55, 6), ("preview-detail.png", 13, -122.76, 39.38, 5),
         ("preview-wide.png", 9, -122.87, 39.61, 4)]


def reader(name):
    return Reader(MmapSource(open(OUT / f"{name}.pmtiles", "rb")))


def peaks():
    dem = reader("dem")
    for name, (lon, lat, want) in PEAKS.items():
        x, y = tile_x(lon, 11), tile_y(lat, 11)
        elev = decode(dem.get(11, int(x), int(y)))
        px, py = int(x % 1 * 256), int(y % 1 * 256)
        top = elev[max(py - 6, 0) : py + 7, max(px - 6, 0) : px + 7].max() * 3.28084
        print(f"{name}: dem z11 {top:.0f} ft, listed {want} ft")


def geometry_lines(geom):
    c = geom["coordinates"]
    if geom["type"] == "LineString":
        return [c]
    if geom["type"] in ("MultiLineString", "Polygon"):
        return c
    return [ring for poly in c for ring in poly]


def vector(name, z, x, y):
    out = subprocess.run(["tippecanoe-decode", str(OUT / f"{name}.pmtiles"), str(z), str(x), str(y)],
                         capture_output=True, text=True)
    if out.returncode or not out.stdout.strip():
        return []
    found = []

    def walk(node):
        if node.get("type") == "Feature":
            found.append(node)
        for child in node.get("features", []):
            walk(child)

    walk(json.loads(out.stdout))
    return found


def render(file, z, lon, lat, n):
    x0, y0 = int(tile_x(lon, z) - n / 2), int(tile_y(lat, z) - n / 2)
    size, scale = n * 256, 2
    img = Image.new("RGB", (size * scale, size * scale), CREAM)
    draw = ImageDraw.Draw(img)

    def project(ring):
        return [((tile_x(a, z) - x0) * 256 * scale, (tile_y(b, z) - y0) * 256 * scale) for a, b in ring]

    for x in range(x0, x0 + n):
        for y in range(y0, y0 + n):
            box = ((x - x0) * 256 * scale, (y - y0) * 256 * scale)
            cover = Image.new("RGBA", (256 * scale, 256 * scale))
            cd = ImageDraw.Draw(cover)
            for f in vector("forest", min(z, 12), x >> max(z - 12, 0), y >> max(z - 12, 0)):
                g = f["geometry"]
                polys = [g["coordinates"]] if g["type"] == "Polygon" else g["coordinates"]
                for poly in polys:
                    for i, ring in enumerate(poly):
                        pts = [(px - box[0], py - box[1]) for px, py in project(ring)]
                        cd.polygon(pts, fill=(0, 0, 0, 0) if i else TINTS[f["properties"]["kind"]] + (255,))
            img.paste(cover, box, cover)
            data = reader("relief").get(z, x, y)
            if data:
                shade = Image.open(io.BytesIO(data)).convert("RGBA").resize((256 * scale,) * 2, Image.BICUBIC)
                img.paste(shade, box, shade)
    draw = ImageDraw.Draw(img, "RGBA")
    for x in range(x0, x0 + n):
        for y in range(y0, y0 + n):
            for f in vector("contours", z, x, y):
                idx = f["properties"]["idx"]
                for line in geometry_lines(f["geometry"]):
                    draw.line(project(line), fill=(140, 92, 48, 215 if idx else 130), width=3 if idx else 1)
    img.resize((min(size * 2, 1600),) * 2, Image.LANCZOS).save(RAW / file)


def sizes():
    total = 0
    for name in ("relief", "dem", "contours", "forest"):
        path = OUT / f"{name}.pmtiles"
        r = reader(name)
        h = r.header()
        count = 0
        for _, data in all_tiles(r.get_bytes):
            if name in ("relief", "dem"):
                Image.open(io.BytesIO(data)).load()
            else:
                gzip.decompress(data)
            count += 1
        total += path.stat().st_size
        print(f"{name}: {path.stat().st_size / 1e6:.1f} MB, z{h['min_zoom']}-{h['max_zoom']}, {count} tiles decode")
    print(f"total {total / 1e6:.1f} MB")


sizes()
peaks()
for view in VIEWS:
    render(*view)
