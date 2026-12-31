import { createHash } from "node:crypto";
import { constants, copyFileSync, cpSync, mkdirSync, readFileSync, rmSync, statSync, writeFileSync } from "node:fs";
import type { Settings } from "../src/settings.ts";
import { homePage } from "./home.ts";
import { isPublished, loadMap, mapIds, type LoadedMap } from "./mapfile.ts";

const MOST_BYTES = 950_000_000;

type Site = { title: string; formerHome: string };
export type Generated = { pages: Record<string, string>; root: string; publicDir: string };

const stamp = (data: Buffer | string) => createHash("sha256").update(data).digest("hex").slice(0, 10);
export const escape = (text: string) => text.replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" })[c]!);
const inScript = (value: unknown) => JSON.stringify(value).replaceAll("<", "\\u003c");

function publish(map: LoadedMap, publicDir: string): Settings {
  mkdirSync(`${publicDir}/tiles/${map.id}`, { recursive: true });
  mkdirSync(`${publicDir}/data/${map.id}`, { recursive: true });
  const tiles = Object.fromEntries(map.tiles.map((name) => {
    const from = `${map.home}/tiles/${name}.pmtiles`;
    const to = `tiles/${map.id}/${name}.${stamp(readFileSync(from))}.pmtiles`;
    copyFileSync(from, `${publicDir}/${to}`, constants.COPYFILE_FICLONE);
    return [name, `../${to}`];
  }));
  const text = JSON.stringify(map.places);
  const places = `data/${map.id}/places.${stamp(text)}.json`;
  writeFileSync(`${publicDir}/${places}`, text);
  const { title, area, firstYear, subjects, credits } = map.file;
  return {
    id: map.id, title, area, firstYear, subjects, credits, tiles, places: `../${places}`, hide: map.file.hide ?? [], burns: map.burns, land: map.land,
    oldMaps: map.oldMaps.map(({ id, year, title, url, errorMeters, sheets }) => ({ id, year, title, url, errorMeters, sheets: sheets.map((s) => ({ year: s.year })) })),
    rules: map.rules.map(({ kind, name, state, dispersed, siteBuffer, rows, checked, quotes, links }) => ({ kind, name, state, dispersed, siteBuffer: siteBuffer && { miles: siteBuffer.miles }, rows, checked, quotes, links })),
  };
}

export function generate(root: string, out: string, drafts: boolean, most = MOST_BYTES): Generated {
  const maps = mapIds(root).flatMap((id) => {
    if (isPublished(root, id)) return [loadMap(root, id)];
    if (!drafts) return [];
    try { return [loadMap(root, id)]; } catch (error) { console.warn(`draft left out. ${(error as Error).message}`); return []; }
  });
  if (!maps.length) throw new Error("no published map");
  const bytes = maps.flatMap((m) => m.tiles.map((t) => statSync(`${m.home}/tiles/${t}.pmtiles`).size)).reduce((a, b) => a + b, 0);
  if (bytes > most) throw new Error(`map files take ${Math.round(bytes / 1e6)} MB, more than GitHub Pages can hold`);
  const site = JSON.parse(readFileSync(`${root}/maps/site.json`, "utf8")) as Site;
  const [pagesDir, publicDir] = [`${out}/pages`, `${out}/public`];
  rmSync(out, { recursive: true, force: true });
  mkdirSync(pagesDir, { recursive: true });
  mkdirSync(publicDir, { recursive: true });
  cpSync(`${root}/web/glyphs`, `${publicDir}/glyphs`, { recursive: true });
  for (const entry of ["main", "home"]) writeFileSync(`${pagesDir}/${entry}.ts`, `import "../../src/${entry}.ts";\n`);

  const template = readFileSync(`${root}/web/map.html`, "utf8");
  const pages: Record<string, string> = { home: `${pagesDir}/index.html` };
  for (const map of maps) {
    const settings = publish(map, publicDir);
    const filled: Record<string, string> = {
      TITLE: escape(settings.title.join(" ")), HEADING: settings.title.map(escape).join("<br />"),
      HOME: maps.length > 1 ? `<a id="home" href="../">‹ ${escape(site.title)}</a>` : "",
      PLACES: settings.places, SETTINGS: inScript(settings),
    };
    mkdirSync(`${pagesDir}/${map.id}`);
    pages[map.id] = `${pagesDir}/${map.id}/index.html`;
    writeFileSync(pages[map.id], template.replace(/%([A-Z]+)%/g, (_, key: string) => filled[key]));
  }
  writeFileSync(pages.home, homePage(root, site, maps));
  return { pages, root: pagesDir, publicDir };
}
