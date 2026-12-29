import { ownerOf, rules, verdict, type Ground } from "./camping.ts";
import { h, symbol } from "./dom.ts";
import { shapeOf } from "./icons.ts";
import { credit, nearest, span, type Place, type Quote } from "./places.ts";
import { inkOf, kindLabel, SUBJECTS } from "./subjects.ts";

export type Row = [string, string | number | null | undefined];

const RIGHTS = { "public-domain": "Public domain", open: "Open license", copyright: "" };

const rows = (list: Row[]) =>
  h("dl", {}, ...list.filter(([, v]) => v !== null && v !== undefined && v !== "").map(([k, v]) => h("div", {}, h("dt", {}, k), h("dd", {}, String(v)))));

function quote(q: Quote): HTMLElement {
  const notes = [q.type === "forum" && "Personal account", RIGHTS[q.rights]].filter(Boolean).join(", ");
  return h("figure", { data: { type: q.type } },
    h("blockquote", {}, `“${q.text}”`),
    h("figcaption", {}, h("a", { href: q.url, target: "_blank", rel: "noopener" }, q.source), h("span", {}, credit(q)), notes && h("small", {}, notes)));
}

const shell = (title: string, over: string, close: () => void, ...body: (Node | null)[]) => [
  h("header", {}, h("p", {}, over), h("h2", {}, title), h("button", { type: "button", title: "Close", ariaLabel: "Close", onclick: close }, "×")),
  ...body,
];

export function placeSheet(place: Place, all: Place[], choose: (p: Place) => void, close: () => void): Node[] {
  const ink = inkOf(place.subjects[0]);
  const quotes = [...place.quotes].sort((a, b) => (a.year ?? 9999) - (b.year ?? 9999));
  return shell(place.name, kindLabel(place.kind), close,
    place.altNames.length ? h("p", { className: "alt" }, place.altNames.join(", ")) : null,
    rows([
      ["Years", span(place)],
      ["Altitude", place.ft && `${place.ft.toLocaleString("en-US")} ft`],
      ["Position", `${place.lat.toFixed(4)}, ${place.lon.toFixed(4)}`],
      [place.precision === "exact" ? "Exact" : place.precision === "area" ? "General area" : "Approximate", place.locationBasis],
      ["Subject", place.subjects.map((s) => SUBJECTS.find((x) => x.id === s)?.label ?? s).join(", ")],
    ]),
    h("div", { className: "quotes", style: `--subject:${ink}` }, ...quotes.map(quote)),
    h("h3", {}, "Nearby"),
    h("ul", { className: "list" }, ...nearest(all, place, 8).map(([d, p]) => h("li", {}, placeButton(p, choose, `${d.toFixed(1)} mi`)))),
  ).filter((n): n is Node => n !== null);
}

export function listSheet(places: Place[], choose: (p: Place) => void, close: () => void): Node[] {
  return shell(`${places.length} places`, "Nearby", close,
    h("ul", { className: "list" }, ...places.map((p) => h("li", {}, placeButton(p, choose, span(p)))))).filter((n): n is Node => n !== null);
}

export function featureSheet(title: string, over: string, list: Row[], close: () => void): Node[] {
  return shell(title, over, close, rows(list)).filter((n): n is Node => n !== null);
}

export function groundSheet(ground: Ground, at: string, close: () => void): Node[] {
  const { rows: list, quotes, links } = rules(ground);
  const status = verdict(ground);
  if (!status) return shell(ownerOf(ground), "", close).filter((n): n is Node => n !== null);
  return shell(status, ownerOf(ground), close,
    rows([...list, ["Position", at]]),
    quotes.length ? h("div", { className: "quotes", style: "--subject:#2a5c38" }, ...quotes.map((q) => h("figure", {}, h("blockquote", {}, `“${q.text}”`), h("figcaption", {}, h("a", { href: q.url, target: "_blank", rel: "noopener" }, q.source))))) : null,
    ...links.map(([label, url]) => h("p", { className: "official" }, h("a", { href: url, target: "_blank", rel: "noopener" }, label))),
  ).filter((n): n is Node => n !== null);
}

export function addAltitude(sheet: HTMLElement, value: string): void {
  const position = [...sheet.querySelectorAll("dt")].find((dt) => dt.textContent === "Position")?.parentElement;
  position?.before(h("div", {}, h("dt", {}, "Altitude"), h("dd", {}, value)));
}

export function placeButton(place: Place, choose: (p: Place) => void, note: string): HTMLElement {
  return h("button", { type: "button", onclick: () => choose(place) }, symbol(shapeOf(place.kind), inkOf(place.subjects[0])), h("span", {}, place.name), h("small", {}, note));
}
