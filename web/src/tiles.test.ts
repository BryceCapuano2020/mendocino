import assert from "node:assert/strict";
import { test } from "node:test";
import { tileUrl } from "./tiles.ts";

const page = "https://example.test/map/";

test("each release asks for map files at a new address, so old cached pieces are never mixed in", () => {
  assert.equal(tileUrl("base", page, "a1"), "pmtiles://https://example.test/map/tiles/base.pmtiles?v=a1");
  assert.notEqual(tileUrl("base", page, "a1"), tileUrl("base", page, "b2"));
});
