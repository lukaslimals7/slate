"""Repeated-paste leak probe: paste the same large block many times into one note.

Run with: python3 tests/run_suite.py tests/mem_repeat.py
"""
import sys
import time

sys.path.insert(0, "/home/lukas/Desktop/apps/slate/tests")
from slate_test import build_harness

build_harness()
PORT = 18776
URL = "http://127.0.0.1:%d/tests/harness/index.html?v=memrep%d" % (PORT, int(time.time()))
cdp("Network.setCacheDisabled", cacheDisabled=True)
new_tab(URL)
wait_for_load()
js("localStorage.clear()")
goto_url(URL + "&fresh=1")
wait_for_load()


def js_safe(expr):
    try:
        return js(expr)
    except Exception:
        return None


def run_step(label, expr, timeout=180):
    js("window.__m = window.__m || {}; window.__m[%r] = {phase: 'running'};"
       "setTimeout(() => { try { window.__res = (%s); window.__m[%r] = Object.assign({phase: 'done'}, window.__res); }"
       " catch (e) { window.__m[%r] = {phase: 'error', err: String(e)}; } }, 0);"
       % (label, expr, label, label))
    t0 = time.time()
    while time.time() - t0 < timeout:
        phase = js_safe("window.__m && window.__m[%r] ? window.__m[%r].phase : 'waiting'" % (label, label))
        if phase == "done":
            return js_safe("window.__m[%r]" % label)
        if phase == "error":
            raise RuntimeError("%s failed: %s" % (label, js_safe("window.__m[%r].err" % label)))
        time.sleep(0.2)
    raise RuntimeError("%s blocked the app for more than %ss" % (label, timeout))


BUILD = r"""(() => {
  const NL = String.fromCharCode(10);
  const parts = [];
  for (let i = 0; i < 2000; i++) parts.push('Line ' + i + ':' + 'x'.repeat(48));
  window.__bigText = parts.join(NL);
  return window.__bigText.length;
})()"""

FRESH = """(() => {
  document.getElementById('newBtn').click();
  window.__slate.renderEditor('');
  window.__slate.commitEditor();
  window.__slate.flushEditorHistory();
  const be = document.getElementById('body');
  be.focus();
  const b0 = be.firstElementChild;
  if (b0) { const r = document.createRange(); r.selectNodeContents(b0); r.collapse(true);
    window.__slate.setCaretOffset(b0, 0); }
  return { blocks: be.children.length };
})()"""

REPEAT = """(() => {
  const out = [];
  const t0 = performance.now();
  for (let r = 0; r < 20; r++) {
    const t1 = performance.now();
    window.__slate.pasteTest(window.__bigText, false);
    const h = window.__slate.getEditorHistory();
    out.push({ r: r + 1, ms: Math.round(performance.now() - t1),
               heap: Math.round(performance.memory.usedJSHeapSize / 1048576),
               blocks: document.getElementById('body').children.length,
               noteChars: window.__slate.activeNote().body.length,
               undo: h.undo, undoBytes: h.undoBytes });
  }
  return { totalMs: Math.round(performance.now() - t0), out };
})()"""


run_step("build", BUILD)
run_step("fresh", FRESH)
res = run_step("repeat", REPEAT, timeout=240)
print("total_ms=%s" % res.get("totalMs"))
prev = None
for row in res.get("out", []):
    delta = "" if prev is None else " delta_heap=%s" % (row["heap"] - prev)
    print("paste %2d  heap=%3sMB blocks=%5d note=%7s undo=%2s undoBytes=%3sMB%s" % (
        row["r"], row["heap"], row["blocks"], row["noteChars"], row["undo"],
        row["undoBytes"], delta))
    prev = row["heap"]