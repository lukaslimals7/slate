/* Minimal CDP driver used by tests/browser_shim.py.
 *
 * Launches a headless Brave/Chromium, exposes one page target, and speaks a
 * tiny JSON-lines protocol on stdin/stdout so the Python suites can call the
 * same cdp()/js()/new_tab()/goto_url()/wait_for_load() helpers they use under
 * Hermes.
 */
import { spawn } from "node:child_process";
import fs from "node:fs";
import os from "node:os";
import path from "node:path";
import readline from "node:readline";

const candidates = [
  process.env.SLATE_BROWSER,
  "/usr/bin/brave-browser",
  "/usr/bin/brave-browser-stable",
  "/usr/bin/chromium",
  "/usr/bin/google-chrome",
].filter(Boolean);
const browserPath = candidates.find((p) => { try { fs.accessSync(p, fs.constants.X_OK); return true; } catch { return false; } });
if (!browserPath) { console.error("no browser binary found"); process.exit(2); }

const profile = fs.mkdtempSync(path.join(os.tmpdir(), "slate-cdp-"));
const proc = spawn(browserPath, [
  "--headless=new",
  "--remote-debugging-port=0",
  "--user-data-dir=" + profile,
  "--no-first-run",
  "--no-default-browser-check",
  "--disable-gpu",
  "--disable-dev-shm-usage",
  "--hide-scrollbars",
  "--mute-audio",
  "--window-size=1280,900",
  "about:blank",
], { stdio: ["ignore", "ignore", "pipe"] });

let devtoolsPort = 0;
const active = path.join(profile, "DevToolsActivePort");
const deadline = Date.now() + 20000;
while (Date.now() < deadline) {
  try {
    const txt = fs.readFileSync(active, "utf8").trim().split("\n");
    if (txt[0]) { devtoolsPort = Number(txt[0]); break; }
  } catch { /* not written yet */ }
  await new Promise((r) => setTimeout(r, 50));
}
if (!devtoolsPort) { console.error("browser did not expose a debugging port"); proc.kill("SIGKILL"); process.exit(3); }

const version = await (await fetch(`http://127.0.0.1:${devtoolsPort}/json/version`)).json();
const ws = new WebSocket(version.webSocketDebuggerUrl);
await new Promise((resolve, reject) => {
  ws.addEventListener("open", resolve, { once: true });
  ws.addEventListener("error", reject, { once: true });
});

let nextId = 1;
const pending = new Map();
const listeners = new Set();
ws.addEventListener("message", (ev) => {
  let msg;
  try { msg = JSON.parse(ev.data); } catch { return; }
  if (msg.id && pending.has(msg.id)) {
    const { resolve, reject } = pending.get(msg.id);
    pending.delete(msg.id);
    if (msg.error) reject(new Error(msg.error.message || JSON.stringify(msg.error)));
    else resolve(msg.result);
    return;
  }
  for (const fn of listeners) fn(msg);
});

function send(method, params = {}, sessionId) {
  const id = nextId++;
  const payload = { id, method, params };
  if (sessionId) payload.sessionId = sessionId;
  ws.send(JSON.stringify(payload));
  return new Promise((resolve, reject) => pending.set(id, { resolve, reject }));
}

let sessionId = null;
async function ensurePage() {
  if (sessionId) return;
  const { targetId } = await send("Target.createTarget", { url: "about:blank" });
  const attached = await send("Target.attachToTarget", { targetId, flatten: true });
  sessionId = attached.sessionId;
  await send("Page.enable", {}, sessionId);
  await send("Runtime.enable", {}, sessionId);
  await send("Network.enable", {}, sessionId);
}

const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

async function evaluate(expression, awaitPromise = true) {
  const res = await send("Runtime.evaluate", {
    expression,
    returnByValue: true,
    awaitPromise,
    userGesture: true,
    includeCommandLineAPI: true,
  }, sessionId);
  if (res.exceptionDetails) {
    const d = res.exceptionDetails;
    const text = (d.exception && (d.exception.description || d.exception.value)) || d.text || "evaluation failed";
    throw new Error(String(text));
  }
  const r = res.result;
  if (!r) return null;
  if ("value" in r) return r.value;
  return null;
}

async function waitForLoad() {
  const end = Date.now() + 20000;
  while (Date.now() < end) {
    try {
      const state = await evaluate("document.readyState");
      if (state === "complete") break;
    } catch { /* page navigating */ }
    await sleep(25);
  }
  /* let the app's own boot code and first paint finish */
  try {
    await evaluate("new Promise(r => requestAnimationFrame(() => requestAnimationFrame(() => setTimeout(r, 0))))");
  } catch { /* ignore */ }
  await sleep(30);
}

async function navigate(url) {
  await ensurePage();
  const load = new Promise((resolve) => {
    const fn = (msg) => {
      if (msg.sessionId === sessionId && msg.method === "Page.loadEventFired") {
        listeners.delete(fn); resolve();
      }
    };
    listeners.add(fn);
  });
  await send("Page.navigate", { url }, sessionId);
  await Promise.race([load, sleep(15000)]);
  await waitForLoad();
}

const commands = {
  async cdp({ method, params }) {
    await ensurePage();
    return await send(method, params || {}, sessionId);
  },
  async js({ expr }) {
    await ensurePage();
    return await evaluate(expr);
  },
  async new_tab({ url }) {
    await ensurePage();
    await navigate(url);
    return true;
  },
  async goto({ url }) { await navigate(url); return true; },
  async wait_load() { await waitForLoad(); return true; },
  async close() { try { ws.close(); } catch {} proc.kill("SIGKILL"); return true; },
};

const rl = readline.createInterface({ input: process.stdin });
rl.on("line", async (line) => {
  if (!line.trim()) return;
  let req;
  try { req = JSON.parse(line); } catch { return; }
  const fn = commands[req.cmd];
  try {
    if (!fn) throw new Error("unknown command " + req.cmd);
    const result = await fn(req.args || {});
    process.stdout.write(JSON.stringify({ id: req.id, ok: true, result }) + "\n");
  } catch (err) {
    process.stdout.write(JSON.stringify({ id: req.id, ok: false, error: String(err && err.message || err) }) + "\n");
  }
});
rl.on("close", () => { try { proc.kill("SIGKILL"); } catch {} process.exit(0); });

process.on("exit", () => { try { proc.kill("SIGKILL"); } catch {} });
