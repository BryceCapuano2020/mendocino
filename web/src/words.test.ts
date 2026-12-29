import assert from "node:assert/strict";
import { readdirSync, readFileSync } from "node:fs";
import { test } from "node:test";

const LIMIT = 2;
const PROPER = [
  "Mendocino National Forest", "CC BY-SA 4.0", "Old Standard Regular", "Old Standard Italic", "Old Standard Bold",
  "© OpenStreetMap contributors, USDA Forest Service, USGS 3DEP, NLCD, BLM, CAL FIRE, MTBS",
];
const folder = new URL("./", import.meta.url);

function phrases(code: string): string[] {
  const withoutQuotes = code.replace(/\{ text: "(?:[^"\\]|\\.)*"/g, "");
  const literals = [...withoutQuotes.matchAll(/"((?:[^"\\\n]|\\.)*)"|`([^`]*)`/g)].map((m) => m[1] ?? m[2]);
  return literals.map((l) => l.replace(/\$\{[^}]*\}/g, " 0 "));
}

const isCode = (text: string) => /[<>{};=]|https?:|^\.|^[MmLlHhVvZzAaCc0-9 .,-]+$|\d+(px|%)|var\(|rgb\(/.test(text);
const wordCount = (text: string) => (text.match(/[A-Za-z][A-Za-z'’]+/g) ?? []).length;

export const tooLong = (code: string) =>
  phrases(code).filter((t) => !PROPER.includes(t) && !isCode(t) && t.includes(" ") && wordCount(t) > LIMIT);

test("no label in the map runs past two words", () => {
  const files = readdirSync(folder).filter((f) => f.endsWith(".ts") && !f.endsWith(".test.ts"));
  const found = files.flatMap((f) => tooLong(readFileSync(new URL(f, folder), "utf8")).map((t) => `${f}: ${t}`));
  assert.deepEqual(found, []);
});

test("the page itself holds no phrase past two words", () => {
  const page = readFileSync(new URL("../index.html", folder), "utf8");
  const labels = [...page.matchAll(/(?:aria-label|placeholder|title)="([^"]*)"|>([^<>]+)</g)].map((m) => (m[1] ?? m[2]).trim());
  assert.deepEqual(labels.filter((l) => !PROPER.includes(l) && wordCount(l) > LIMIT), []);
});

test("the check catches a padded label and allows a source quote", () => {
  assert.deepEqual(tooLong('h("p", {}, "Dispersed camping allowed, with limits")'), ["Dispersed camping allowed, with limits"]);
  assert.deepEqual(tooLong('{ text: "Dispersed camping is allowed on Public Lands", source: "BLM" }'), []);
});
