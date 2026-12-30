import type { Place, Quote } from "../src/places.ts";
import { plain } from "../src/places.ts";

export type RawPlace = Omit<Place, "subjects" | "ft" | "quotes"> & { dateBasis?: string | null; quotes: (Quote & { capture?: string })[] };
export type Sources = { subjects: [subject: string, places: RawPlace[]][]; same: string[][]; cuts: Record<string, string[]>; peaks: Record<string, number> };

const SHARPNESS = { exact: 0, approximate: 1, area: 2 };
const EVENTS = new Set(["fire", "crash", "conflict", "earthquake", "flood"]);
const RECORDS: [RegExp, string][] = [[/GNIS (\d+)/, "GNIS $1"], [/OSM (?:node|way|relation) (\d+)/, "OSM $1"], [/sec\. (\d+),? (T\d+[NS]) (R\d+[EW])/, "$2 $3 $1"], [/Landmark (\d+)/, "CHL $1"], [/1915/, "Map 1915"], [/CAL FIRE/, "CAL FIRE"], [/NWCG/, "NWCG"], [/BLM/, "BLM"], [/PSW-GTR-188/, "PSW-GTR-188"], [/USFS|USDA|Forest Service|campground|boundary|segment/i, "USFS"], [/Wikipedia/, "Wikipedia"]];

type At = { lon: number; lat: number };
const MILES = 69;
const milesBetween = (a: At, b: At, middle: number) => Math.hypot((a.lon - b.lon) * MILES * Math.cos((middle * Math.PI) / 180), (a.lat - b.lat) * MILES);

function record(basis: string): string {
  const hit = RECORDS.find(([pattern]) => pattern.test(basis));
  return hit ? basis.match(hit[0])![0].replace(hit[0], hit[1]) : "Source";
}

export function mergePlaces({ subjects, same, cuts, peaks }: Sources, middle: number): Place[] {
  const groupOf = new Map(same.flatMap((ids) => ids.map((id) => [id, ids[0]])));
  const cut = new Set(Object.values(cuts).flat());
  const summits = Object.entries(peaks).map(([at, ft]) => { const [lon, lat] = at.split(",").map(Number); return { lon, lat, ft }; });
  const heightOf = (place: Place) => (["peak", "lookout"].includes(place.kind) ? summits.find((p) => milesBetween(p, place, middle) < 0.15)?.ft : undefined);
  const merged: Place[] = [];
  for (const [subject, places] of subjects) for (const raw of places) {
    if (cut.has(raw.id)) continue;
    const place: Place = { ...raw, altNames: raw.altNames ?? [], locationBasis: record(raw.locationBasis), subjects: [subject], quotes: raw.quotes.map(({ capture, ...quote }) => quote) };
    const twin = merged.find((p) => (groupOf.has(place.id) && groupOf.get(place.id) === groupOf.get(p.id)) || plain(p.name) === plain(place.name) && milesBetween(p, place, middle) < 1.5 && EVENTS.has(p.kind) === EVENTS.has(place.kind) && (p.kind === place.kind || !EVENTS.has(p.kind)));
    if (!twin) { merged.push(place); continue; }
    if (groupOf.get(place.id) === place.id) Object.assign(twin, { name: place.name, kind: place.kind, id: place.id });
    if (SHARPNESS[place.precision] < SHARPNESS[twin.precision]) Object.assign(twin, { lon: place.lon, lat: place.lat, precision: place.precision, locationBasis: place.locationBasis });
    if (!twin.subjects.includes(subject)) twin.subjects.push(subject);
    if (twin.kind === "other" && place.kind !== "other" && place.quotes.length >= twin.quotes.length) Object.assign(twin, { kind: place.kind, subjects: [subject, ...twin.subjects.filter((s) => s !== subject)] });
    twin.altNames = [...new Set([...twin.altNames, ...place.altNames])];
    if (twin.from === null && twin.to === null) Object.assign(twin, { from: place.from, to: place.to, fromIs: place.fromIs });
    const said = new Set(twin.quotes.map((q) => plain(q.text)));
    twin.quotes.push(...place.quotes.filter((q) => !said.has(plain(q.text))));
  }
  for (const place of merged) place.ft = heightOf(place);
  return merged.sort((a, b) => b.quotes.length - a.quotes.length || a.name.localeCompare(b.name));
}
