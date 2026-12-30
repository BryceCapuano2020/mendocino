import json

import shapely
from shapely.geometry import shape

from area import RAW, SETTINGS

CAUSES = {1: "Lightning", 2: "Equipment Use", 3: "Smoking", 4: "Campfire", 5: "Debris", 6: "Railroad", 7: "Arson",
          8: "Playing with Fire", 9: "Miscellaneous", 10: "Vehicle", 11: "Electrical Power",
          12: "Firefighter Training", 13: "Non-Firefighter Training", 14: "Unknown / Unidentified", 15: "Structure",
          16: "Aircraft", 17: "Volcanic", 18: "Escaped Prescribed Burn", 19: "Illegal Alien Campfire"}
CALFIRE = "https://services1.arcgis.com/jUJYIo9tSA7EHvfZ/arcgis/rest/services/California_Historic_Fire_Perimeters/FeatureServer/0"
NIFC = "https://services3.arcgis.com/T4QMspbfLg3qTGWY/arcgis/rest/services/InterAgencyFirePerimeterHistory_All_Years_View/FeatureServer/0"
SOURCES = {
    "calfire": dict(url=CALFIRE, fields="YEAR_,FIRE_NAME,GIS_ACRES,CAUSE,ALARM_DATE,COMPLEX_NAME,AGENCY,UNIT_ID", where="1=1"),
    "nifc": dict(url=NIFC, fields="INCIDENT,FIRE_YEAR_INT,GIS_ACRES,FEATURE_CA,AGENCY,UNIT_ID", where="1=1"),
}
SOURCE = SETTINGS["fires"]


def number(value):
    text = str(value or "").strip()
    return int(text) if text.isdigit() else None


def calfire(p):
    return dict(name=p.get("FIRE_NAME"), complex=p.get("COMPLEX_NAME"), year=number(p.get("YEAR_")),
                acres=p.get("GIS_ACRES"), cause=CAUSES.get(number(p.get("CAUSE"))))


def nifc(p):
    name = (p.get("INCIDENT") or "").strip()
    return dict(name=None if name.lower() in ("", "unknown", "unnamed", "none", "n/a") else name.upper(), complex=None,
                year=number(p.get("FIRE_YEAR_INT")) or None, acres=p.get("GIS_ACRES"), cause=None)


def distinct(fires):
    kept = {}
    for fire, geometry in sorted(fires, key=lambda f: -(f[0]["acres"] or 0)):
        shaped = shapely.make_valid(shape(geometry))
        twins = kept.setdefault((fire["name"], fire["year"]), [])
        if fire["name"] and any(shaped.intersection(other).area > shaped.area / 2 for other in twins):
            continue
        twins.append(shaped)
        yield fire, geometry


def records():
    features = json.loads((RAW / "base/fires.geojson").read_text())["features"]
    if SOURCE == "calfire":
        return [(calfire(f["properties"]), f["geometry"]) for f in features if f["geometry"]]
    wild = [f for f in features if f["geometry"] and "prescribed" not in (f["properties"].get("FEATURE_CA") or "").lower()]
    return list(distinct([(nifc(f["properties"]), f["geometry"]) for f in wild]))
