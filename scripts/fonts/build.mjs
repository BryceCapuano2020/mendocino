import { mkdirSync, readFileSync, writeFileSync } from "node:fs";
import { promisify } from "node:util";
import fontnik from "fontnik";

const range = promisify(fontnik.range);
const root = new URL("../../", import.meta.url).pathname;
for (const [name, file] of [["Old Standard Regular", "OldStandardTT-Regular"], ["Old Standard Italic", "OldStandardTT-Italic"], ["Old Standard Bold", "OldStandardTT-Bold"]]) {
  const font = readFileSync(`${root}raw/fonts/${file}.ttf`);
  mkdirSync(`${root}web/public/glyphs/${name}`, { recursive: true });
  for (const start of [0, 256, 512, 7680, 8192, 9472]) {
    writeFileSync(`${root}web/public/glyphs/${name}/${start}-${start + 255}.pbf`, await range({ font, start, end: start + 255 }));
  }
}
