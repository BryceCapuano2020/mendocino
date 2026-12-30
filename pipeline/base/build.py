import json
import subprocess

import shapely
from shapely.geometry import shape

import build_areas as areas
import build_lines as lines
from common import OUT, RAW, save
from firedata import records
from geo import clipped, feature, parts

LAYERS = RAW / "layers"


def write(name, features):
    path = LAYERS / f"{name}.geojsonl"
    path.write_text("".join(json.dumps(f) + "\n" for f in features))
    print(name, len(features), flush=True)
    return path


def tile(target, layers, extra=()):
    command = ["tippecanoe", "-o", str(OUT / target), "--force", "-Z6", "-z14", "--no-feature-limit",
               "--no-tile-size-limit", "--no-tiny-polygon-reduction", "--quiet", *extra]
    for name, path in layers.items():
        command += ["-L", f"{name}:{path}"]
    subprocess.run(command, check=True)
    print(target, round((OUT / target).stat().st_size / 1e6, 1), "MB", flush=True)


def fires():
    out = []
    for p, geometry in records():
        shaped = shapely.make_valid(shape(geometry))
        if clipped(shaped).is_empty:
            continue
        out.append(feature(shapely.union_all(parts(shaped, "Polygon")),
                           {"name": p["name"], "year": p["year"], "cause": p["cause"],
                            "acres": round(p["acres"]) if p["acres"] is not None else None}))
    out.sort(key=lambda f: f["properties"].get("year", 0))
    return out


def main():
    LAYERS.mkdir(exist_ok=True)
    for old in LAYERS.glob("*.geojsonl"):
        old.unlink()
    roads, stats = lines.build_roads()
    print(stats, flush=True)
    save(RAW / "road_stats.json", stats)
    streams, lengths = areas.streams()
    base = {"boundary": areas.boundary(), "wilderness": areas.wilderness(),
            "water": areas.water(), "stream": streams, "road": roads,
            "trail": lines.build_trails(), "plss": areas.plss(), "name": areas.names(lengths), "site": areas.sites()}
    paths = {name: write(name, features) for name, features in base.items()}
    fire = fires()
    tile("base.pmtiles", paths, ["--drop-rate=1"])
    path = write("fire", fire)
    if fire:
        tile("fires.pmtiles", {"fire": path})


if __name__ == "__main__":
    main()
