import { readFileSync } from "node:fs";
import type { Area } from "../src/settings.ts";
import { escape } from "./generate.ts";
import type { LoadedMap } from "./mapfile.ts";

type State = { name: string; rings: [number, number][][] };

const HEIGHT = 1000;
const LEAST = 26;

const union = (a: Area, b: Area): Area => [Math.min(a[0], b[0]), Math.min(a[1], b[1]), Math.max(a[2], b[2]), Math.max(a[3], b[3])];
const boundsOf = (points: [number, number][]): Area => points.reduce<Area>((b, [x, y]) => union(b, [x, y, x, y]), [180, 90, -180, -90]);
const meets = (a: Area, b: Area) => a[0] < b[2] && b[0] < a[2] && a[1] < b[3] && b[1] < a[3];

function indexSheet(states: State[], maps: LoadedMap[]): string {
  const areas = maps.map((m) => m.file.area);
  const rings = states.flatMap((s) => s.rings.map((ring) => ({ ring, bounds: boundsOf(ring) })));
  const home = rings.filter((r) => areas.some((a) => meets(r.bounds, a)));
  const [w, s, e, n] = [...areas, ...home.map((r) => r.bounds)].reduce(union);
  const middle = Math.cos((((s + n) / 2) * Math.PI) / 180);
  const scale = HEIGHT / (n - s + 1);
  const x = (lon: number) => Math.round((lon - w + 0.6) * scale * middle * 10) / 10;
  const y = (lat: number) => Math.round((n - lat + 0.5) * scale * 10) / 10;
  const width = x(e + 0.6);
  const shown: Area = [w - 0.6, s - 0.5, e + 0.6, n + 0.5];
  const near = rings.filter((r) => meets(r.bounds, shown) && !home.includes(r));
  const land = [...near, ...home].map((r) => `<path${home.includes(r) ? ' class="home"' : ""} d="M${r.ring.map(([lon, lat]) => `${x(lon)} ${y(lat)}`).join("L")}Z"/>`);
  const sheets = maps.map((map, i) => {
    const [mw, ms, me, mn] = map.file.area;
    const [cx, cy] = [(x(mw) + x(me)) / 2, (y(mn) + y(ms)) / 2];
    const [bw, bh] = [Math.max(x(me) - x(mw), LEAST), Math.max(y(ms) - y(mn), LEAST)];
    return `<a href="./${map.id}/" data-map="${map.id}" aria-label="${escape(map.file.title.join(" "))}"><rect x="${cx - bw / 2}" y="${cy - bh / 2}" width="${bw}" height="${bh}"/><text x="${cx}" y="${cy + 7}">${i + 1}</text></a>`;
  });
  return `<svg id="index-sheet" viewBox="0 0 ${width} ${HEIGHT}" role="group" aria-label="Map areas"><g class="states">${land.join("")}</g>${sheets.join("")}</svg>`;
}

export function homePage(root: string, site: { title: string; formerHome: string }, maps: LoadedMap[]): string {
  const states = JSON.parse(readFileSync(`${root}/web/site/data/states.json`, "utf8")) as State[];
  const onlyMap = maps.length === 1 ? maps[0].id : null;
  const former = maps.some((m) => m.id === site.formerHome) ? site.formerHome : null;
  const forward = onlyMap
    ? `location.replace("./${onlyMap}/" + location.hash);`
    : former ? `if (/[#&](map|place|year|land|burn)=/.test(location.hash)) location.replace("./${former}/" + location.hash);` : "";
  const items = maps.map((map, i) => `<li><a href="./${map.id}/" data-map="${map.id}"><b>${i + 1}</b><span>${escape(map.file.title.join(" "))}</span><small>${map.places.length}</small></a></li>`);
  const fills: Record<string, string> = { TITLE: escape(site.title), FORWARD: forward, LIST: items.join(""), SHEET: indexSheet(states, maps) };
  return readFileSync(`${root}/web/home.html`, "utf8").replace(/%([A-Z]+)%/g, (_, key: string) => fills[key]);
}
