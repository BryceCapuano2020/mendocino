import hashlib
import json
import os
import shutil
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from threading import Lock

WRITING = Lock()
HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
PYTHON = ROOT / ".venv/bin/python"

STEPS = {
    "base": dict(needs=[], reads=["firedata.py", "sea.py"], settings=["area", "forests", "fires", "peakFeet", "holdings"],
                 fetch=["usfs", "blm", "fires", "counties", "osm", "gnis", "parks"], run=["fetch_elevation", "build", "verify"],
                 makes=["base.pmtiles", "fires.pmtiles", "peaks.json"]),
    "terrain": dict(needs=[], reads=[], settings=["area"], fetch=["dem", "landcover"],
                    run=["dem", "mosaic", "relief", "contours", "forest", "verify"],
                    makes=["dem.pmtiles", "relief.pmtiles", "contours.pmtiles", "forest.pmtiles"]),
    "land": dict(needs=["base"], reads=["sea.py"], settings=["area", "rules", "holdings"], fetch=[], run=["build"],
                 makes=["land.pmtiles", "land.json"]),
    "burn": dict(needs=["base"], reads=["firedata.py"], settings=["area", "fires"], fetch=[], run=["fetch", "build"],
                 makes=["burn-*.pmtiles", "burns.json"]),
    "oldmaps": dict(needs=[], reads=[], settings=["area"], fetch=[], run=["usgs", "prepare", "build_usgs", "build_hand", "finalize"],
                    makes=["old-*.pmtiles", "oldmaps.json"]),
}
LAYER_STEP = {"base": "base", "fires": "base", "land": "land", "burn": "burn", "contours": "terrain", "relief": "terrain",
              "dem": "terrain", "forest": "terrain", "oldmaps": "oldmaps"}
ONLY_FOR_LAYER = {"landcover": "forest", "forest": "forest"}
DOWNLOADED_FOR = {"base": ["area", "fires", "holdings"]}
PASSED_ON = ["blm_sma", "usfs_ownership", "usfs_recsite", "counties", "fires", "holdings", "nps_boundary"]
ONLY_IF_LISTED = {"fires.pmtiles": "fires", "dem.pmtiles": "dem", "relief.pmtiles": "relief", "contours.pmtiles": "contours",
                  "forest.pmtiles": "forest"}


def home(name):
    return ROOT / "maps" / name


def raw(name):
    return ROOT / "raw" / name


def place_for(name, file):
    return home(name) / ("tiles" if file.endswith(".pmtiles") else ".") / file


def stamps_of(name):
    file = home(name) / "built.json"
    return json.loads(file.read_text()) if file.exists() else {}


def stamp_of(name, step):
    return stamps_of(name).get(step, "")


def record(name, step, stamp):
    with WRITING:
        stamps = {**stamps_of(name), step: stamp}
        (home(name) / "built.json").write_text(json.dumps(stamps, indent=1, sort_keys=True) + "\n")


def chosen_steps(settings):
    return [s for s in STEPS if s in {LAYER_STEP[layer] for layer in settings["layers"]}]


def check():
    stale = []
    for file in sorted((ROOT / "maps").glob("*/map.json")):
        name, settings = file.parent.name, json.loads(file.read_text())
        if settings["published"]:
            stale += [f"{name} {step}" for step in chosen_steps(settings) if stamp_of(name, step) != inputs(name, step, settings)]
    if stale:
        raise SystemExit(f"built from older scripts or settings, run pipeline/build.py: {', '.join(stale)}")
    print("every published map is up to date")


def inputs(name, step, settings):
    rule = STEPS[step]
    digest = hashlib.sha256()
    digest.update(json.dumps({k: settings.get(k) for k in rule["settings"]}, sort_keys=True).encode())
    files = [HERE / "area.py", *(HERE / f for f in rule["reads"]), *(HERE / step).glob("*.py"), *(HERE / step).glob("*.json")]
    if step == "land":
        files += [ROOT / "rules" / f"{r}.json" for r in settings["rules"]] + list((home(name) / "places").glob("*.json"))
    if step == "oldmaps":
        files += [f for f in (home(name) / "scans.json", home(name) / "scans.py", *(home(name) / "scans").glob("*")) if f.exists()]
    for file in sorted(files):
        digest.update(file.name.encode() + file.read_bytes())
    for needed in rule["needs"]:
        digest.update((stamp_of(name, needed) + stamp_of(name, f"{needed} data")).encode())
    return digest.hexdigest()[:16]


def call(name, step, script, *extra):
    env = dict(os.environ, MAP=name, PYTHONPATH=str(HERE), PYTHONWARNINGS="ignore")
    log = raw(name) / "logs" / f"{step}-{script}{''.join('-' + e for e in extra)}.log"
    log.parent.mkdir(parents=True, exist_ok=True)
    with open(log, "w") as out:
        code = subprocess.run([PYTHON, HERE / step / f"{script}.py", *extra], env=env, stdout=out, stderr=subprocess.STDOUT, cwd=ROOT).returncode
    if code:
        tail = "\n".join(log.read_text().splitlines()[-12:])
        raise SystemExit(f"{name} {step}/{script} failed, nothing published for this step\n{tail}\n{log}")


def publish(name, step, settings):
    from compare import same

    out = raw(name) / "out"
    (home(name) / "tiles").mkdir(exist_ok=True)
    wanted_here = {p: ONLY_IF_LISTED.get(p) is None or ONLY_IF_LISTED[p] in settings["layers"] for p in STEPS[step]["makes"]}
    for pattern, wanted in wanted_here.items():
        if wanted and "*" not in pattern and not (out / pattern).exists():
            raise SystemExit(f"{name} {step} did not make {pattern}. If the area has none, take that layer out of map.json")
    for pattern, wanted in wanted_here.items():
        made = sorted(out.glob(pattern))
        for old in place_for(name, pattern).parent.glob(pattern):
            if not wanted or old.name not in {f.name for f in made}:
                old.unlink()
        for file in made if wanted else []:
            place = place_for(name, file.name)
            if file.suffix == ".pmtiles" and place.exists() and same(place, file):
                file.unlink()
            else:
                shutil.move(file, place)


def needed_by_others(name, settings):
    return any("base" in STEPS[s]["needs"] and stamp_of(name, s) != inputs(name, s, settings) for s in chosen_steps(settings))


def set_aside(folder):
    number = 1
    while (aside := folder.with_name(f"{folder.name}-before-{number}")).exists():
        number += 1
    folder.rename(aside)


def keep_downloads_for(name, step, settings):
    folder = raw(name) / step
    wanted = json.dumps({k: settings[k] for k in DOWNLOADED_FOR.get(step, ["area"]) if k in settings}, sort_keys=True)
    note = folder / "downloaded-for.json"
    if folder.exists() and any(folder.iterdir()) and (not note.exists() or note.read_text() != wanted):
        print(f"{name} {step}: the area or source changed, downloading again", flush=True)
        set_aside(folder)
    folder.mkdir(parents=True, exist_ok=True)
    note.write_text(wanted)


def data_stamp(name):
    digest = hashlib.sha256()
    for file in PASSED_ON:
        digest.update((raw(name) / "base" / f"{file}.geojson").read_bytes())
    digest.update((raw(name) / "base/osm_coast.json").read_bytes())
    return digest.hexdigest()[:16]


def run(name, step, settings, again):
    stamp = inputs(name, step, settings)
    whole = [p for p in STEPS[step]["makes"] if ONLY_IF_LISTED.get(p) is None or ONLY_IF_LISTED[p] in settings["layers"]]
    present = all(place_for(name, p).exists() for p in whole if "*" not in p) and (step != "base" or (raw(name) / "base/blm_sma.geojson").exists() or not needed_by_others(name, settings))
    if stamp_of(name, step) == stamp and present and not again:
        print(f"{name} {step}: unchanged", flush=True)
        return
    print(f"{name} {step}: building", flush=True)
    out = raw(name) / "out"
    out.mkdir(parents=True, exist_ok=True)
    for pattern in STEPS[step]["makes"]:
        for old in out.glob(pattern):
            old.unlink()
    keep_downloads_for(name, step, settings)
    fetches, scripts = ([s for s in STEPS[step][k] if ONLY_FOR_LAYER.get(s, "base") in settings["layers"]] for k in ("fetch", "run"))
    with ThreadPoolExecutor(6) as pool:
        list(pool.map(lambda f: call(name, step, *(("fetch", f) if step == "terrain" else (f"fetch_{f}",))), fetches))
    for script in scripts:
        call(name, step, script)
    publish(name, step, settings)
    if step == "base":
        record(name, "base data", data_stamp(name))
    record(name, step, stamp)
    print(f"{name} {step}: done", flush=True)


def main():
    if sys.argv[1:] == ["--check"]:
        return check()
    names = [a for a in sys.argv[1:] if not a.startswith("--")]
    if not names or not (home(names[0]) / "map.json").exists():
        raise SystemExit("usage: build.py <map> [step ...] [--again] [--fresh], or build.py --check")
    name, asked = names[0], names[1:]
    if unknown := set(asked) - set(STEPS):
        raise SystemExit(f"no step {', '.join(unknown)}; steps are {', '.join(STEPS)}")
    settings = json.loads((home(name) / "map.json").read_text())
    checked = subprocess.run(["node", "--experimental-strip-types", "--no-warnings", ROOT / "web/site/check-map.ts", name], capture_output=True, text=True)
    if checked.returncode or checked.stdout.strip():
        raise SystemExit(checked.stdout.strip() or checked.stderr.strip())
    steps = [s for s in STEPS if s in asked] or chosen_steps(settings)
    if "--fresh" in sys.argv:
        for step in steps:
            if (raw(name) / step).exists():
                set_aside(raw(name) / step)
    if any("base" in STEPS[s]["needs"] for s in steps) and "base" not in steps and not (raw(name) / "base/blm_sma.geojson").exists():
        steps.insert(0, "base")
    again = "--again" in sys.argv or "--fresh" in sys.argv
    for ready in ([s for s in steps if not STEPS[s]["needs"]], [s for s in steps if STEPS[s]["needs"]]):
        with ThreadPoolExecutor(2) as pool:
            jobs = [pool.submit(run, name, step, settings, again) for step in ready]
        failed = [str(job.exception()) for job in jobs if job.exception()]
        if failed:
            raise SystemExit("\n\n".join(failed))


if __name__ == "__main__":
    main()
