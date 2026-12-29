import assert from "node:assert/strict";
import { test } from "node:test";
import { rules, verdict } from "./camping.ts";

const mendocino = { kind: "nfs", name: "Mendocino National Forest" };

test("a spot within a mile of a developed site is never shown as allowed", () => {
  assert.equal(verdict({ ...mendocino, nearSite: true }), "No camping");
  assert.equal(verdict({ ...mendocino, nearSite: false }), "Camping allowed");
});

test("only Mendocino and BLM land ever read as allowed", () => {
  for (const kind of ["private", "tribal", "state", "federal", "local", "check", "something new"]) assert.equal(verdict({ kind, nearSite: false }), "");
  assert.equal(verdict({ kind: "nfs", name: "Six Rivers National Forest", nearSite: false }), "");
});

test("private land shows nothing but its owner", () => {
  assert.deepEqual(rules({ kind: "private", nearSite: false }), { rows: [], quotes: [], links: [] });
});

test("Mendocino rules are not shown for another forest", () => {
  assert.deepEqual(rules({ kind: "nfs", name: "Shasta-Trinity National Forest", nearSite: false }).rows, []);
});
