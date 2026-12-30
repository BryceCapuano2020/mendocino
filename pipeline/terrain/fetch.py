import sys
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor

from rasterio.warp import transform_bounds

from common import BASE_Z, EAST, NORTH, RAW, SOUTH, WEST, extent, raw_tile, tiles_for

URL = "https://s3.amazonaws.com/elevation-tiles-prod/terrarium/{}/{}/{}.png"
WCS = "https://www.mrlc.gov/geoserver/mrlc_download/wcs"


def get(url, dest):
    if dest.exists():
        return
    for attempt in range(4):
        try:
            data = urllib.request.urlopen(url, timeout=600).read()
            tmp = dest.with_suffix(".part")
            tmp.write_bytes(data)
            tmp.rename(dest)
            return
        except OSError:
            if attempt == 3:
                raise


def dem():
    x0, y0, x1, y1 = extent()
    jobs = [(BASE_Z, x, y) for x in range(x0, x1) for y in range(y0, y1)]
    jobs += [(z, x, y) for z in range(6, 12) for x, y in tiles_for(z)]
    with ThreadPoolExecutor(8) as pool:
        list(pool.map(lambda j: get(URL.format(*j), raw_tile(*j)), jobs))
    print("dem tiles", len(jobs))


def landcover():
    l, b, r, t = transform_bounds("EPSG:4326", "EPSG:5070", WEST, SOUTH, EAST, NORTH, densify_pts=51)
    query = [
        ("service", "WCS"),
        ("version", "2.0.1"),
        ("request", "GetCoverage"),
        ("coverageId", "mrlc_download__NLCD_2021_Land_Cover_L48"),
        ("subset", f"X({l - 500:.0f},{r + 500:.0f})"),
        ("subset", f"Y({b - 500:.0f},{t + 500:.0f})"),
        ("format", "image/geotiff"),
    ]
    get(WCS + "?" + urllib.parse.urlencode(query), RAW / "nlcd2021.tif")
    print("nlcd bytes", (RAW / "nlcd2021.tif").stat().st_size)


(RAW / "tiles").mkdir(parents=True, exist_ok=True)
{"dem": dem, "landcover": landcover}[sys.argv[1]]()
