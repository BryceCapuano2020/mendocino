type Point = { x: number; y: number };
type Size = { width: number; height: number };

const EDGE = 24;
const CLEARANCE = 96;
const CLOSE_UP = 11.5;

const within = ({ x, y }: Point, { width, height }: Size, left: number, edge: number) =>
  x >= left + edge && x <= width - edge && y >= edge && y <= height - edge;
const clamp = (value: number, low: number, high: number) => Math.min(Math.max(value, low), high);

export const inTheClear = (at: Point, size: Size, panel: number) => within(at, size, panel, EDGE);

export function placement(at: Point, size: Size, panel: number, zoom: number): { offset: [number, number]; zoom: number } | null {
  if (inTheClear(at, size, panel)) return null;
  if (!within(at, size, 0, 0)) return { offset: [panel / 2, 0], zoom: Math.max(zoom, CLOSE_UP) };
  const x = clamp(at.x, panel + CLEARANCE, size.width - CLEARANCE);
  const y = clamp(at.y, CLEARANCE, size.height - CLEARANCE);
  return { offset: [x - size.width / 2, y - size.height / 2], zoom };
}
