import { h } from "./dom.ts";
import { ALL_YEARS, type Place } from "./places.ts";

export type OldMap = { id: string; year: number; title: string; url: string; errorMeters?: number | null; sheets: { year: number }[] };

export const decades = (first: number): number[] => {
  const start = Math.ceil(first / 10) * 10;
  const step = Math.ceil((ALL_YEARS - start) / 90) * 10;
  return Array.from({ length: Math.floor((ALL_YEARS - start - 7) / step) + 1 }, (_, i) => start + i * step);
};

export function describeMap(map: OldMap): string {
  const years = map.sheets.map((s) => s.year);
  const [first, last] = [Math.min(...years), Math.max(...years)];
  const offset = map.errorMeters ? `, ±${(Math.round((map.errorMeters * 3.281) / 50) * 50).toLocaleString("en-US")} ft` : "";
  return `${map.title}${first === last ? "" : `, ${first} to ${last}`}${offset}`;
}

export class Timeline {
  private readonly slider = h("input", { type: "range", max: String(ALL_YEARS), step: "1", ariaLabel: "Year" });
  private readonly fade = h("input", { type: "range", min: "0", max: "100", value: "0", ariaLabel: "Map opacity" });
  private readonly year = h("output", {});
  private readonly mapName = h("a", { target: "_blank", rel: "noopener" });
  private readonly editions = h("div", { className: "editions" });
  private readonly marks = h("div", { className: "marks" });
  private readonly root: HTMLElement;
  private readonly first: number;

  constructor(root: HTMLElement, first: number, onYear: (year: number) => void, onFade: (strength: number) => void) {
    this.root = root;
    this.first = first;
    this.slider.min = String(first);
    this.slider.value = String(ALL_YEARS);
    this.slider.oninput = () => { this.showYear(this.value); onYear(this.value); };
    this.fade.oninput = () => onFade(Number(this.fade.value) / 100);
    root.append(
      h("div", { className: "year" }, this.year, h("button", { type: "button", onclick: () => this.set(ALL_YEARS) }, "All years")),
      h("div", { className: "track" }, this.marks, this.slider, h("div", { className: "decades" }, ...decades(first).map((y) => h("span", { style: `left:${this.share(y)}%` }, String(y))))),
      h("div", { className: "old" }, h("label", { className: "fade" }, h("span", {}, "Old map"), this.fade), this.editions, this.mapName));
  }

  get value(): number { return Number(this.slider.value); }

  set(year: number): void {
    this.slider.value = String(year);
    this.slider.dispatchEvent(new Event("input"));
  }

  setFade(strength: number): void {
    this.fade.value = String(strength * 100);
    this.fade.dispatchEvent(new Event("input"));
  }

  load(places: Place[], maps: OldMap[]): void {
    const counts = new Map<number, number>();
    for (const p of places) if (p.from) counts.set(Math.floor(p.from / 2) * 2, (counts.get(Math.floor(p.from / 2) * 2) ?? 0) + 1);
    const most = Math.max(1, ...counts.values());
    this.marks.replaceChildren(
      ...[...counts].filter(([y]) => y >= this.first).map(([y, n]) => h("i", { style: `left:${this.share(y)}%;height:${4 + 24 * Math.sqrt(n / most)}px` })));
    this.editions.replaceChildren(...maps.map((m) => h("button", { type: "button", title: m.title, data: { map: m.id }, onclick: () => { this.set(m.year); if (this.fade.value === "0") this.setFade(1); } }, String(m.year))));
    this.root.classList.toggle("no-maps", !maps.length);
  }

  showMap(map: OldMap | null, shown: boolean): void {
    this.mapName.textContent = map ? describeMap(map) : "";
    if (map) { this.mapName.href = map.url; this.mapName.title = this.mapName.textContent; }
    for (const button of this.editions.children) button.toggleAttribute("aria-current", shown && (button as HTMLElement).dataset.map === map?.id);
  }

  private share(year: number): number {
    return ((Math.min(Math.max(year, this.first), ALL_YEARS) - this.first) / (ALL_YEARS - this.first)) * 100;
  }

  private showYear(year: number): void {
    this.year.textContent = year >= ALL_YEARS ? "All" : String(year);
    this.slider.style.setProperty("--at", `${this.share(year)}%`);
  }
}
