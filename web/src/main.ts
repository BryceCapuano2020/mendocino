import "@fontsource/libre-franklin/400.css";
import "@fontsource/libre-franklin/600.css";
import "@fontsource/old-standard-tt/400.css";
import "@fontsource/old-standard-tt/400-italic.css";
import "@fontsource/old-standard-tt/700.css";
import "maplibre-gl/dist/maplibre-gl.css";
import "./page.css";
import * as maplibre from "maplibre-gl";
import workerUrl from "maplibre-gl/dist/maplibre-gl-worker.mjs?worker&url";
import type { GeoJSONSource, MapGeoJSONFeature } from "maplibre-gl";
import { Protocol } from "pmtiles";
import { altitudeAt } from "./altitude.ts";
import { burnTitle, LAND, ownerOf, SEVERITY, verdict, type Ground } from "./camping.ts";
import { h } from "./dom.ts";
import { drawPlaceIcons, iconId } from "./icons.ts";
import { drawNeatline } from "./neatline.ts";
import { ALL_YEARS, mapFor, search, season, span, standing, type Place, vehicles } from "./places.ts";
import { placement } from "./reveal.ts";
import { addAltitude, featureSheet, groundSheet, listSheet, placeButton, placeSheet, type Row } from "./sheet.ts";
import { LAND_LAYERS, mapStyle, TOGGLES } from "./style.ts";
import { readSettings, viewOf } from "./settings.ts";
import { allSubjects, inkOf, setSubjects } from "./subjects.ts";
import { tileUrl } from "./tiles.ts";
import { Timeline, type OldMap } from "./timeline.ts";

const el = <T extends Element = HTMLElement>(id: string) => document.getElementById(id) as unknown as T;
const hash = new URLSearchParams(location.hash.slice(1));
const settings = readSettings();
const tiles = (file: string) => tileUrl(settings.tiles[file], document.baseURI);
const STRENGTH = { present: 1, undated: 0.8, past: 0.38, future: 0 };

setSubjects(settings.subjects);
maplibre.setWorkerUrl(workerUrl);
maplibre.addProtocol("pmtiles", new Protocol().tile);
const map = new maplibre.Map({
  container: "map", style: mapStyle(settings, document.baseURI), hash: "map", ...viewOf(settings.area), maxZoom: 17, attributionControl: false,
});
map.addControl(new maplibre.ScaleControl({ unit: "imperial", maxWidth: 160 }), "bottom-left");
map.addControl(new maplibre.NavigationControl({ visualizePitch: true }), "top-right");
map.addControl(new maplibre.AttributionControl({ compact: false, customAttribution: `© ${settings.credits.join(", ")}` }), "bottom-right");
drawNeatline(map, el<SVGSVGElement>("neatline"));
drawPlaceIcons(map);

let places: Place[] = [];
let chosen: Place | null = null;
let shownMap: OldMap | null = null;
let fade = 0;
let landOn = false;
const { oldMaps, burns, rules } = settings;
const offSubjects = new Set<string>();

const timeline = new Timeline(el("timeline"), settings.firstYear, () => refresh(), (strength) => { fade = strength; refreshOldMap(); });

const visible = () => places.filter((p) => p.subjects.some((s) => !offSubjects.has(s)) && standing(p, timeline.value) !== "future");
const source = (id: string) => map.getSource(id) as GeoJSONSource;
const point = (p: Place, properties: object): GeoJSON.Feature => ({ type: "Feature", geometry: { type: "Point", coordinates: [p.lon, p.lat] }, properties });
const remember = (key: string, value: string | null) => {
  const params = new URLSearchParams(location.hash.slice(1));
  if (value) params.set(key, value); else params.delete(key);
  history.replaceState(null, "", `#${params.toString().replaceAll("%2F", "/")}`);
};

function refresh(): void {
  const list = visible();
  const year = timeline.value;
  source("places").setData({
    type: "FeatureCollection",
    features: list.map((p) => {
      const subject = p.subjects.find((s) => !offSubjects.has(s)) ?? p.subjects[0];
      return point(p, { id: p.id, name: p.name, ink: inkOf(subject), icon: iconId(p.kind, subject, p.precision), strength: STRENGTH[standing(p, year)], order: -p.quotes.length });
    }),
  });
  if (map.getLayer("fire-fill")) showFires(year);
  remember("year", year >= ALL_YEARS ? null : String(year));
  refreshOldMap();
  refreshIndex();
}

function showFires(year: number): void {
  const burned = year >= ALL_YEARS ? true : ["<=", ["get", "year"], year];
  for (const id of ["fire-fill", "fire-line"]) map.setFilter(id, burned as never);
  map.setFilter("fire-label", ["all", burned, ["to-boolean", ["get", "name"]], [">=", ["get", "acres"], ["step", ["zoom"], 20000, 10, 4000, 11, 500, 12, 0]]] as never);
  map.setPaintProperty("fire-fill", "fill-opacity", year >= ALL_YEARS ? 0.1 : ["interpolate", ["linear"], ["-", year, ["get", "year"]], 0, 0.45, 3, 0.2, 15, 0.05]);
}

function refreshOldMap(): void {
  const next = mapFor(oldMaps, timeline.value >= ALL_YEARS ? 1 : timeline.value);
  if (shownMap && shownMap !== next && map.getLayer("old-map")) { map.removeLayer("old-map"); map.removeSource("old-map"); }
  shownMap = next;
  timeline.showMap(next, fade > 0);
  if (!next) return;
  if (!map.getSource("old-map")) {
    map.addSource("old-map", { type: "raster", tileSize: 256, url: tiles(next.id) });
    map.addLayer({ id: "old-map", type: "raster", source: "old-map", paint: { "raster-fade-duration": 0 } }, "edge");
  }
  map.setLayoutProperty("old-map", "visibility", fade > 0 ? "visible" : "none");
  map.setPaintProperty("old-map", "raster-opacity", fade);
}

function refreshIndex(): void {
  const query = el<HTMLInputElement>("search").value.trim();
  const bounds = map.getBounds();
  const found = query ? search(places, query) : visible().filter((p) => bounds.contains([p.lon, p.lat]));
  el("index").replaceChildren(
    h("h3", {}, query ? "Found" : "In view", h("small", {}, String(found.length))),
    h("ul", { className: "list" }, ...found.slice(0, 400).map((p) => h("li", {}, placeButton(p, choose, span(p))))));
}

function openSheet(nodes: Node[], at: { lon: number; lat: number }, altitude = true): void {
  el("sheet").replaceChildren(...nodes);
  if (altitude && settings.tiles.dem) altitudeAt(tiles("dem"), at.lon, at.lat).then((value) => {
    if (value && nodes[0].isConnected) addAltitude(el("sheet"), value);
  });
  el("sheet").hidden = false;
  el("sheet").scrollTop = 0;
  reveal(at);
}

function reveal({ lon, lat }: { lon: number; lat: number }): void {
  const { clientWidth: width, clientHeight: height } = map.getContainer();
  const move = placement(map.project([lon, lat]), { width, height }, el("sheet").offsetWidth, map.getZoom());
  if (move) map.easeTo({ center: [lon, lat], ...move, duration: 350 });
}

function close(): void {
  chosen = null;
  el("sheet").hidden = true;
  source("chosen").setData({ type: "FeatureCollection", features: [] });
  remember("place", null);
}

function choose(place: Place): void {
  chosen = place;
  openSheet(placeSheet(place, places, choose, close), place, place.precision !== "area" && !place.ft);
  source("chosen").setData({ type: "FeatureCollection", features: [point(place, {})] });
  remember("place", place.id);
}

const ROAD_CLASS: Record<string, string> = { highway: "Highway", paved: "Paved road", gravel: "Gravel road", dirt: "Dirt road", track: "Track" };
const ORIGIN: Record<string, string> = { osm: "OSM", usfs: "USFS", blm: "BLM", both: "OSM, USFS" };

function describe(f: MapGeoJSONFeature, ground: Ground | null, at: string): Node[] {
  const p = f.properties;
  const title = p.name ?? p.ref ?? "Unnamed";
  const shared: Row[] = [["Land", ground && ownerOf(ground)], ["Camping", ground && verdict(ground, rules)], ["Position", at], ["Source", ORIGIN[p.src] ?? p.src]];
  if (f.sourceLayer === "road") return featureSheet(title, ROAD_CLASS[p.cls] ?? "Road", [["Number", p.ref], ["Surface", String(p.surface ?? "").replaceAll("_", " ").replace(/native|ground|earth/, "dirt")], ["Vehicles", vehicles(p.veh)], ["Open", p.veh === "closed" ? "" : season(p.season)], ...shared], close);
  if (f.sourceLayer === "trail") return featureSheet(title, "Trail", [["Number", p.ref], ["Use", p.use?.replaceAll(",", ", ")], ...shared], close);
  return featureSheet(title, "Fire", [["Year", p.year], ["Acres", p.acres && Number(p.acres).toLocaleString("en-US")], ["Cause", p.cause]], close);
}

function groundAt(x: number, y: number): Ground | null {
  const [land] = landOn ? map.queryRenderedFeatures([x, y], { layers: ["land"] }) : [];
  return land ? { kind: land.properties.kind, name: land.properties.name, state: land.properties.state, nearSite: map.queryRenderedFeatures([x, y], { layers: ["nocamp"] }).length > 0 } : null;
}

function openGround(x: number, y: number): void {
  const ground = groundAt(x, y);
  if (!ground) return close();
  const { lng, lat } = map.unproject([x, y]);
  chosen = null;
  remember("place", null);
  source("chosen").setData({ type: "FeatureCollection", features: [{ type: "Feature", properties: {}, geometry: { type: "Point", coordinates: [lng, lat] } }] });
  openSheet(groundSheet(ground, rules, `${lat.toFixed(4)}, ${lng.toFixed(4)}`, close), { lon: lng, lat });
}

const CLICKABLE = ["road-paved", "road-gravel", "road-dirt", "road-track", "road-closed", "trail", "fire-line"];
const near = (x: number, y: number, r: number): [[number, number], [number, number]] => [[x - r, y - r], [x + r, y + r]];

function buildLegend(): void {
  el("subjects").replaceChildren(...allSubjects().map((s) => {
    const count = places.filter((p) => p.subjects.includes(s.id)).length;
    const box = h("input", { type: "checkbox", checked: !offSubjects.has(s.id), onchange: () => { box.checked ? offSubjects.delete(s.id) : offSubjects.add(s.id); refresh(); } });
    return h("label", { style: `--ink:${s.ink}` }, box, h("span", {}, s.label), h("small", {}, String(count)));
  }));
  el("layers").replaceChildren(...TOGGLES.filter((t) => !settings.hide.includes(t.id) && t.layers.some((id) => map.getLayer(id))).map((t) => {
    const box = h("input", { type: "checkbox", checked: t.on, onchange: () => showLayers(t.layers, box.checked) });
    return h("label", {}, box, h("span", {}, t.label));
  }), settings.tiles.dem ? (() => {
    const box = h("input", { type: "checkbox", onchange: () => { map.setTerrain(box.checked ? { source: "dem", exaggeration: 1.3 } : null); map.easeTo({ pitch: box.checked ? 58 : 0, bearing: 0 }); } });
    return h("label", {}, box, h("span", {}, "Tilted view"));
  })() : "");
  buildGround();
}

const key = (items: { label: string; color: string }[]) => h("p", { className: "key" }, ...items.map((i) => h("span", { style: `--swatch:${i.color}` }, i.label)));

function buildGround(): void {
  const land = h("input", { type: "checkbox", checked: hash.has("land"), onchange: () => showLand(land.checked) });
  const landKey = key(LAND.filter((l) => settings.land.includes(l.id)));
  if (rules.some((r) => r.siteBuffer)) landKey.append(h("span", { className: "hatch" }, "No camping"));
  const showLand = (on: boolean) => {
    landOn = on;
    landKey.hidden = !on;
    showLayers(LAND_LAYERS, on);
    showLayers(["land-over"], on && burn.value !== "");
    remember("land", on ? "1" : null);
  };
  const burn = h("select", { ariaLabel: "Burn severity", onchange: () => showBurn(burn.value) },
    h("option", { value: "" }, "Off"), h("option", { value: "latest" }, "Latest"),
    ...[...burns].reverse().map((b) => h("option", { value: String(b.year) }, burnTitle(b))));
  const burnKey = h("div", {});
  const showBurn = (which: string) => {
    if (map.getLayer("burn")) { map.removeLayer("burn"); map.removeSource("burn"); }
    if (which) {
      map.addSource("burn", { type: "raster", tileSize: 256, url: tiles(`burn-${which}`) });
      map.addLayer({ id: "burn", type: "raster", source: "burn", paint: { "raster-opacity": 0.8, "raster-resampling": "nearest", "raster-fade-duration": 0 } }, map.getLayer("land-over") ? "land-over" : "burn-slot");
    }
    const acres = burns.find((b) => String(b.year) === which)?.acres;
    burnKey.replaceChildren(...(which ? [key(SEVERITY.map((s, i) => ({ ...s, label: acres ? `${s.label}, ${acres[i].toLocaleString("en-US")} acres` : s.label })))] : []));
    showLayers(["land-over"], landOn && which !== "");
    remember("burn", which || null);
  };
  if (settings.tiles.land) el("ground").append(h("label", {}, land, h("span", {}, "Land ownership")), landKey);
  if (burns.length) el("ground").append(h("label", {}, h("span", {}, "Burn severity"), burn), burnKey);
  el("ground").hidden = !el("ground").childElementCount;
  burn.value = hash.get("burn") ?? "";
  showLand(land.checked && !!settings.tiles.land);
  showBurn(burn.value);
}

const showLayers = (layers: string[], on: boolean) => layers.filter((id) => map.getLayer(id)).forEach((id) => map.setLayoutProperty(id, "visibility", on ? "visible" : "none"));

let clickable: string[] = [];

map.once("style.load", async () => {
  const reply = await fetch(new URL(settings.places, document.baseURI)).catch(() => null);
  if (reply?.ok) places = await reply.json();
  else el("find").append(h("p", { role: "alert" }, "Places unavailable"));
  clickable = CLICKABLE.filter((id) => map.getLayer(id));
  buildLegend();
  timeline.load(places, oldMaps);
  TOGGLES.filter((t) => !t.on || settings.hide.includes(t.id)).forEach((t) => showLayers(t.layers, false));
  timeline.set(Number(hash.get("year")) || ALL_YEARS);
  const wanted = places.find((p) => p.id === hash.get("place"));
  if (wanted) choose(wanted);

  map.on("moveend", () => refreshIndex());
  map.on("mousemove", ({ point: { x, y } }) => {
    map.getCanvas().style.cursor = map.queryRenderedFeatures(near(x, y, 4), { layers: ["place", "place-dot", ...clickable] }).length ? "pointer" : "";
  });
  map.on("click", ({ point: { x, y } }) => {
    const ids = new Set(map.queryRenderedFeatures(near(x, y, 5), { layers: ["place", "place-dot"] }).map((f) => f.properties.id));
    const hits = places.filter((p) => ids.has(p.id));
    if (hits.length === 1) return choose(hits[0]);
    if (hits.length) return openSheet(listSheet(hits, choose, close), hits[0], false);
    const feature = [1, 3, 6].map((r) => map.queryRenderedFeatures(near(x, y, r), { layers: clickable })[0]).find(Boolean);
    if (!feature && landOn) return openGround(x, y);
    if (!feature) return chosen || !el("sheet").hidden ? close() : undefined;
    chosen = null;
    remember("place", null);
    source("chosen").setData({ type: "FeatureCollection", features: [] });
    const { lng, lat } = map.unproject([x, y]);
    openSheet(describe(feature, groundAt(x, y), `${lat.toFixed(4)}, ${lng.toFixed(4)}`), { lon: lng, lat });
  });
});

el<HTMLInputElement>("search").oninput = refreshIndex;
addEventListener("keydown", (e) => {
  if (e.key === "Escape") close();
  if (e.key === "/" && document.activeElement !== el("search")) { e.preventDefault(); el("search").focus(); }
});

if (import.meta.env.DEV) Object.assign(window, { map, timeline });
