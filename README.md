# Mendocino National Forest map

A desktop map of the Mendocino National Forest and about 10 miles around it, drawn like an old Forest Service map. Places carry quotes from their sources. A year slider runs from 1850 to today, with old maps that fade in underneath.

## Run it

```bash
cd web
npm install
npm run dev
```

## How it is built

| Folder | Holds |
|---|---|
| `data/places` | One file of places per subject |
| `data/same.json`, `data/cuts.json` | Entries merged or left out |
| `docs/contract.md` | The rules for a place and a quote |
| `scripts/check.mjs` | Checks the rules and matches every quote to a saved copy of its source |
| `scripts/build-places.mjs` | Merges the subjects into the file the map loads |
| `scripts/base`, `scripts/terrain`, `scripts/oldmaps`, `scripts/land`, `scripts/burn` | Build the map tiles |
| `web` | The map page |

Saved copies of sources stay out of the repository because many are copyrighted.

## Sources

- Roads, trails and names: OpenStreetMap contributors (ODbL), USDA Forest Service, USGS
- Land ownership: USDA Forest Service, BLM
- Fire perimeters: CAL FIRE
- Burn severity: Monitoring Trends in Burn Severity (USGS, USDA Forest Service)
- Elevation and tree cover: USGS 3DEP, NLCD 2021
- Old maps: USGS and USDA Forest Service
- Lettering: Old Standard (OFL), Libre Franklin (OFL)

Quotes belong to their sources, credited and linked on each place. Wikipedia text is CC BY-SA 4.0.

Road status comes from published map data. It does not show current closures or washouts.

Camping rules were read on December 29, 2026 and can change. Check the linked official pages before a trip.
