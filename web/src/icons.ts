import type { Map } from "maplibre-gl";
import { inkOf, PAPER } from "./subjects.ts";

const house = "M5 19V11l7-6 7 6v8z";
const SHAPES: Record<string, string> = {
  dome: "M4 19a8 10 0 0 1 16 0zM12 19v-5",
  swords: "M5 5l14 14M19 5L5 19M5 15l4 4M19 15l-4 4",
  steps: "M4 18h4M10 13h4M16 8h4",
  square: "M6 6h12v12H6z",
  house,
  drop: "M12 4c4 5 6 8 6 10a6 6 0 0 1-12 0c0-2 2-5 6-10z",
  letter: "M4 7h16v11H4zM4 7l8 6 8-6",
  school: "M5 20V13l7-5 7 5v7zM12 8V3h5v3h-5",
  cross: "M12 4v16M7 9h10",
  flag: "M7 21V4h11l-3 4 3 4H7",
  lookout: "M12 4L4 19h16zM12 13v2",
  tent: "M12 5L3 19h18zM12 11l-4 8M12 11l4 8",
  saw: "M12 5l2 2 3-1 0 3 3 1-2 2 2 3-3 0 0 3-3-1-2 3-2-3-3 1 0-3-3 0 2-3-2-2 3-1 0-3 3 1z",
  picks: "M6 20L17 7M18 20L7 7M4 10c2-3 4-4 7-4M20 10c-2-3-4-4-7-4",
  dam: "M4 8h16l-2 10H6zM4 5h16",
  rails: "M8 4v16M16 4v16M5 8h14M5 12h14M5 16h14",
  shield: "M5 5h14v7c0 4-3 6-7 8-4-2-7-4-7-8z",
  bridge: "M3 9h18M5 9v9M19 9v9M5 16c2-5 12-5 14 0",
  plane: "M12 3v18M12 9l-9 5M12 9l9 5M12 19l-3 2M12 19l3 2",
  flame: "M12 3c1 4 6 6 6 11a6 6 0 0 1-12 0c0-3 2-4 2-7 2 1 3 2 3 4 1-2 2-4 1-8z",
  obelisk: "M9 18l1-12 2-3 2 3 1 12zM6 21h12v-3H6z",
  peak: "M12 5L4 19h16z",
  tree: "M12 3L6 11h3l-4 6h14l-4-6h3zM12 17v4",
  cave: "M4 19c0-9 4-13 8-13s8 4 8 13h-5c0-4-1-6-3-6s-3 2-3 6z",
  crack: "M13 3l-4 6 5 3-4 5 2 4M4 12h4M16 12h4",
  waves: "M3 8c3-3 5 3 9 0s6 3 9 0M3 13c3-3 5 3 9 0s6 3 9 0M3 18c3-3 5 3 9 0s6 3 9 0",
  ship: "M4 15h16l-3 5H7zM12 15V4M12 5l6 7h-6M12 7l-5 5h5",
  beam: "M9 20l1-11h4l1 11zM10 9V5h4v4M7 7L3 5M17 7l4-2",
  fort: "M4 20V8h4v3h2V8h4v3h2V8h4v12z",
  mast: "M12 8v13M8 21h8M8 11a5 5 0 0 1 0-7M16 11a5 5 0 0 0 0-7",
  bars: "M5 5h14v14H5zM9 5v14M12 5v14M15 5v14",
  plus: "M9 4h6v5h5v6h-5v5H9v-5H4V9h5z",
  pier: "M3 9h18M6 9v10M11 9v10M16 9v10",
  dot: "M12 8a4 4 0 1 0 .01 0z",
};

const KIND_SHAPE: Record<string, string> = {
  village: "dome", reservation: "dome", conflict: "swords", "trail-of-removal": "steps", trail: "steps",
  settlement: "square", town: "square", ranch: "house", homestead: "house", cabin: "house", resort: "drop", spring: "drop", lake: "drop", river: "drop",
  "post-office": "letter", school: "school", cemetery: "cross", "ranger-station": "flag", "guard-station": "flag",
  lookout: "lookout", "ccc-camp": "tent", campground: "tent", mill: "saw", mine: "picks", dam: "dam", railroad: "rails",
  road: "shield", bridge: "bridge", airstrip: "plane", crash: "plane", fire: "flame", memorial: "obelisk", landmark: "obelisk",
  peak: "peak", valley: "dot", wilderness: "tree", botanical: "tree", tree: "tree", cave: "cave",
  earthquake: "crack", flood: "waves", shipwreck: "ship", lighthouse: "beam", fort: "fort", radio: "mast", prison: "bars", hospital: "plus", landing: "pier",
};

export const shapeOf = (kind: string) => SHAPES[KIND_SHAPE[kind] ?? "dot"];
export const iconId = (kind: string, subject: string, precision: string) => `place|${kind}|${subject}|${precision}`;

const SIZE = 30;
const SCALE = 2;

function draw(kind: string, subject: string, precision: string): ImageData {
  const canvas = new OffscreenCanvas(SIZE * SCALE, SIZE * SCALE);
  const c = canvas.getContext("2d")!;
  const ink = inkOf(subject);
  c.scale(SCALE, SCALE);
  c.lineCap = c.lineJoin = "round";
  c.beginPath();
  c.arc(15, 15, 12.5, 0, Math.PI * 2);
  c.fillStyle = PAPER;
  c.fill();
  c.strokeStyle = ink;
  c.lineWidth = precision === "exact" ? 1.6 : 1.3;
  if (precision !== "exact") c.setLineDash(precision === "area" ? [0.5, 3.4] : [3.2, 2.8]);
  c.stroke();
  c.setLineDash([]);
  c.translate(5.4, 5.4);
  c.scale(0.8, 0.8);
  c.lineWidth = 2;
  c.stroke(new Path2D(shapeOf(kind)));
  return c.getImageData(0, 0, SIZE * SCALE, SIZE * SCALE);
}

function hatch(): ImageData {
  const size = 16;
  const c = new OffscreenCanvas(size, size).getContext("2d")!;
  c.strokeStyle = "rgb(163 34 26 / 0.75)";
  c.lineWidth = 2;
  for (const shift of [-size, 0, size]) {
    c.beginPath();
    c.moveTo(shift - 2, size + 2);
    c.lineTo(shift + size + 2, -2);
    c.stroke();
  }
  return c.getImageData(0, 0, size, size);
}

export function drawPlaceIcons(map: Map): void {
  map.setMissingStyleImageResolver((id) => {
    if (id === "hatch" && !map.hasImage(id)) return void map.addImage(id, hatch(), { pixelRatio: 2 });
    const [prefix, kind, subject, precision] = id.split("|");
    if (prefix === "place" && !map.hasImage(id)) map.addImage(id, draw(kind, subject, precision), { pixelRatio: SCALE });
  });
}
