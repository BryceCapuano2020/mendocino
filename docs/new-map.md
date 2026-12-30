# New map

1. Write `maps/<map>/map.json`. Copy the fields from `maps/mendocino/map.json`. Keep `"published": false`.
2. Build the layers. Finished steps are skipped, and a failed step leaves the old files in place.

   ```bash
   .venv/bin/python pipeline/build.py <map>
   ```

3. Collect places with `docs/research-brief.md`, one subject at a time. Audit each with `docs/audit-brief.md`.
4. Check the quotes against their saved sources.

   ```bash
   node pipeline/check.mjs <map>
   ```

5. Look at it. Drafts show here and stay out of releases.

   ```bash
   npm run dev --prefix web
   ```

6. Set `"published": true` and open a pull request.

## map.json

| Field | Meaning |
|---|---|
| `title` | Lines of the title |
| `published` | `false` keeps it out of releases |
| `area` | West, south, east, north in degrees. At most 4 by 3 |
| `firstYear` | Start of the year slider |
| `forests` | National forests whose gates and fords are shown. Empty means the whole area |
| `rules` | Files in `rules/`. Without one, land shows only its owner |
| `fires` | `calfire` in California, `nifc` elsewhere |
| `peakFeet` | Optional. Four falling heights that set how early peaks appear |
| `projection` | Optional. EPSG number. The default is centered on the area |
| `layers` | Any of `base fires land burn contours relief dem forest oldmaps`. `base` is required |
| `subjects` | Legend order, labels and colors. One places file each |
| `credits` | Data sources shown on the map |

## Other files

| File | Made by |
|---|---|
| `places/<subject>.json`, `same.json`, `cuts.json` | Research |
| `tiles/`, `burns.json`, `land.json`, `oldmaps.json`, `peaks.json` | `build.py` |
| `scans.json`, `scans.py`, `scans/` | Optional. Old maps placed by hand. Without them the three USGS series are used |

## Rules

- A camping rule names its forest. A BLM rule covers every BLM acre on the map, so list one only when that is true.
- Force a rebuild with `--again`. Download everything again with `--fresh`.
- Elevation and place names come from US sources. Tree cover and burn severity cover the lower 48 states.

## Release

Merging does not release. Run the Release workflow by hand.
