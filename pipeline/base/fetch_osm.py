from common import BBOX, RAW, request, save

OVERPASS = "https://overpass-api.de/api/interpreter"
BOX = f"{BBOX[1]},{BBOX[0]},{BBOX[3]},{BBOX[2]}"

QUERIES = {
    "osm_coast": f"way[natural=coastline]({BOX});out geom qt;",
    "osm_highway": f"way[highway]({BOX});out geom qt;",
    "osm_water": f"(way[waterway~'^(river|stream)$']({BOX});way[natural=water]({BOX});relation[natural=water]({BOX});way[landuse=reservoir]({BOX});relation[landuse=reservoir]({BOX}););out geom qt;",
    "osm_points": f"(node[natural~'^(peak|spring|saddle|valley|ridge)$']({BOX});way[natural~'^(valley|ridge)$']({BOX});node[place~'^(city|town|village|hamlet|locality|isolated_dwelling)$']({BOX});nwr[tourism~'^(camp_site|picnic_site|wilderness_hut|alpine_hut)$']({BOX});nwr[amenity=ranger_station]({BOX});node[barrier=gate]({BOX});nwr[highway=trailhead]({BOX});node[ford]({BOX});nwr[aeroway~'^(aerodrome|airstrip|runway)$']({BOX});nwr['tower:type'~'^(observation|fire_lookout)$']({BOX});nwr[emergency=fire_lookout]({BOX});nwr[building=cabin][name]({BOX});nwr[sport=motocross]({BOX});nwr[natural=grassland][name]({BOX}););out center qt;",
}

for name, body in QUERIES.items():
    target = RAW / f"{name}.json"
    if target.exists():
        continue
    reply = request(OVERPASS, data={"data": "[out:json][timeout:220];" + body})
    if "remark" in reply:
        raise SystemExit(f"{name}: {reply['remark']}")
    save(target, reply)
    print(name, len(reply["elements"]), flush=True)
