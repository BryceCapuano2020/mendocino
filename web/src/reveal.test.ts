import assert from "node:assert/strict";
import { test } from "node:test";
import { inTheClear, placement } from "./reveal.ts";

const size = { width: 1000, height: 700 };

test("a visible place leaves the map alone", () => {
  assert.equal(placement({ x: 700, y: 300 }, size, 392, 9), null);
});

test("a place behind the panel moves only until it clears", () => {
  assert.deepEqual(placement({ x: 200, y: 300 }, size, 392, 9), { offset: [-12, -50], zoom: 9 });
});

test("a place off the map comes into view close up", () => {
  assert.deepEqual(placement({ x: 700, y: -400 }, size, 392, 9), { offset: [196, 0], zoom: 11.5 });
  assert.deepEqual(placement({ x: 4000, y: 300 }, size, 392, 13), { offset: [196, 0], zoom: 13 });
});

test("a place cut by an edge is not in the clear", () => {
  for (const [x, y] of [[400, 300], [990, 300], [700, 5], [700, 695]]) assert.equal(inTheClear({ x, y }, size, 392), false);
});
