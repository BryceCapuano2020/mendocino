from common import arcgis

GNIS = "https://carto.nationalmap.gov/arcgis/rest/services/geonames/MapServer"

for name, layer in [("populated", 3), ("landforms", 5), ("streams", 6), ("hydro", 7), ("crossings", 10),
                    ("hist_cultural", 12), ("hist_hydro", 13), ("hist_physical", 14)]:
    arcgis(f"gnis_{name}", f"{GNIS}/{layer}", fields="gaz_id,gaz_name,gaz_featureclass,county_name")
