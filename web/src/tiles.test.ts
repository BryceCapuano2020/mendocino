import assert from "node:assert/strict";
import { test } from "node:test";
import { tileUrl } from "./tiles.ts";

test("map files are found from the page's own folder", () => {
  assert.equal(tileUrl("../tiles/a/base.1f.pmtiles", "https://example.test/maps/a/"), "pmtiles://https://example.test/maps/tiles/a/base.1f.pmtiles");
});
