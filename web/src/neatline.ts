import type { Map } from "maplibre-gl";

const STEPS = [1, 0.5, 0.25, 1 / 6, 1 / 12, 1 / 30, 1 / 60];
const BAND = 22;

const degrees = (value: number) => {
  const minutes = Math.round(Math.abs(value) * 60);
  return `${Math.floor(minutes / 60)}°${String(minutes % 60).padStart(2, "0")}′`;
};

export function drawNeatline(map: Map, svg: SVGSVGElement): void {
  const render = () => {
    const { clientWidth: w, clientHeight: h } = svg;
    const flat = map.getPitch() < 1 && Math.abs(map.getBearing()) < 0.5;
    const parts = [
      `<path d="M0 0H${w}V${h}H0zM${BAND} ${BAND}V${h - BAND}H${w - BAND}V${BAND}z" fill="var(--paper)" fill-rule="evenodd"/>`,
      `<rect x="5" y="5" width="${w - 10}" height="${h - 10}" fill="none" stroke="var(--ink)" stroke-width="2.4"/>`,
      `<rect x="${BAND}" y="${BAND}" width="${w - 2 * BAND}" height="${h - 2 * BAND}" fill="none" stroke="var(--ink)" stroke-width="0.9"/>`,
    ];
    if (flat) {
      const b = map.getBounds();
      const step = STEPS.find((s) => (b.getEast() - b.getWest()) / s >= 3) ?? STEPS.at(-1)!;
      for (let i = Math.ceil(b.getWest() / step); i * step < b.getEast(); i++) {
        const x = map.project([i * step, b.getNorth()]).x + BAND;
        if (x < 60 || x > w - 60) continue;
        parts.push(`<path d="M${x} 7V${BAND}M${x} ${h - BAND}V${h - 7}"/><text x="${x + 4}" y="17">${degrees(i * step)}</text>`);
      }
      for (let i = Math.ceil(b.getSouth() / step); i * step < b.getNorth(); i++) {
        const y = map.project([b.getWest(), i * step]).y + BAND;
        if (y < 60 || y > h - 60) continue;
        parts.push(`<path d="M7 ${y}H${BAND}M${w - BAND} ${y}H${w - 7}"/><text transform="translate(17 ${y - 4}) rotate(-90)">${degrees(i * step)}</text>`);
      }
    }
    svg.innerHTML = parts.join("");
  };
  map.on("move", render);
  map.on("resize", render);
  render();
}
