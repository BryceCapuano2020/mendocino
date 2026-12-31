import assert from "node:assert/strict";
import { cpSync, existsSync, mkdirSync, mkdtempSync, readdirSync, readFileSync, rmSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { after, test } from "node:test";
import type { Settings } from "../src/settings.ts";
import { generate } from "./generate.ts";
import { isPublished, loadMap, mapFileErrors, mapIds, ruleErrors, type MapFile } from "./mapfile.ts";

const repo = new URL("../../", import.meta.url).pathname.replace(/\/$/, "");
const made: string[] = [];
after(() => made.forEach((dir) => rmSync(dir, { recursive: true, force: true })));

const file: MapFile = {
  title: ["Test", "Forest"], published: true, area: [-114.4, 38.8, -114.05, 39.1], firstYear: 1850, forests: [], rules: [], fires: "nifc",
  layers: ["base"], subjects: [{ id: "native", label: "Native history", ink: "#6d2f63" }], credits: ["OpenStreetMap contributors"],
};
const place = { id: "native-a", name: "A", altNames: [], kind: "village", lon: -114.2, lat: 39, precision: "exact", locationBasis: "GNIS 1", from: null, to: null, quotes: [{ text: "</script>", source: "S", url: "https://example.test", capture: "secret" }] };

function world(maps: Record<string, Partial<MapFile>>): string {
  const root = mkdtempSync(`${tmpdir()}/maps-`);
  made.push(root);
  mkdirSync(`${root}/web/site/data`, { recursive: true });
  mkdirSync(`${root}/rules`);
  for (const path of ["web/map.html", "web/home.html", "web/glyphs", "web/site/data/states.json"]) cpSync(`${repo}/${path}`, `${root}/${path}`, { recursive: true });
  for (const [id, change] of Object.entries(maps)) {
    mkdirSync(`${root}/maps/${id}/tiles`, { recursive: true });
    mkdirSync(`${root}/maps/${id}/places`);
    writeFileSync(`${root}/maps/${id}/map.json`, JSON.stringify({ ...file, ...change }));
    writeFileSync(`${root}/maps/${id}/tiles/base.pmtiles`, `tiles of ${id}`);
    writeFileSync(`${root}/maps/${id}/places/native.json`, JSON.stringify([place]));
  }
  writeFileSync(`${root}/maps/site.json`, JSON.stringify({ title: "Map Index", formerHome: "one" }));
  return root;
}
const settingsOf = (page: string): Settings => JSON.parse(readFileSync(page, "utf8").match(/id="settings">(.*?)<\/script>/)![1]);
const build = (root: string, drafts = false) => generate(root, `${root}/out`, drafts);

test("every published map in this repository is sound", () => {
  for (const id of mapIds(repo).filter((m) => isPublished(repo, m))) assert.ok(loadMap(repo, id).places.length >= 0, id);
});

test("each map gets a page whose files all exist", () => {
  const root = world({ one: {}, two: { title: ["Second"] } });
  const { pages, publicDir } = build(root);
  assert.deepEqual(Object.keys(pages).sort(), ["home", "one", "two"]);
  for (const id of ["one", "two"]) {
    const settings = settingsOf(pages[id]);
    for (const path of [...Object.values(settings.tiles), settings.places]) assert.ok(existsSync(`${publicDir}/${id}/../${path.slice(3)}`) || existsSync(`${publicDir}/${path.slice(3)}`), path);
    assert.equal(settings.id, id);
  }
});

test("a file keeps its address until its contents change", () => {
  const root = world({ one: {}, two: {} });
  const before = { one: settingsOf(build(root).pages.one), two: settingsOf(build(root).pages.two) };
  writeFileSync(`${root}/maps/one/tiles/base.pmtiles`, "new tiles");
  const next = build(root).pages;
  assert.notEqual(settingsOf(next.one).tiles.base, before.one.tiles.base);
  assert.equal(settingsOf(next.one).places, before.one.places);
  assert.equal(settingsOf(next.two).tiles.base, before.two.tiles.base);
});

test("drafts stay out of a release", () => {
  const root = world({ one: {}, two: { published: false } });
  assert.deepEqual(Object.keys(build(root).pages).sort(), ["home", "one"]);
  assert.deepEqual(readdirSync(`${root}/out/public/tiles`), ["one"]);
  assert.ok(!readFileSync(build(root).pages.home, "utf8").includes("two"));
  assert.deepEqual(Object.keys(build(root, true).pages).sort(), ["home", "one", "two"]);
});

test("an unfinished draft never blocks the other maps", () => {
  const root = world({ one: {}, two: { published: false, layers: ["base", "relief"] } });
  assert.deepEqual(Object.keys(build(root).pages).sort(), ["home", "one"]);
  assert.deepEqual(Object.keys(build(root, true).pages).sort(), ["home", "one"]);
});

test("old links to the front page still reach their map", () => {
  const alone = readFileSync(build(world({ one: {} })).pages.home, "utf8");
  assert.match(alone, /location\.replace\("\.\/one\/" \+ location\.hash\)/);
  const many = readFileSync(build(world({ one: {}, two: {} })).pages.home, "utf8");
  assert.match(many, /if \(.*test\(location\.hash\)\) location\.replace\("\.\/one\/"/);
});

test("a map links back to the index only when there is one", () => {
  const link = /<a id="home" href="\.\.\/">.*Map Index<\/a>/;
  assert.match(readFileSync(build(world({ one: {}, two: {} })).pages.two, "utf8"), link);
  assert.ok(!readFileSync(build(world({ one: {} })).pages.one, "utf8").includes('id="home"'));
});

test("source text cannot break the page, and private notes stay private", () => {
  const root = world({ one: { title: ["<b>A</b>"] } });
  const { pages, publicDir } = build(root);
  assert.ok(!readFileSync(pages.one, "utf8").includes("<b>A"));
  const places = readFileSync(`${publicDir}/${settingsOf(pages.one).places.slice(3)}`, "utf8");
  assert.ok(!places.includes("secret"));
});

test("a broken map stops the build and says why", () => {
  const cases: [Partial<MapFile> | ((root: string) => void), RegExp][] = [
    [{ area: [-114.05, 38.8, -114.4, 39.1] }, /west, south, east, north/],
    [{ area: [-124, 38, -110, 39] }, /larger/],
    [{ layers: ["base", "lava"] }, /unknown layer lava/],
    [{ layers: ["base", "relief"] }, /relief\.pmtiles is missing/],
    [{ rules: ["nowhere"] }, /nowhere\.json is missing/],
    [{ subjects: [{ id: "native", label: "Far too many words", ink: "#000000" }] }, /one or two words/],
    [{ subjects: [{ id: "other", label: "Other", ink: "#000000" }] }, /native\.json is not a listed subject/],
    [{ area: [-114.15, 38.8, -114.05, 39.1] }, /native-a is outside/],
    [{ colour: "red" } as Partial<MapFile>, /unknown field colour/],
    [(root) => writeFileSync(`${root}/maps/one/tiles/stray.pmtiles`, ""), /stray\.pmtiles is not used/],
    [(root) => writeFileSync(`${root}/maps/one/cuts.json`, '{"x":["gone"]}'), /names gone/],
    [(root) => writeFileSync(`${root}/maps/one/places/native.json`, JSON.stringify([place, place])), /repeated place id native-a/],
    [(root) => writeFileSync(`${root}/maps/one/map.json`, "{"), /map\.json/],
  ];
  for (const [change, message] of cases) {
    const root = world({ one: typeof change === "function" ? {} : change });
    if (typeof change === "function") change(root);
    assert.throws(() => build(root), message);
  }
});

test("a site too large for its host is refused before release", () => {
  const root = world({ one: {} });
  assert.throws(() => generate(root, `${root}/out`, false, 5), /more than GitHub Pages can hold/);
});

test("folder names that clash with the site are refused", () => {
  for (const id of ["assets", "tiles", "home", "Two Words", "../up"]) assert.ok(mapFileErrors(id, file).length, id);
  assert.deepEqual(mapFileErrors("two-words", file), []);
});

test("layers that stop at the lower 48 are refused elsewhere", () => {
  const alaska = { ...file, area: [-150, 61, -149, 62] as MapFile["area"] };
  assert.deepEqual(mapFileErrors("a", alaska), []);
  assert.match(mapFileErrors("a", { ...alaska, layers: ["base", "forest", "burn"] }).join(), /forest only covers.*burn only covers/);
});

test("a BLM rule must say its state", () => {
  assert.match(ruleErrors("x", { kind: "blm", dispersed: true, rows: [], checked: "2026-01-01", quotes: [], links: [] }).join(), /needs its state/);
});

test("a forest rule must name its forest", () => {
  const rule = { kind: "nfs", dispersed: true, rows: [], checked: "2026-01-01", quotes: [], links: [] };
  assert.match(ruleErrors("x", rule).join(), /names no unit/);
  assert.match(ruleErrors("x", { ...rule, name: "A", rows: [["Three word label", "1"]] }).join(), /over two words/);
});
