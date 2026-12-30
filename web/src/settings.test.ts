import assert from "node:assert/strict";
import { test } from "node:test";
import { viewOf } from "./settings.ts";
import { mapStyle, TOGGLES } from "./style.ts";
import { decades } from "./timeline.ts";

const page = "https://example.test/maps/a/";

test("Mendocino opens where it always has", () => {
  const view = viewOf([-123.4, 38.9, -122.35, 40.32]);
  assert.deepEqual([view.center.map((v) => v.toFixed(3)), view.zoom, view.minZoom], [["-122.875", "39.610"], 9, 7.5]);
});

test("a small area opens closer in and stays inside zoom limits", () => {
  const view = viewOf([-114.4, 38.8, -114.05, 39.1]);
  assert.ok(view.minZoom > 8 && view.zoom < 14);
  assert.ok(view.maxBounds[0][0] < -114.4 && view.maxBounds[1][1] > 39.1);
});

test("a map without a layer asks for none of its files", () => {
  const style = mapStyle({ area: [0, 0, 1, 1], tiles: { base: "../tiles/a/base.1.pmtiles" } }, page);
  assert.deepEqual(Object.keys(style.sources).sort(), ["base", "chosen", "edge", "places"]);
  for (const layer of style.layers) if ("source" in layer) assert.ok((layer.source as string) in style.sources, layer.id);
  assert.ok(!JSON.stringify(style.sources).includes("undefined"));
});

test("every switch names layers that exist when all files are there", () => {
  const tiles = Object.fromEntries(["base", "fires", "land", "contours", "forest", "relief", "dem"].map((t) => [t, `../${t}.pmtiles`]));
  const ids = new Set(mapStyle({ area: [0, 0, 1, 1], tiles }, page).layers.map((l) => l.id));
  for (const id of TOGGLES.flatMap((t) => t.layers)) assert.ok(ids.has(id), id);
});

test("the year marks fit any first year", () => {
  assert.deepEqual(decades(1850).slice(0, 3), [1850, 1870, 1890]);
  for (const first of [1500, 1776, 1903, 1990]) {
    const marks = decades(first);
    assert.ok(marks.length >= 2 && marks.length <= 10 && marks[0] >= first && marks.at(-1)! <= new Date().getFullYear(), `${first}: ${marks}`);
  }
});
