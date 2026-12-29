import assert from "node:assert/strict";
import { test } from "node:test";
import { ALL_YEARS, mapFor, miles, otherNames, plain, search, season, span, standing, subheading, type Place, vehicles } from "./places.ts";

const place = (over: Partial<Place>): Place => ({
  id: "a", name: "Hull Mountain", altNames: [], kind: "peak", lon: -122.93, lat: 39.52, precision: "exact",
  locationBasis: "GNIS", from: null, to: null, subjects: ["nature"], quotes: [], ...over,
});

test("a place shows from its first year and turns past after its last", () => {
  const camp = place({ from: 1933, to: 1942 });
  assert.deepEqual([1932, 1933, 1942, 1943].map((y) => standing(camp, y)), ["future", "present", "present", "past"]);
});

test("all years shows everything as present", () => {
  assert.equal(standing(place({ from: 1933, to: 1942 }), ALL_YEARS), "present");
});

test("an undated place says so", () => {
  assert.equal(standing(place({}), 1900), "undated");
});

test("an open start counts as present until its end", () => {
  assert.deepEqual([1900, 1951].map((y) => standing(place({ to: 1950 }), y)), ["present", "past"]);
});

test("span reads plainly", () => {
  assert.deepEqual([[1953, 1953], [1907, null], [null, 1950], [1933, 1942], [null, null]].map(([from, to]) => span({ from, to })), ["1953", "from 1907", "until 1950", "1933 to 1942", ""]);
});

test("a first mention is not shown as a start", () => {
  assert.equal(span({ from: 1923, to: null, fromIs: "first-mention" }), "by 1923");
  assert.equal(span({ from: 1923, to: 1963, fromIs: "first-mention" }), "by 1923, until 1963");
});

test("search puts name matches before quote matches and needs every word", () => {
  const quoted = place({ id: "b", name: "Bear Wallow", quotes: [{ text: "the road to Hull Mountain", source: "S", author: null, publisher: null, year: null, page: null, url: "https://x", rights: "open", type: "book" }] });
  assert.deepEqual(search([quoted, place({})], "hull mountain").map((p) => p.id), ["a", "b"]);
  assert.deepEqual(search([quoted, place({})], "hull river"), []);
});

test("search finds the person speaking", () => {
  const spoken = place({ id: "c", name: "Trail", quotes: [{ text: "words", source: "Book", author: "Andrew Freeman", publisher: null, year: null, page: null, url: "https://x", rights: "open", type: "book" }] });
  assert.deepEqual(search([spoken], "freeman").map((p) => p.id), ["c"]);
});

test("search ignores accents and marks", () => {
  assert.equal(plain("Ukomno'm, Yūki"), "ukomno m yuki");
});

test("one degree of latitude is about 69 miles", () => {
  assert.ok(Math.abs(miles({ lon: -123, lat: 39 }, { lon: -123, lat: 40 }) - 69.1) < 0.2);
});

test("the old map is the latest one made by that year, or the first", () => {
  const maps = [{ year: 1944 }, { year: 1915 }];
  assert.deepEqual([1900, 1915, 1943, 1990].map((y) => mapFor(maps, y)?.year), [1915, 1915, 1915, 1944]);
});

test("open seasons read as dates", () => {
  assert.deepEqual([season("04/15-11/30"), season("01/01-12/31"), season(undefined)], ["Apr 15 to Nov 30", "All year", ""]);
});

test("a closed road never reads as open", () => {
  assert.deepEqual([vehicles("closed"), vehicles("all"), vehicles(undefined)], ["Closed", "All vehicles", ""]);
});

test("a subheading that repeats the name or says nothing is left out", () => {
  assert.equal(subheading("Atchison Campground", "campground", "Campground"), "");
  assert.equal(subheading("Nome Cult Trail", "trail-of-removal", "Forced removal"), "Forced removal");
  assert.equal(subheading("Tule elk", "other", "Other"), "");
  assert.equal(subheading("Black Butte", "peak", "Peak"), "Peak");
});

test("another name shows only when it is really different", () => {
  assert.deepEqual(otherNames("Black Butte", ["Black Buttes"]), []);
  assert.deepEqual(otherNames("Wilbur Springs", ["Simmons Hot Springs"]), ["Simmons Hot Springs"]);
});
