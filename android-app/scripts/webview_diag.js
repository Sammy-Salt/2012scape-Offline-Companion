// Attach to the app's WebView over the DevTools socket (adb forward tcp:9222 ...) and report what the bundled
// file server returns. Prints results to the log; exits 1 if the item page does not render.
const http = require("http");
const WebSocket = require("ws");
const get = url => new Promise((ok, no) => http.get(url, r => { let b = ""; r.on("data", d => b += d); r.on("end", () => ok(b)); }).on("error", no));
const sleep = ms => new Promise(r => setTimeout(r, ms));

(async () => {
  const pages = JSON.parse(await get("http://127.0.0.1:9222/json"));
  const page = pages.find(p => p.type === "page") || pages[0];
  const ws = new WebSocket(page.webSocketDebuggerUrl);
  await new Promise(r => ws.on("open", r));
  let id = 0; const waiting = new Map();
  ws.on("message", m => { const d = JSON.parse(m); if (d.id && waiting.has(d.id)) { waiting.get(d.id)(d); waiting.delete(d.id); } });
  const send = (method, params = {}) => new Promise(r => { const n = ++id; waiting.set(n, r); ws.send(JSON.stringify({ id: n, method, params })); });
  const run = async expression => { const r = await send("Runtime.evaluate", { expression, awaitPromise: true, returnByValue: true }); return r.result.result ? r.result.result.value : r; };

  console.log("page:", page.url);
  console.log(JSON.stringify(await run(`(async () => {
    const out = { href: location.href, decompression: typeof DecompressionStream, tests: [] };
    const paths = ["data/relationships/items/1357.json.gz", "data/relationships/items/1.json.gz", "data/relationships/items/100.json.gz",
                   "/data/relationships/items/1357.json.gz", "data/relationships/items/1357.json.gz?x=1", "data/quests.json", "data/catalog-manifest.json", "release.json", "data/map/assets/0/8/35/31.png"];
    for (const p of paths) {
      try { const r = await fetch(p); const b = await r.arrayBuffer();
        out.tests.push([p, r.status, r.headers.get("content-type"), r.headers.get("content-encoding"), b.byteLength]); }
      catch (e) { out.tests.push([p, "ERR", String(e)]); }
    }
    return out; })()`), null, 1));

  await send("Page.enable");
  await send("Page.navigate", { url: "https://localhost/item.html?id=1357" });
  await sleep(8000);
  const text = await run("document.body ? document.body.innerText.slice(0, 400) : 'no body'");
  console.log("item page text:", JSON.stringify(text));
  ws.close();
  process.exit(/Adamant axe/i.test(String(text)) && !/Not Found/i.test(String(text)) ? 0 : 1);
})().catch(e => { console.log("diag error", e); process.exit(2); });
