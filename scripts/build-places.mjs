import { readdirSync, readFileSync, writeFileSync } from "node:fs";

const root = new URL("../", import.meta.url).pathname;
const plain = (s) => s.normalize("NFD").replace(/[\u0300-\u036f]/g, "").toLowerCase().replace(/[^a-z0-9]+/g, " ").trim();
const distance = (a, b) => Math.hypot((a.lon - b.lon) * 53.2, (a.lat - b.lat) * 69);
const SHARPNESS = { exact: 0, approximate: 1, area: 2 };
const EVENTS = new Set(["fire", "crash", "conflict"]);
const read = (name) => JSON.parse(readFileSync(`${root}data/${name}.json`, "utf8"));
const groupOf = new Map(read("same").flatMap((ids) => ids.map((id) => [id, ids[0]])));
const cut = new Set(Object.values(read("cuts")).flat());
const peaks = Object.entries(read("peaks")).map(([at, ft]) => ({ lon: Number(at.split(",")[0]), lat: Number(at.split(",")[1]), ft }));
const summit = (place) => (["peak", "lookout"].includes(place.kind) ? peaks.find((p) => distance(p, place) < 0.15)?.ft : undefined);
const merged = [];
const RECORDS = [[/GNIS (\d+)/, "GNIS $1"], [/OSM (?:node|way|relation) (\d+)/, "OSM $1"], [/sec\. (\d+),? (T\d+N) (R\d+W)/, "$2 $3 $1"], [/Landmark (\d+)/, "CHL $1"], [/1915/, "Map 1915"], [/CAL FIRE/, "CAL FIRE"], [/NWCG/, "NWCG"], [/BLM/, "BLM"], [/PSW-GTR-188/, "PSW-GTR-188"], [/USFS|USDA|Forest Service|campground|boundary|segment/i, "USFS"], [/Wikipedia/, "Wikipedia"]];
const record = (basis) => {
  const hit = RECORDS.find(([pattern]) => pattern.test(basis));
  return hit ? basis.match(hit[0])[0].replace(hit[0], hit[1]) : "Source";
};

const ORDER = ["native", "settlers", "forest-service", "industry", "fires-memorials", "nature", "trip-reports"];
for (const file of readdirSync(`${root}data/places`).filter((f) => f.endsWith(".json")).sort((a, b) => ORDER.indexOf(a.replace(".json", "")) - ORDER.indexOf(b.replace(".json", "")))) {
  const subject = file.replace(".json", "");
  for (const raw of JSON.parse(readFileSync(`${root}data/places/${file}`, "utf8"))) {
    if (cut.has(raw.id)) continue;
    const place = { ...raw, altNames: raw.altNames ?? [], locationBasis: record(raw.locationBasis), subjects: [subject], quotes: raw.quotes.map(({ capture, ...q }) => q) };
    const twin = merged.find((p) => (groupOf.has(place.id) && groupOf.get(place.id) === groupOf.get(p.id)) || plain(p.name) === plain(place.name) && distance(p, place) < 1.5 && EVENTS.has(p.kind) === EVENTS.has(place.kind) && (p.kind === place.kind || !EVENTS.has(p.kind)));
    if (!twin) { merged.push(place); continue; }
    if (groupOf.get(place.id) === place.id) Object.assign(twin, { name: place.name, kind: place.kind, id: place.id });
    if (SHARPNESS[place.precision] < SHARPNESS[twin.precision]) Object.assign(twin, { lon: place.lon, lat: place.lat, precision: place.precision, locationBasis: place.locationBasis });
    if (!twin.subjects.includes(subject)) twin.subjects.push(subject);
    twin.altNames = [...new Set([...twin.altNames, ...place.altNames])];
    if (twin.from === null && twin.to === null) Object.assign(twin, { from: place.from, to: place.to, fromIs: place.fromIs });
    const said = new Set(twin.quotes.map((q) => plain(q.text)));
    twin.quotes.push(...place.quotes.filter((q) => !said.has(plain(q.text))));
  }
}
for (const place of merged) place.ft = summit(place);
merged.sort((a, b) => b.quotes.length - a.quotes.length || a.name.localeCompare(b.name));
writeFileSync(`${root}web/public/places.json`, JSON.stringify(merged));
writeFileSync(`${root}web/public/oldmaps.json`, (() => { try { return readFileSync(`${root}data/oldmaps.json`, "utf8"); } catch { return "[]"; } })());
console.log(`${merged.length} places, ${merged.reduce((n, p) => n + p.quotes.length, 0)} quotes`);
