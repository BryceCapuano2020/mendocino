import { readFileSync } from "node:fs";
import { mapFileErrors } from "./mapfile.ts";

const root = new URL("../../", import.meta.url).pathname;
const id = process.argv[2];
const errors = mapFileErrors(id, JSON.parse(readFileSync(`${root}maps/${id}/map.json`, "utf8")));
if (errors.length) console.log(`maps/${id}/map.json: ${errors.join("; ")}`);
