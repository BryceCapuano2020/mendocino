import { PMTiles } from "pmtiles";

const ZOOM = 11;
const SIZE = 256;

export function tilePosition(lon: number, lat: number): { x: number; y: number; px: number; py: number } {
  const scale = 2 ** ZOOM;
  const sine = Math.sin((lat * Math.PI) / 180);
  const x = ((lon + 180) / 360) * scale;
  const y = (0.5 - Math.log((1 + sine) / (1 - sine)) / (4 * Math.PI)) * scale;
  return { x: Math.floor(x), y: Math.floor(y), px: Math.floor((x % 1) * SIZE), py: Math.floor((y % 1) * SIZE) };
}

export const feet = (red: number, green: number, blue: number) => (red * 256 + green + blue / 256 - 32768) * 3.28084;

export const altitudeLabel = (value: number) => `${(Math.round(value / 10) * 10).toLocaleString("en-US")} ft`;

let source: PMTiles | null = null;

export async function altitudeAt(url: string, lon: number, lat: number): Promise<string | null> {
  source ??= new PMTiles(url.replace("pmtiles://", ""));
  const { x, y, px, py } = tilePosition(lon, lat);
  const tile = await source.getZxy(ZOOM, x, y);
  if (!tile) return null;
  const image = await createImageBitmap(new Blob([tile.data]), { colorSpaceConversion: "none", premultiplyAlpha: "none" });
  const canvas = new OffscreenCanvas(1, 1).getContext("2d")!;
  canvas.drawImage(image, -px, -py);
  const [red, green, blue] = canvas.getImageData(0, 0, 1, 1).data;
  return altitudeLabel(feet(red, green, blue));
}
