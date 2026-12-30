import type { ExpressionSpecification, LayerSpecification, StyleSpecification } from "maplibre-gl";
import { LAND } from "./camping.ts";
import { INK, PAPER } from "./subjects.ts";
import type { Area, Settings } from "./settings.ts";
import { tileUrl } from "./tiles.ts";

const REGULAR = ["Old Standard Regular"];
const ITALIC = ["Old Standard Italic"];
const BOLD = ["Old Standard Bold"];
const WATER = "#3f7391";
const CONTOUR = "#b0814f";
const ROAD = "#a63a24";

const zoom = (...stops: (number | ExpressionSpecification)[]): ExpressionSpecification =>
  ["interpolate", ["linear"], ["zoom"], ...stops] as unknown as ExpressionSpecification;
const is = (field: string, ...values: string[]): ExpressionSpecification => ["in", ["get", field], ["literal", values]];
const halo = { "text-halo-color": PAPER, "text-halo-width": 1.6 };

const OPEN: ExpressionSpecification = ["!=", ["get", "veh"], "closed"];
const MAIN_PAVED: ExpressionSpecification = ["all", is("cls", "paved", "highway"), ["any", ["has", "ref"], [">=", ["zoom"], 11]]];

export type Toggle = { id: string; label: string; on: boolean; layers: string[] };

const LAND_COLOR = ["match", ["get", "kind"], ...LAND.flatMap((o) => [o.id, o.color]), "#ffffff"] as unknown as string;
export const LAND_LAYERS = ["land", "land-line", "nocamp", "nocamp-line"];

export const TOGGLES: Toggle[] = [
  { id: "roads", label: "Roads", on: true, layers: ["road-case", "road-paved", "road-gravel", "road-dirt", "road-track", "road-label"] },
  { id: "closed", label: "Closed roads", on: true, layers: ["road-closed"] },
  { id: "vehicles", label: "Vehicle access", on: false, layers: ["road-vehicles"] },
  { id: "trails", label: "Trails", on: true, layers: ["trail", "trail-label"] },
  { id: "contours", label: "Contours", on: true, layers: ["contour", "contour-index", "contour-label"] },
  { id: "relief", label: "Relief", on: true, layers: ["relief"] },
  { id: "cover", label: "Trees 2021", on: true, layers: ["cover"] },
  { id: "wilderness", label: "Wilderness", on: true, layers: ["wilderness", "wilderness-line", "wilderness-label"] },
  { id: "plss", label: "Townships", on: false, layers: ["plss", "plss-label"] },
  { id: "sites", label: "Gates, fords", on: true, layers: ["site"] },
  { id: "fires", label: "Fire perimeters", on: false, layers: ["fire-fill", "fire-line", "fire-label"] },
];

const TILED = new Set(["base", "fires", "land", "contours", "forest", "relief", "dem"]);

const roadWidth = (scale: number) => zoom(7, 0.5 * scale, 10, 1.1 * scale, 13, 2.6 * scale, 16, 6 * scale);

const line = (id: string, source: string, layer: string, color: string, width: ExpressionSpecification | number, more: Record<string, unknown> = {}, filter?: ExpressionSpecification, minzoom = 0): LayerSpecification =>
  ({ id, type: "line", source, "source-layer": layer, minzoom, ...(filter && { filter }), layout: { "line-join": "round", "line-cap": "butt" }, paint: { "line-color": color, "line-width": width, ...more } }) as LayerSpecification;

const label = (id: string, layer: string, font: string[], size: ExpressionSpecification | number, color: string, layout: Record<string, unknown> = {}, filter?: ExpressionSpecification, minzoom = 0): LayerSpecification =>
  ({ id, type: "symbol", source: "base", "source-layer": layer, minzoom, ...(filter && { filter }), layout: { "text-field": ["get", "name"], "text-font": font, "text-size": size, "text-max-width": 7, ...layout }, paint: { "text-color": color, ...halo } }) as LayerSpecification;

const ranked = (base: number): ExpressionSpecification => [">=", ["zoom"], ["+", base, ["coalesce", ["get", "rank"], 3]]];

const ring = ([w, s, e, n]: Area) => [[w, s], [e, s], [e, n], [w, n], [w, s]];

const edge = ([w, s, e, n]: Area) => ({ type: "FeatureCollection", features: [
  { type: "Feature", properties: {}, geometry: { type: "Polygon", coordinates: [ring([w - 8, s - 8, e + 8, n + 8]), ring([w, s, e, n])] } },
  { type: "Feature", properties: {}, geometry: { type: "LineString", coordinates: ring([w, s, e, n]) } },
] }) as GeoJSON.FeatureCollection;

export function mapStyle({ area, tiles }: Pick<Settings, "area" | "tiles">, page: string): StyleSpecification {
  const vector = (file: string) => ({ type: "vector" as const, url: tileUrl(tiles[file] ?? "", page) });
  const raster = (file: string) => ({ type: "raster" as const, tileSize: 256, url: vector(file).url });
  const style: StyleSpecification = {
    version: 8,
    glyphs: new URL("../glyphs/", page).href + "{fontstack}/{range}.pbf",
    sources: {
      base: vector("base"),
      fires: vector("fires"),
      land: vector("land"),
      contours: vector("contours"),
      forest: vector("forest"),
      relief: raster("relief"),
      dem: { type: "raster-dem", encoding: "terrarium", tileSize: 256, url: vector("dem").url },
      edge: { type: "geojson", data: edge(area) },
      places: { type: "geojson", data: { type: "FeatureCollection", features: [] } },
      chosen: { type: "geojson", data: { type: "FeatureCollection", features: [] } },
    },
    layers: [
      { id: "paper", type: "background", paint: { "background-color": PAPER } },
      { id: "cover", type: "fill", source: "forest", "source-layer": "cover", paint: { "fill-antialias": false, "fill-color": ["match", ["get", "kind"], "conifer", "#b9cc9f", "hardwood", "#cfd9a8", "chaparral", "#e2dcae", PAPER], "fill-opacity": 0.6 } },
      { id: "land", type: "fill", source: "land", "source-layer": "land", layout: { visibility: "none" }, paint: { "fill-antialias": false, "fill-color": LAND_COLOR, "fill-opacity": 0.55 } },
      { id: "relief", type: "raster", source: "relief", paint: { "raster-opacity": 0.85, "raster-fade-duration": 0 } },
      { id: "wilderness", type: "fill", source: "base", "source-layer": "wilderness", paint: { "fill-color": "#5f8f63", "fill-opacity": 0.13 } },
      { id: "land-over", type: "fill", source: "land", "source-layer": "land", filter: ["!", is("kind", "nfs", "blm")], layout: { visibility: "none" }, paint: { "fill-antialias": false, "fill-color": LAND_COLOR, "fill-opacity": 0.82 } },
      { id: "burn-slot", type: "background", layout: { visibility: "none" }, paint: { "background-opacity": 0 } },
      line("contour", "contours", "contour", CONTOUR, zoom(10, 0.35, 14, 0.7), { "line-opacity": 0.6 }, ["!=", ["get", "idx"], 1], 10),
      line("contour-index", "contours", "contour", CONTOUR, zoom(10, 0.6, 14, 1.3), { "line-opacity": 0.75 }, ["==", ["get", "idx"], 1], 10),
      { id: "fire-fill", type: "fill", source: "fires", "source-layer": "fire", paint: { "fill-color": "#e08a2e", "fill-opacity": 0.12 } },
      line("stream-small", "base", "stream", WATER, zoom(11, 0.4, 15, 1.4), { "line-dasharray": [6, 2, 1, 2], "line-opacity": 0.8 }, ["==", ["get", "kind"], "stream"], 10.5),
      line("stream-river", "base", "stream", WATER, zoom(7, 0.6, 11, 1.5, 15, 3.6), {}, ["==", ["get", "kind"], "river"]),
      { id: "water", type: "fill", source: "base", "source-layer": "water", paint: { "fill-color": "#c3dbe3", "fill-outline-color": WATER } },
      line("plss", "base", "plss", "#8b4a3a", 0.6, { "line-opacity": 0.6 }, undefined, 10),
      line("wilderness-line", "base", "wilderness", "#4c7a50", zoom(8, 0.8, 13, 2), { "line-dasharray": [5, 2, 1, 2] }),
      { id: "nocamp", type: "fill", source: "land", "source-layer": "nocamp", layout: { visibility: "none" }, paint: { "fill-pattern": "hatch" } },
      { id: "nocamp-line", type: "line", source: "land", "source-layer": "nocamp", layout: { visibility: "none" }, paint: { "line-color": "#a3221a", "line-width": 1.2 } },
      { id: "land-line", type: "line", source: "land", "source-layer": "land", layout: { visibility: "none" }, paint: { "line-color": "#5b4a35", "line-width": zoom(8, 0.3, 13, 1.3), "line-opacity": 0.8 } },
      line("boundary-county", "base", "boundary", INK, 1, { "line-dasharray": [8, 3, 2, 3], "line-opacity": 0.6 }, ["==", ["get", "kind"], "county"]),
      line("boundary-band", "base", "boundary", "#4b7f4c", zoom(7, 4, 12, 11), { "line-opacity": 0.25 }, ["==", ["get", "kind"], "forest"]),
      line("boundary-forest", "base", "boundary", "#2f5e35", zoom(7, 1, 12, 2), { "line-dasharray": [7, 2, 1, 2, 1, 2] }, ["==", ["get", "kind"], "forest"]),
      line("fire-line", "fires", "fire", "#b12a1c", zoom(8, 0.7, 13, 1.7), { "line-opacity": 0.8 }),
      line("road-vehicles", "base", "road", "#e4a72c", zoom(9, 3, 13, 9), { "line-opacity": 0.55 }, is("veh", "all", "highway_legal")),
      line("trail", "base", "trail", INK, zoom(9, 0.7, 14, 1.5), { "line-dasharray": [4, 2.4] }, undefined, 9),
      line("road-closed", "base", "road", "#8d7f69", roadWidth(0.5), { "line-dasharray": [1, 2.4] }, ["==", ["get", "veh"], "closed"], 10),
      line("road-track", "base", "road", ROAD, roadWidth(0.45), { "line-dasharray": [2, 1.6], "line-opacity": 0.85 }, ["all", is("cls", "track"), OPEN], 11),
      line("road-dirt", "base", "road", ROAD, roadWidth(0.55), { "line-dasharray": [5, 1.6] }, ["all", is("cls", "dirt"), OPEN], 8.5),
      line("road-gravel", "base", "road", ROAD, roadWidth(0.75), {}, ["all", is("cls", "gravel"), OPEN], 8),
      line("road-case", "base", "road", INK, roadWidth(1.5), {}, MAIN_PAVED),
      line("road-paved", "base", "road", ["match", ["get", "cls"], "highway", ROAD, PAPER] as unknown as string, roadWidth(1), {}, MAIN_PAVED),
      { id: "contour-label", type: "symbol", source: "contours", "source-layer": "contour", minzoom: 12, filter: ["==", ["get", "idx"], 1], layout: { "symbol-placement": "line", "symbol-spacing": 420, "text-field": ["to-string", ["get", "ft"]], "text-font": REGULAR, "text-size": 10 }, paint: { "text-color": "#8a5c2e", ...halo } },
      { id: "road-label", type: "symbol", source: "base", "source-layer": "road", minzoom: 11, layout: { "symbol-placement": "line", "symbol-spacing": 380, "text-field": ["coalesce", ["get", "ref"], ["get", "name"]], "text-font": REGULAR, "text-size": 11 }, paint: { "text-color": "#7c2413", ...halo } },
      label("trail-label", "trail", ITALIC, 11, INK, { "symbol-placement": "line", "symbol-spacing": 420 }, undefined, 12),
      { id: "fire-label", type: "symbol", source: "fires", "source-layer": "fire", minzoom: 8, layout: { "text-field": ["concat", ["get", "name"], " ", ["to-string", ["get", "year"]]], "text-font": ITALIC, "text-size": 12 }, paint: { "text-color": "#b12a1c", ...halo } },
      label("stream-label", "stream", ITALIC, zoom(9, 11, 14, 14), WATER, { "symbol-placement": "line", "symbol-spacing": 420, "text-letter-spacing": 0.06 }, undefined, 10),
      label("water-label", "water", ITALIC, 13, WATER, {}, undefined, 9),
      label("wilderness-label", "wilderness", REGULAR, zoom(8, 11, 12, 18), "#3c6a41", { "text-transform": "uppercase", "text-letter-spacing": 0.22, "text-max-width": 9, "text-padding": 110 }, undefined, 8),
      { id: "plss-label", type: "symbol", source: "base", "source-layer": "plss", minzoom: 11, layout: { "text-field": ["case", ["to-boolean", ["get", "section"]], ["to-string", ["get", "section"]], ["concat", ["get", "township"], " ", ["get", "range"]]], "text-font": REGULAR, "text-size": 11 }, paint: { "text-color": "#8b4a3a", ...halo } },
      label("name-land", "name", REGULAR, 11, "#6a4526", { "text-letter-spacing": 0.1 }, ["all", is("kind", "valley", "ridge", "flat", "gap"), ranked(8)], 10),
      label("name-spring", "name", ITALIC, 11, WATER, {}, ["all", is("kind", "spring", "creek"), ranked(9)], 12),
      { id: "name-peak", type: "symbol", source: "base", "source-layer": "name", minzoom: 8, filter: ["all", ["==", ["get", "kind"], "peak"], ranked(7)], layout: { "text-field": ["case", ["to-boolean", ["get", "ele"]], ["concat", "▴\n", ["get", "name"], "\n", ["to-string", ["get", "ele"]]], ["concat", "▴\n", ["get", "name"]]], "text-font": REGULAR, "text-size": zoom(8, 11, 13, 13), "text-line-height": 1.05, "text-max-width": 8 }, paint: { "text-color": INK, ...halo } },
      label("name-locale", "name", REGULAR, zoom(10, 11.5, 14, 14), INK, { "symbol-sort-key": ["get", "rank"] }, ["all", ["any", is("kind", "locale"), ["all", is("kind", "town"), [">", ["get", "rank"], 2]]], ranked(7.5)], 10),
      label("name-town", "name", BOLD, zoom(7, 12, 12, 17), INK, { "symbol-sort-key": ["get", "rank"] }, ["all", is("kind", "town"), ["<=", ["get", "rank"], 2]], 7),
      { id: "site", type: "symbol", source: "base", "source-layer": "site", minzoom: 11.5, filter: is("kind", "gate", "ford", "trailhead", "cabin", "airstrip"), layout: { "text-field": ["match", ["get", "kind"], "gate", "Gate", "ford", "Ford", ["coalesce", ["get", "name"], ""]], "text-font": ITALIC, "text-size": 11, "text-max-width": 8 }, paint: { "text-color": "#7c2413", ...halo } },
      { id: "edge", type: "fill", source: "edge", filter: ["==", ["geometry-type"], "Polygon"], paint: { "fill-color": PAPER, "fill-antialias": false } },
      { id: "edge-line", type: "line", source: "edge", filter: ["==", ["geometry-type"], "LineString"], paint: { "line-color": INK, "line-width": 1.6 } },
      { id: "chosen", type: "circle", source: "chosen", paint: { "circle-radius": 21, "circle-color": "#e9b949", "circle-opacity": 0.55, "circle-stroke-color": INK, "circle-stroke-width": 1.2 } },
      { id: "place-dot", type: "circle", source: "places", paint: { "circle-radius": zoom(7, 2, 12, 3.6), "circle-color": ["get", "ink"], "circle-opacity": ["get", "strength"], "circle-stroke-color": PAPER, "circle-stroke-width": 1, "circle-stroke-opacity": ["get", "strength"] } },
      { id: "place", type: "symbol", source: "places", layout: { "symbol-sort-key": ["get", "order"], "icon-image": ["get", "icon"], "icon-size": zoom(7, 0.62, 11, 0.85, 14, 1.05), "icon-padding": 1, "text-field": ["step", ["zoom"], "", 10.5, ["get", "name"]], "text-font": BOLD, "text-size": 12, "text-anchor": "left", "text-offset": [1.25, 0], "text-justify": "left", "text-max-width": 9, "text-optional": true }, paint: { "text-color": ["get", "ink"], "icon-opacity": ["get", "strength"], "text-opacity": ["get", "strength"], ...halo } },
    ],
  };
  const held = (source: string) => !TILED.has(source) || source in tiles;
  return {
    ...style,
    sources: Object.fromEntries(Object.entries(style.sources).filter(([id]) => held(id))),
    layers: style.layers.filter((l) => !("source" in l) || held(l.source as string)),
  };
}
