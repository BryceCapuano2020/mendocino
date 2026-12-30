import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { test } from "node:test";
import { details, verdict, type Rule } from "./camping.ts";

const rule = (name: string): Rule => JSON.parse(readFileSync(new URL(`../../rules/${name}.json`, import.meta.url), "utf8"));
const all = ["usfs-mendocino", "blm-california", "blm-ukiah"].map(rule);
const mendocino = { kind: "nfs", name: "Mendocino National Forest" };

test("a spot within a mile of a developed site is never shown as allowed", () => {
  assert.equal(verdict({ ...mendocino, nearSite: true }, all), "No camping");
  assert.equal(verdict({ ...mendocino, nearSite: false }, all), "Camping allowed");
});

test("land without a written rule never reads as allowed", () => {
  for (const kind of ["private", "tribal", "state", "federal", "nps", "local", "check", "something new"]) assert.equal(verdict({ kind, nearSite: false }, all), "");
  assert.equal(verdict({ kind: "nfs", name: "Six Rivers National Forest", nearSite: false }, all), "");
  assert.equal(verdict({ kind: "nfs", nearSite: false }, all), "");
  assert.equal(verdict({ kind: "blm", state: "06", nearSite: false }, []), "");
  assert.equal(verdict({ kind: "blm", state: "06", nearSite: false }, [rule("blm-ukiah")]), "");
});

test("private land shows nothing but its owner", () => {
  assert.deepEqual(details({ kind: "private", nearSite: false }, all), { rows: [], quotes: [], links: [] });
});

test("one forest's rules are not shown for another", () => {
  assert.deepEqual(details({ kind: "nfs", name: "Shasta-Trinity National Forest", nearSite: false }, all).rows, []);
});

test("rules for the same land add up and carry the oldest check date", () => {
  const older = { ...rule("blm-ukiah"), checked: "2025-03-01" };
  const shown = details({ kind: "blm", state: "06", nearSite: false }, [rule("blm-california"), older]);
  assert.deepEqual(shown.rows, [["Phone", "(707) 468-4000"], ["Checked", "Mar 1, 2025"]]);
  assert.equal(shown.quotes.length, 3);
});

test("one state's BLM rules are not shown in another", () => {
  assert.equal(verdict({ kind: "blm", state: "06", nearSite: false }, all), "Camping allowed");
  assert.equal(verdict({ kind: "blm", state: "32", nearSite: false }, all), "");
  assert.equal(verdict({ kind: "blm", nearSite: false }, all), "");
});
