import { existsSync, readFileSync, readdirSync } from "node:fs";

const [map, only] = process.argv.slice(2);
if (!map || !existsSync(`maps/${map}/map.json`)) { console.log("usage: node pipeline/check.mjs <map> [subject]"); process.exit(1); }
const [WEST, SOUTH, EAST, NORTH] = JSON.parse(readFileSync(`maps/${map}/map.json`, "utf8")).area;
const [folder, base, kept] = [`maps/${map}/places`, `raw/${map}/base`, `sources/${map}`];

const KINDS = new Set(readFileSync("docs/contract.md", "utf8").match(/^Kinds: (.+)\.$/m)[1].split(", "));
const LIMIT = { "public-domain": 120, open: 60, copyright: 14 };
const TYPES = new Set(["agency", "archive", "book", "newspaper", "wikipedia", "forum", "survey"]);
const PRECISION = new Set(["exact", "approximate", "area"]);
const flat = (s) => s.normalize("NFKC").replace(/[‘’ʼ]/g, "'").replace(/[“”]/g, '"').replace(/[‐-―]/g, "-").replace(/([a-z])[-\u00ad]\s+([a-z])/gi, "$1$2").replace(/\u00ad/g, "").replace(/\s+/g, " ").trim().toLowerCase();
const GARBLE = /[\u00ad^~|\\]|[a-z]- [a-z]|(?<![\p{L}\p{M}\d'’])[b-hj-z](?![\p{L}\p{M}\d]| ?[.,)])/u;
const words = (s) => s.split(/\s+/).filter((w) => /\w/.test(w)).length;
const year = (y) => y === null || (Number.isInteger(y) && y >= 1500 && y <= new Date().getFullYear());

const plain = (s) => s.normalize("NFD").replace(/[\u0300-\u036f'’]/g, "").toLowerCase().replace(/[^a-z0-9]+/g, " ").trim();
const official = new Set();
for (const file of readdirSync(base).filter((f) => /^(gnis_|usfs_recsite|usfs_trail)/.test(f) && f.endsWith(".geojson")))
  for (const { properties } of JSON.parse(readFileSync(`${base}/${file}`, "utf8")).features)
    for (const [key, value] of Object.entries(properties)) if (/name/i.test(key) && typeof value === "string") official.add(plain(value));
for (const { tags } of JSON.parse(readFileSync(`${base}/osm_points.json`, "utf8")).elements) if (tags?.name) official.add(plain(tags.name));
const addedWords = (name, texts) => {
  const parts = plain(name).split(" ");
  for (let size = parts.length; size > 0; size--)
    for (let at = 0; at + size <= parts.length; at++) {
      const phrase = parts.slice(at, at + size).join(" ");
      if (official.has(phrase) || texts.some((t) => ` ${t} `.includes(` ${phrase} `))) return parts.length - size;
    }
  return parts.length;
};

const errors = [];
const ids = new Set();
const captures = new Map();
let places = 0;
let quotes = 0;

const capture = (name) => {
  if (!captures.has(name)) {
    const path = `${kept}/${name.replace(/\.txt$/, "")}.txt`;
    captures.set(name, existsSync(path) ? flat(readFileSync(path, "utf8")) : null);
  }
  return captures.get(name);
};

for (const file of readdirSync(folder).filter((f) => f.endsWith(".json") && (!only || f === `${only}.json`))) {
  for (const p of JSON.parse(readFileSync(`${folder}/${file}`, "utf8"))) {
    places++;
    const bad = (m) => errors.push(`${file} ${p.id}: ${m}`);
    if (!p.id || ids.has(p.id)) bad("missing or repeated id");
    ids.add(p.id);
    if (!p.name) bad("no name");
    if (addedWords(p.name ?? "", (p.quotes ?? []).flatMap((q) => [plain(q.source ?? ""), plain(q.capture ? capture(q.capture) ?? "" : "")])) > 2) bad(`name has more than two words of ours: ${p.name}`);
    if (!KINDS.has(p.kind)) bad(`unknown kind ${p.kind}`);
    if (!(p.lon >= WEST && p.lon <= EAST && p.lat >= SOUTH && p.lat <= NORTH)) bad(`outside the area ${p.lon}, ${p.lat}`);
    if (!PRECISION.has(p.precision)) bad(`precision ${p.precision}`);
    if (!p.locationBasis) bad("no locationBasis");
    if (!year(p.from) || !year(p.to)) bad("year is not a number or null");
    if (p.fromIs !== undefined && (p.fromIs !== "first-mention" || !p.from)) bad("fromIs is only first-mention, with a from year");
    if (!p.fromIs && /attested|listed as|account of/i.test(p.dateBasis ?? "")) bad("dateBasis reads like a first mention, set fromIs");
    if (p.from && p.to && p.from > p.to) bad("ends before it starts");
    if (!p.quotes?.length) bad("no quote");
    const seen = new Set();
    for (const q of p.quotes ?? []) {
      quotes++;
      if (!LIMIT[q.rights]) bad(`rights ${q.rights}`);
      if (!TYPES.has(q.type)) bad(`type ${q.type}`);
      if (q.type === "forum" && q.rights !== "copyright") bad("forum quotes are copyright");
      if (!/^https?:\/\//.test(q.url ?? "")) bad("no url");
      if (!q.source) bad("no source title");
      if (words(q.text ?? "") > LIMIT[q.rights]) bad(`${words(q.text)} words, limit ${LIMIT[q.rights]}`);
      if (q.rights === "copyright" && seen.has(q.url)) bad(`second copyright quote from ${q.url}`);
      seen.add(q.url);
      const slip = (q.text ?? "").replace(/['’][a-z]\b/g, "").match(GARBLE);
      if (slip) bad(`looks like a scan error near "${q.text.slice(Math.max(0, slip.index - 15), slip.index + 15)}"`);
      const text = q.capture ? capture(q.capture) : null;
      if (text === null) bad(`no capture ${q.capture}`);
      else for (const part of (q.text ?? "").split(/\s*…\s*/).filter(Boolean)) if (!text.includes(flat(part))) bad(`not in ${q.capture}: "${part.slice(0, 60)}"`);
    }
  }
}
console.log(`${places} places, ${quotes} quotes, ${errors.length} errors`);
if (errors.length) { console.log(errors.slice(0, 60).join("\n")); process.exit(1); }
