# Maps

- [Mendocino National Forest](https://brycecapuano2020.github.io/mendocino/mendocino/)
- [Marin Coast](https://brycecapuano2020.github.io/mendocino/marin/)

```bash
cd web
npm install
npm run dev
```

Map builds need Python 3.14 and tippecanoe.

```bash
python3 -m venv .venv
.venv/bin/pip install -r pipeline/requirements.txt
```

| Path | Contents |
|---|---|
| `maps/<map>` | One map |
| `rules` | Camping rules |
| `pipeline` | Map builds and checks |
| `web/src` | Page |
| `web/site` | Site build |
| `docs/new-map.md` | Adding a map |
| `docs/contract.md` | Data rules |

## Sources

- OpenStreetMap contributors, ODbL
- USDA Forest Service
- USGS, GNIS, 3DEP, NLCD 2021
- BLM
- CAL FIRE
- NIFC
- National Park Service
- CPAD, calands.org
- MTBS
- US Census Bureau
- Wikipedia, CC BY-SA 4.0
- Old Standard, Libre Franklin, OFL
