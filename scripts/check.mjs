import { existsSync, readFileSync, readdirSync } from "node:fs";

const KINDS = new Set(readFileSync("docs/contract.md", "utf8").match(/^Kinds: (.+)\.$/m)[1].split(", "));
const LIMIT = { "public-domain": 120, open: 60, copyright: 14 };
const TYPES = new Set(["agency", "archive", "book", "newspaper", "wikipedia", "forum", "survey"]);
const PRECISION = new Set(["exact", "approximate", "area"]);
const flat = (s) => s.normalize("NFKC").replace(/[‘’ʼ]/g, "'").replace(/[“”]/g, '"').replace(/[‐-―]/g, "-").replace(/([a-z])[-\u00ad]\s+([a-z])/gi, "$1$2").replace(/\u00ad/g, "").replace(/\s+/g, " ").trim().toLowerCase();
const GARBLE = /[\u00ad^~|\\]|[a-z]- [a-z]|(?<![\p{L}\p{M}\d'’])[b-hj-z](?![\p{L}\p{M}\d]| ?[.,)])/u;
const words = (s) => s.split(/\s+/).filter((w) => /\w/.test(w)).length;
const year = (y) => y === null || (Number.isInteger(y) && y >= 1500 && y <= 2026);

const only = process.argv[2];
const errors = [];
const ids = new Set();
const captures = new Map();
let places = 0;
let quotes = 0;

const capture = (name) => {
  if (!captures.has(name)) {
    const path = `sources/${name.replace(/\.txt$/, "")}.txt`;
    captures.set(name, existsSync(path) ? flat(readFileSync(path, "utf8")) : null);
  }
  return captures.get(name);
};

for (const file of readdirSync("data/places").filter((f) => f.endsWith(".json") && (!only || f === `${only}.json`))) {
  for (const p of JSON.parse(readFileSync(`data/places/${file}`, "utf8"))) {
    places++;
    const bad = (m) => errors.push(`${file} ${p.id}: ${m}`);
    if (!p.id || ids.has(p.id)) bad("missing or repeated id");
    ids.add(p.id);
    if (!p.name) bad("no name");
    if (!KINDS.has(p.kind)) bad(`unknown kind ${p.kind}`);
    if (!(p.lon >= -123.4 && p.lon <= -122.35 && p.lat >= 38.9 && p.lat <= 40.32)) bad(`outside the area ${p.lon}, ${p.lat}`);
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
