import type { Burn, Rule } from "./camping.ts";
import type { Subject } from "./subjects.ts";
import type { OldMap } from "./timeline.ts";

export type Area = [west: number, south: number, east: number, north: number];

export type Settings = {
  id: string;
  title: string[];
  area: Area;
  firstYear: number;
  subjects: Subject[];
  credits: string[];
  tiles: Record<string, string>;
  places: string;
  oldMaps: OldMap[];
  burns: Burn[];
  land: string[];
  hide: string[];
  rules: Rule[];
};

export const readSettings = (): Settings => JSON.parse(document.getElementById("settings")!.textContent!);

export function viewOf([west, south, east, north]: Area) {
  const mercator = (lat: number) => Math.log(Math.tan(Math.PI / 4 + (lat * Math.PI) / 360)) / (2 * Math.PI);
  const height = mercator(north) - mercator(south);
  const width = (east - west) / 360;
  const whole = Math.round(Math.log2(474 / (512 * Math.max(height, width / 1.6))) * 2) / 2;
  const [padX, padY] = [Math.max((east - west) / 3, (north - south) / 4), (north - south) / 35];
  return {
    center: [(west + east) / 2, (south + north) / 2] as [number, number],
    minZoom: whole,
    zoom: whole + 1.5,
    maxBounds: [[west - padX, south - padY], [east + padX, north + padY]] as [[number, number], [number, number]],
  };
}
