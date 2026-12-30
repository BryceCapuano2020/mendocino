import json
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MAP = os.environ["MAP"]
HOME = ROOT / "maps" / MAP
RAW = ROOT / "raw" / MAP
OUT = RAW / "out"
SETTINGS = json.loads((HOME / "map.json").read_text())
BBOX = WEST, SOUTH, EAST, NORTH = tuple(SETTINGS["area"])
CENTER = (WEST + EAST) / 2, (SOUTH + NORTH) / 2
METERS = SETTINGS.get("projection") or f"+proj=laea +lat_0={CENTER[1]} +lon_0={CENTER[0]} +units=m"
RULES = [json.loads((ROOT / "rules" / f"{name}.json").read_text()) for name in SETTINGS["rules"]]
