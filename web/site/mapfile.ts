import { existsSync, readdirSync, readFileSync } from "node:fs";
import type { Burn, Rule } from "../src/camping.ts";
import { LAND } from "../src/camping.ts";
import type { Area } from "../src/settings.ts";
import type { Subject } from "../src/subjects.ts";
import type { OldMap } from "../src/timeline.ts";
import { mergePlaces, type RawPlace } from "./merge.ts";

export type MapFile = {
  title: string[];
  published: boolean;
  area: Area;
  firstYear: number;
  forests: string[];
  rules: string[];
  fires: "calfire" | "nifc";
  holdings?: "cpad";
  hide?: string[];
  peakFeet?: number[];
  layers: string[];
  subjects: Subject[];
  credits: string[];
};

export const LAYER_TILES: Record<string, string[]> = {
  base: ["base"], fires: ["fires"], land: ["land"], burn: [], contours: ["contours"], relief: ["relief"], dem: ["dem"], forest: ["forest"], oldmaps: [],
};
const RESERVED = new Set(["assets", "data", "tiles", "glyphs", "home", "main", "index"]);
const FIELDS = new Set(["title", "published", "area", "firstYear", "forests", "rules", "fires", "holdings", "hide", "peakFeet", "layers", "subjects", "credits"]);
const KINDS = new Set(LAND.map((l) => l.id));
const SLUG = /^[a-z0-9]+(-[a-z0-9]+)*$/;
const words = (text: string) => (text.match(/[A-Za-z][A-Za-z'’]+/g) ?? []).length;
const texts = (value: unknown): value is string[] => Array.isArray(value) && value.every((v) => typeof v === "string" && v.trim() !== "");

const json = <T>(path: string, otherwise?: T): T => {
  if (!existsSync(path)) { if (otherwise !== undefined) return otherwise; throw new Error(`${path} is missing`); }
  try { return JSON.parse(readFileSync(path, "utf8")); } catch (error) { throw new Error(`${path}: ${(error as Error).message}`); }
};

export function mapFileErrors(id: string, file: MapFile): string[] {
  const errors: string[] = [];
  const need = (ok: boolean, message: string) => { if (!ok) errors.push(message); };
  need(SLUG.test(id) && !RESERVED.has(id), `"${id}" cannot be a folder name here`);
  for (const key of Object.keys(file)) need(FIELDS.has(key), `unknown field ${key}`);
  need(texts(file.title) && file.title.length > 0, "title is a list of lines");
  need(typeof file.published === "boolean", "published is true or false");
  const area = Array.isArray(file.area) && file.area.length === 4 && file.area.every(Number.isFinite) ? file.area : null;
  need(area !== null, "area is [west, south, east, north]");
  if (area) {
    const [w, s, e, n] = area;
    need(w >= -180 && e <= 180 && s >= -85 && n <= 85 && w < e && s < n, "area is not west, south, east, north in degrees");
    need(Math.max(e - w, n - s) <= 2.5 && (e - w) * (n - s) <= 3, "area is larger than 3 square degrees or 2.5 on a side");
    const lower48 = w >= -125 && e <= -66 && s >= 24 && n <= 50;
    for (const layer of ["forest", "burn"]) need(lower48 || !file.layers?.includes(layer), `${layer} only covers the lower 48 states`);
    need(e - w >= 0.05 && n - s >= 0.05, "area is smaller than 0.05 degrees");
  }
  need(Number.isInteger(file.firstYear) && file.firstYear >= 1500 && file.firstYear < new Date().getFullYear() - 20, "firstYear is a year");
  need(texts(file.forests), "forests is a list of names");
  need(texts(file.rules), "rules is a list of files in rules/");
  need(["calfire", "nifc"].includes(file.fires), "fires is calfire or nifc");
  need(file.holdings === undefined || file.holdings === "cpad", "holdings is cpad, for California");
  need(file.peakFeet === undefined || file.peakFeet.length === 4 && file.peakFeet.every((ft, i, all) => i === 0 || ft < all[i - 1]), "peakFeet is four falling heights");
  need(texts(file.layers) && file.layers.includes("base"), "layers needs base");
  for (const layer of texts(file.layers) ? file.layers : []) need(layer in LAYER_TILES, `unknown layer ${layer}`);
  need(texts(file.credits) && file.credits.length > 0, "credits is a list of sources");
  need(Array.isArray(file.subjects) && file.subjects.length > 0, "subjects is empty");
  const seen = new Set<string>();
  for (const s of Array.isArray(file.subjects) ? file.subjects : []) {
    need(SLUG.test(s.id ?? "") && !seen.has(s.id), `subject id ${s.id}`);
    seen.add(s.id);
    need(words(s.label ?? "") > 0 && words(s.label) <= 2, `subject label "${s.label}" is one or two words`);
    need(/^#[0-9a-f]{6}$/.test(s.ink ?? ""), `subject ink ${s.ink}`);
  }
  return errors;
}

export function ruleErrors(name: string, rule: Rule): string[] {
  const errors: string[] = [];
  const need = (ok: boolean, message: string) => { if (!ok) errors.push(`rules/${name}: ${message}`); };
  need(KINDS.has(rule.kind), `kind ${rule.kind}`);
  need(rule.kind === "blm" || !!rule.name, "names no unit, so it would cover every unit of its kind");
  need(rule.kind !== "blm" || /^\d\d$/.test(rule.state ?? ""), "a BLM rule needs its state's two digit Census number");
  need(typeof rule.dispersed === "boolean", "dispersed is true or false");
  need(/^\d{4}-\d\d-\d\d$/.test(rule.checked ?? "") && Date.parse(rule.checked) <= Date.now(), "checked is the day it was read");
  need(!rule.siteBuffer || rule.siteBuffer.miles > 0, "siteBuffer needs miles");
  for (const [label, value] of rule.rows) need(words(label) <= 2 && words(value) <= 2, `"${label}: ${value}" is over two words`);
  for (const [label, url] of rule.links) need(words(label) <= 2 && url.startsWith("https://"), `link "${label}"`);
  for (const q of rule.quotes) need(!!q.text && !!q.source && q.url?.startsWith("https://"), "a quote needs text, source and url");
  return errors;
}

export function loadMap(root: string, id: string) {
  const home = `${root}/maps/${id}`;
  const file = json<MapFile>(`${home}/map.json`);
  const errors = mapFileErrors(id, file);
  if (errors.length) throw new Error(`maps/${id}/map.json: ${errors.join("; ")}`);

  const rules = file.rules.map((name) => json<Rule>(`${root}/rules/${name}.json`));
  errors.push(...rules.flatMap((rule, i) => ruleErrors(file.rules[i], rule)));

  const listed = file.subjects.map((s) => s.id);
  const kept = existsSync(`${home}/places`) ? readdirSync(`${home}/places`).filter((f) => f.endsWith(".json")).map((f) => f.slice(0, -5)) : [];
  for (const extra of kept.filter((s) => !listed.includes(s))) errors.push(`places/${extra}.json is not a listed subject`);
  const subjects = listed.map((s): [string, RawPlace[]] => [s, json<RawPlace[]>(`${home}/places/${s}.json`, [])]);
  const all = subjects.flatMap(([, places]) => places);
  const ids = new Set(all.map((p) => p.id));
  if (ids.size !== all.length) errors.push(`repeated place id ${all.find((p, i) => all.findIndex((q) => q.id === p.id) !== i)?.id}`);
  const same = json<string[][]>(`${home}/same.json`, []);
  const cuts = json<Record<string, string[]>>(`${home}/cuts.json`, {});
  for (const ref of [...same.flat(), ...Object.values(cuts).flat()]) if (!ids.has(ref)) errors.push(`same.json or cuts.json names ${ref}, which is not a place`);
  const [w, s, e, n] = file.area;
  for (const p of all) if (!(p.lon >= w && p.lon <= e && p.lat >= s && p.lat <= n)) errors.push(`${p.id} is outside the area`);
  const places = mergePlaces({ subjects, same, cuts, peaks: json(`${home}/peaks.json`, {}) }, (s + n) / 2);

  const oldMaps = file.layers.includes("oldmaps") ? json<OldMap[]>(`${home}/oldmaps.json`, []) : [];
  const burns = file.layers.includes("burn") ? json<Burn[]>(`${home}/burns.json`, []) : [];
  const land = file.layers.includes("land") ? json<string[]>(`${home}/land.json`, []) : [];
  for (const kind of land) if (!KINDS.has(kind)) errors.push(`land.json has unknown kind ${kind}`);
  const wanted = [...file.layers.flatMap((l) => LAYER_TILES[l]), ...oldMaps.map((m) => m.id), ...(burns.length ? ["burn-latest", ...burns.map((b) => `burn-${b.year}`)] : [])];
  const held = existsSync(`${home}/tiles`) ? readdirSync(`${home}/tiles`).filter((f) => f.endsWith(".pmtiles")).map((f) => f.slice(0, -8)) : [];
  for (const name of wanted.filter((t) => !held.includes(t))) errors.push(`tiles/${name}.pmtiles is missing`);
  for (const name of held.filter((t) => !wanted.includes(t))) errors.push(`tiles/${name}.pmtiles is not used`);
  if (errors.length) throw new Error(`maps/${id}: ${errors.slice(0, 20).join("; ")}`);
  return { id, home, file, rules, places, oldMaps, burns, land, tiles: wanted };
}

export type LoadedMap = ReturnType<typeof loadMap>;

export function isPublished(root: string, id: string): boolean {
  const { published } = json<MapFile>(`${root}/maps/${id}/map.json`);
  if (typeof published !== "boolean") throw new Error(`maps/${id}/map.json: published is true or false`);
  return published;
}

export const mapIds = (root: string) => readdirSync(`${root}/maps`, { withFileTypes: true }).filter((d) => d.isDirectory() && existsSync(`${root}/maps/${d.name}/map.json`)).map((d) => d.name).sort();
