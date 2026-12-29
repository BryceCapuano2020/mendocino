export type Quote = {
  text: string;
  source: string;
  author: string | null;
  publisher: string | null;
  year: number | null;
  page: string | number | null;
  url: string;
  rights: "public-domain" | "open" | "copyright";
  type: string;
};

export type Place = {
  id: string;
  name: string;
  altNames: string[];
  kind: string;
  lon: number;
  lat: number;
  precision: "exact" | "approximate" | "area";
  locationBasis: string;
  from: number | null;
  to: number | null;
  fromIs?: "first-mention";
  ft?: number;
  subjects: string[];
  quotes: Quote[];
};

export const ALL_YEARS = 2027;
export const FIRST_YEAR = 1850;

export type Standing = "present" | "past" | "future" | "undated";

export function standing(place: Pick<Place, "from" | "to">, year: number): Standing {
  if (year >= ALL_YEARS) return "present";
  if (place.from === null && place.to === null) return "undated";
  if (place.from !== null && place.from > year) return "future";
  if (place.to !== null && place.to < year) return "past";
  return "present";
}

export function span(place: Pick<Place, "from" | "to" | "fromIs">): string {
  const { from, to } = place;
  if (from === null && to === null) return "";
  if (place.fromIs) return to === null || to === from ? `by ${from}` : `by ${from}, until ${to}`;
  if (from === to) return `${from}`;
  if (from === null) return `until ${to}`;
  if (to === null) return `from ${from}`;
  return `${from} to ${to}`;
}

export function plain(text: string): string {
  return text.normalize("NFD").replace(/[\u0300-\u036f]/g, "").toLowerCase().replace(/[^a-z0-9]+/g, " ").trim();
}

export function search(places: Place[], query: string): Place[] {
  const terms = plain(query).split(" ").filter(Boolean);
  if (!terms.length) return [];
  const scored: [number, Place][] = [];
  for (const place of places) {
    const name = plain([place.name, ...place.altNames].join(" "));
    const body = plain(place.quotes.map((q) => `${q.text} ${q.source} ${q.author ?? ""}`).join(" "));
    if (!terms.every((t) => name.includes(t) || body.includes(t))) continue;
    const inName = terms.filter((t) => name.includes(t)).length;
    scored.push([inName * 100 + (name.startsWith(terms[0]) ? 50 : 0) + Math.min(place.quotes.length, 20), place]);
  }
  return scored.sort((a, b) => b[0] - a[0] || a[1].name.localeCompare(b[1].name)).map(([, place]) => place);
}

export function miles(a: { lon: number; lat: number }, b: { lon: number; lat: number }): number {
  const rad = Math.PI / 180;
  const x = (b.lon - a.lon) * rad * Math.cos(((a.lat + b.lat) / 2) * rad);
  const y = (b.lat - a.lat) * rad;
  return Math.hypot(x, y) * 3958.8;
}

export function nearest(places: Place[], to: Place, count: number): [number, Place][] {
  return places
    .filter((p) => p.id !== to.id)
    .map((p): [number, Place] => [miles(to, p), p])
    .sort((a, b) => a[0] - b[0])
    .slice(0, count);
}

export function credit(q: Quote): string {
  const page = q.page ? `p. ${q.page}` : null;
  return [q.author, q.publisher === q.source ? null : q.publisher, q.year, page].filter(Boolean).join(", ");
}

export function mapFor<T extends { year: number }>(maps: T[], year: number): T | null {
  if (!maps.length) return null;
  const sorted = [...maps].sort((a, b) => a.year - b.year);
  return sorted.filter((m) => m.year <= year).at(-1) ?? sorted[0];
}

const MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];

export function season(dates: string | undefined): string {
  if (!dates) return "";
  if (dates === "01/01-12/31") return "All year";
  return dates.replace(/(\d\d)\/(\d\d)-(\d\d)\/(\d\d)/g, (_, m, d, n, e) => `${MONTHS[m - 1]} ${Number(d)} to ${MONTHS[n - 1]} ${Number(e)}`);
}

export function vehicles(veh: string | undefined): string {
  return { all: "All vehicles", highway_legal: "Highway legal", closed: "Closed" }[veh ?? ""] ?? "";
}

const VAGUE = new Set(["other", "landmark", "conflict", "botanical", "valley"]);
const SAME: Record<string, string[]> = {
  peak: ["mountain", "mount"], reservation: ["rancheria"], memorial: ["grave", "fatality", "crosses", "overlook"], campground: ["camp", "camping"],
  mill: ["smelter"], river: ["creek"], mine: ["prospect", "manganese"], dam: ["reservoir"], lake: ["ponds"], railroad: ["railway"],
  homestead: ["ranch"], road: ["highway"], "guard-station": ["center", "camp"], "ranger-station": ["headquarters"], cemetery: ["graveyard"], wilderness: ["primitive"],
};
const GENERIC = new Set(["trail", "camp", "springs", "spring", "creek", "mountain", "mount", "river", "lake", "valley", "station", "ranger", "fire", "forest", "national", "reservation", "dam", "farm", "road", "saint", "and", "the", "of"]);

export function subheading(name: string, kind: string, label: string): string {
  const said = plain(name).split(" ");
  const repeats = [...plain(label).split(" "), ...(SAME[kind] ?? [])].some((word) => said.some((s) => s.startsWith(word)));
  return VAGUE.has(kind) || repeats ? "" : label;
}

export function otherNames(name: string, altNames: string[]): string[] {
  const telling = plain(name).split(" ").filter((word) => word.length > 2 && !GENERIC.has(word));
  return altNames.filter((alt) => plain(alt) !== plain(name) && !telling.some((word) => plain(alt).replaceAll(" ", "").includes(word)));
}
