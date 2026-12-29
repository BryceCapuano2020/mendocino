import assert from "node:assert/strict";
import { test } from "node:test";
import { rules, verdict } from "./camping.ts";

const mendocino = { kind: "nfs", name: "Mendocino National Forest" };

test("a spot within a mile of a developed site is never shown as allowed", () => {
  assert.equal(verdict({ ...mendocino, nearSite: true }), "No dispersed camping here");
  assert.equal(verdict({ ...mendocino, nearSite: false }), "Dispersed camping allowed, with limits");
});

test("only Mendocino and BLM land ever read as allowed", () => {
  for (const kind of ["private", "tribal", "state", "federal", "local", "check", "something new"]) {
    assert.doesNotMatch(verdict({ kind, nearSite: false }), /allowed/);
  }
  assert.equal(verdict({ kind: "nfs", name: "Six Rivers National Forest", nearSite: false }), "Ask this forest");
});

test("Mendocino rules are not shown for another forest", () => {
  assert.deepEqual(rules({ kind: "nfs", name: "Shasta-Trinity National Forest", nearSite: false }).rows, []);
});
