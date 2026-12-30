# Research brief

You are filling one subject of a public, desktop map, styled like an old Forest Service map, with a year slider. Your brief names the map. Read `docs/contract.md` and `maps/<map>/map.json` first and follow them exactly.

Working folder: the repository root

- Write only `maps/<map>/places/<subject>.json`, `sources/<map>/<subject>-*.txt` and `raw/<map>/<subject>/`. Touch no other file. Do not use git, install software, or publish anything.
- Tools: load WebSearch with ToolSearch. Fetch pages with `curl -sSL -m 60 -A "Mozilla/5.0"` and turn them into text yourself. `.venv/bin/python` has pypdf, rasterio, shapely, PIL. `tesseract` is installed. Archive.org full text: `https://archive.org/advancedsearch.php?q=...&output=json`, then `https://archive.org/download/<id>/<id>_djvu.txt`. Wikipedia: use the API with `explaintext`. If a site refuses, move on.
- Fetch independent pages in parallel, at most 6 at a time and 2 per site. No single command over a minute without a reason.
- Coordinates: USGS GNIS (`https://carto.nationalmap.gov/arcgis/rest/services/geonames/MapServer`, query by name and the area box, or the GNIS state download), then OSM, then USFS services at `https://apps.fs.usda.gov/arcx/rest/services/EDW`, then old topo maps.
- Depth beats count, and a real primary source beats a listicle. A place needs at least one quote that says something specific about it. Aim for two or more sources on the important ones. Old spelling in scans: quote the words as captured, choosing passages the scan got right.
- Watch for same-name places elsewhere in the state. Confirm county and surroundings before using a record.
- Save progress early: write the JSON after the first 10 places and keep adding. Stop when new searches mostly repeat what you have.
- Finish with `node pipeline/check.mjs <map> <subject>` at 0 errors. Never change a quote's wording or its capture to make it pass.
- Your final report: number of places, best five finds, sources that refused, known gaps, and anything uncertain. Under 200 words.
