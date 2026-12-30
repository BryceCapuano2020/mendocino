import { spawn } from "node:child_process";
import { createReadStream, existsSync, mkdirSync, mkdtempSync, rmSync, statSync, writeFileSync } from "node:fs";
import { createServer } from "node:http";
import { tmpdir } from "node:os";

const [folder, page, out, views] = process.argv.slice(2);
if (!views) { console.log("usage: node site/pictures.mjs <built site> <map> <output folder> '[[\"name\", \"#hash\", \"script\"]]'"); process.exit(1); }
const CHROME = process.env.CHROME ?? "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome";
const TYPES = { html: "text/html", js: "text/javascript", css: "text/css", json: "application/json", woff2: "font/woff2" };
const wait = (ms) => new Promise((done) => setTimeout(done, ms));

const server = createServer((request, reply) => {
  let path = folder + decodeURIComponent(new URL(request.url, "http://x").pathname);
  if (path.endsWith("/")) path += "index.html";
  if (!existsSync(path) || statSync(path).isDirectory()) return reply.writeHead(404).end();
  const { size } = statSync(path);
  const type = TYPES[path.split(".").pop()] ?? "application/octet-stream";
  const range = /bytes=(\d+)-(\d*)/.exec(request.headers.range ?? "");
  const [start, end] = range ? [Number(range[1]), Math.min(range[2] ? Number(range[2]) : size - 1, size - 1)] : [0, size - 1];
  reply.writeHead(range ? 206 : 200, { "content-type": type, "content-length": end - start + 1, ...(range && { "content-range": `bytes ${start}-${end}/${size}` }) });
  createReadStream(path, { start, end }).pipe(reply);
});
await new Promise((done) => server.listen(0, "127.0.0.1", done));

const profile = mkdtempSync(`${tmpdir()}/pictures-`);
const chrome = spawn(CHROME, ["--headless=new", "--remote-debugging-port=0", `--user-data-dir=${profile}`, "--hide-scrollbars", "--no-first-run", "--disable-renderer-backgrounding", "--disable-backgrounding-occluded-windows"], { stdio: ["ignore", "ignore", "pipe"] });
const address = await new Promise((done) => chrome.stderr.on("data", (text) => { const found = /ws:\/\/\S+/.exec(text); if (found) done(found[0]); }));
const socket = new WebSocket(address);
await new Promise((done) => (socket.onopen = done));

let count = 0;
const replies = new Map();
const tabs = new Map();
const send = (method, params = {}, sessionId) => new Promise((done) => { replies.set(++count, done); socket.send(JSON.stringify({ id: count, method, params, sessionId })); });
socket.onmessage = ({ data }) => {
  const { id, method, params, result, error, sessionId } = JSON.parse(data);
  if (id) return replies.get(id)?.(result ?? error);
  const tab = tabs.get(sessionId);
  if (!tab) return;
  if (method === "Network.requestWillBeSent") { tab.open.add(params.requestId); tab.last = Date.now(); }
  if (/^Network\.loadingF/.test(method)) { tab.open.delete(params.requestId); tab.last = Date.now(); }
  if (method === "Network.responseReceived" && params.response.status >= 400) tab.faults.push(`${params.response.status} ${params.response.url}`);
  if (method === "Runtime.exceptionThrown") tab.faults.push(params.exceptionDetails.exception?.description?.slice(0, 200) ?? "exception");
  if (method === "Runtime.consoleAPICalled" && params.type === "error") tab.faults.push(params.args.map((a) => a.value ?? a.description).join(" ").slice(0, 200));
};

async function picture([name, hash, script]) {
  const { targetId } = await send("Target.createTarget", { url: "about:blank", newWindow: true });
  const { sessionId } = await send("Target.attachToTarget", { targetId, flatten: true });
  const tab = { open: new Set(), last: Date.now(), faults: [] };
  tabs.set(sessionId, tab);
  const run = (expression) => send("Runtime.evaluate", { expression, awaitPromise: true, returnByValue: true }, sessionId);
  const settle = async () => {
    const from = Date.now();
    await wait(800);
    while ((tab.open.size || Date.now() - tab.last < 1000) && Date.now() - from < 20000) await wait(150);
    await wait(900);
  };
  await send("Emulation.setFocusEmulationEnabled", { enabled: true }, sessionId);
  for (const domain of ["Network", "Runtime", "Page"]) await send(`${domain}.enable`, {}, sessionId);
  await send("Emulation.setDeviceMetricsOverride", { width: 1440, height: 900, deviceScaleFactor: 1, mobile: false }, sessionId);
  await send("Page.navigate", { url: `http://127.0.0.1:${server.address().port}/${page ? `${page}/` : ""}${hash}` }, sessionId);
  for (let i = 0; page && i < 100 && !(await run('document.getElementById("subjects")?.childElementCount > 0')).result?.value; i++) await wait(200);
  await settle();
  if (script) {
    const { exceptionDetails, result } = await run(script);
    if (exceptionDetails) tab.faults.push("the script failed");
    else if (result?.value !== undefined) console.log(name, JSON.stringify(result.value));
    await settle();
  }
  const { data } = await send("Page.captureScreenshot", { format: "png" }, sessionId);
  writeFileSync(`${out}/${name}.png`, Buffer.from(data, "base64"));
  console.log(name, tab.faults.length ? tab.faults.slice(0, 5) : "clean");
  await send("Target.closeTarget", { targetId });
}

mkdirSync(out, { recursive: true });
const queue = JSON.parse(views);
await Promise.all([1, 2, 3].map(async () => { while (queue.length) await picture(queue.shift()); }));
chrome.kill();
server.closeAllConnections();
server.close();
await wait(400);
rmSync(profile, { recursive: true, force: true });
process.exit(0);
