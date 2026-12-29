import assert from "node:assert/strict";
import { test } from "node:test";
import { altitudeLabel, feet, tilePosition } from "./altitude.ts";

test("sea level and one thousand meters decode to feet", () => {
  assert.equal(feet(128, 0, 0), 0);
  assert.ok(Math.abs(feet(131, 232, 0) - 3280.84) < 0.01);
});

test("altitude reads in whole tens of feet", () => {
  assert.equal(altitudeLabel(4318.6), "4,320 ft");
});

test("a point falls in the right tile", () => {
  assert.deepEqual(tilePosition(0, 0), { x: 1024, y: 1024, px: 0, py: 0 });
});
