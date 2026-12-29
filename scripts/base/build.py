import json
import subprocess
from collections import Counter

import shapely.ops

import build_areas as areas
import build_lines as lines
from common import RAW, TILES, load, save
from geo import clipped, feature, geom, parts, title

LAYERS = RAW / "layers"
CAUSES = {1: "Lightning", 2: "Equipment Use", 3: "Smoking", 4: "Campfire", 5: "Debris", 6: "Railroad", 7: "Arson",
          8: "Playing with Fire", 9: "Miscellaneous", 10: "Vehicle", 11: "Electrical Power",
          12: "Firefighter Training", 13: "Non-Firefighter Training", 14: "Unknown / Unidentified", 15: "Structure",
          16: "Aircraft", 17: "Volcanic", 18: "Escaped Prescribed Burn", 19: "Illegal Alien Campfire"}


def write(name, features):
    LAYERS.mkdir(exist_ok=True)
    path = LAYERS / f"{name}.geojsonl"
    path.write_text("".join(json.dumps(f) + "\n" for f in features))
    print(name, len(features), flush=True)
    return path


def tile(target, layers, extra=()):
    TILES.mkdir(parents=True, exist_ok=True)
    command = ["tippecanoe", "-o", str(TILES / target), "--force", "-Z6", "-z14", "--no-feature-limit",
               "--no-tile-size-limit", "--no-tiny-polygon-reduction", "--quiet", *extra]
    for name, path in layers.items():
        command += ["-L", f"{name}:{path}"]
    subprocess.run(command, check=True)
    print(target, round((TILES / target).stat().st_size / 1e6, 1), "MB", flush=True)


def fires():
    out = []
    for f in load("fires"):
        p = f["properties"]
        if not f["geometry"]:
            continue
        shaped = shapely.make_valid(geom(f))
        if clipped(shaped).is_empty:
            continue
        year = str(p.get("YEAR_") or "")
        cause = str(p.get("CAUSE") or "")
        acres = p.get("GIS_ACRES")
        for_tile = shapely.union_all(parts(shaped, "Polygon"))
        out.append(feature(for_tile, {"name": p.get("FIRE_NAME"), "year": int(year) if year.isdigit() else None,
                                      "acres": round(acres) if acres is not None else None,
                                      "cause": CAUSES.get(int(cause)) if cause.isdigit() else None}))
    out.sort(key=lambda f: f["properties"].get("year", 0))
    return out


def summary(features):
    rows = [f["properties"] for f in features]
    years = [r["year"] for r in rows if "year" in r]
    decades = Counter(r["year"] // 10 * 10 for r in rows if "year" in r)
    acres = Counter()
    for r in rows:
        if "year" in r:
            acres[r["year"] // 10 * 10] += r.get("acres", 0)
    return {"source": "CAL FIRE FRAP California Historical Fire Perimeters", "count": len(rows),
            "first_year": min(years), "last_year": max(years),
            "by_decade": [{"decade": d, "count": decades[d], "acres": acres[d]} for d in sorted(decades)],
            "by_cause": Counter(r.get("cause", "Unrecorded") for r in rows).most_common(),
            "largest": sorted(rows, key=lambda r: -r.get("acres", 0))[:25]}


def main():
    roads, stats = lines.build_roads()
    print(stats, flush=True)
    save(RAW / "road_stats.json", stats)
    streams, lengths = areas.streams()
    base = {"boundary": areas.boundary(), "ownership": areas.ownership(), "wilderness": areas.wilderness(),
            "special": areas.special(), "water": areas.water(), "stream": streams, "road": roads,
            "trail": lines.build_trails(), "plss": areas.plss(), "name": areas.names(lengths), "site": areas.sites()}
    paths = {name: write(name, features) for name, features in base.items()}
    fire = fires()
    save(RAW / "fires.json", summary(fire))
    tile("base.pmtiles", paths, ["--drop-rate=1"])
    tile("fires.pmtiles", {"fire": write("fire", fire)})


if __name__ == "__main__":
    main()
