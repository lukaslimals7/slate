"""Memory probe: heap growth for a large plain-text paste and subsequent typing.

Run with: SLATE_LINES=3000 python3 tests/run_suite.py tests/mem_probe.py
Prints one JSON line per phase. Uses performance.memory (Chromium).
"""
import os
import sys
import time

sys.path.insert(0, "/home/lukas/Desktop/apps/slate/tests")
from slate_test import build_harness

build_harness()
PORT = int(os.environ.get("SLATE_PORT", "18776"))
LINES = int(os.environ.get("SLATE_LINES", "3000"))
EDITS = int(os.environ.get("SLATE_EDITS", "60"))

URL = "http://127.0.0.1:%d/tests/harness/index.html?v=mem%d" % (PORT, int(time.time()))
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


def run_step(label, expr, timeout=120):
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


HEAP = "(performance.memory ? Math.round(performance.memory.usedJSHeapSize / 1048576) : -1)"

TEXT_BUILDER = r"""(() => {
  const NL = String.fromCharCode(10);
  const parts = [];
  for (let i = 0; i < %d; i++) parts.push('Line ' + i + ': ' + 'x'.repeat(48));
  window.__bigText = parts.join(NL);
  return window.__bigText.length;
})()""" % LINES


def fresh_expr():
    return """(() => {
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


def paste_expr():
    return """(() => {
      const be = document.getElementById('body');
      const t0 = performance.now();
      window.__slate.pasteTest(window.__bigText, false);
      const ms = performance.now() - t0;
      return { ms: Math.round(ms), heapNow: %s, blocks: be.children.length,
               history: window.__slate.getEditorHistory().undo,
               noteChars: (window.__slate.activeNote().body || '').length,
               bodyChars: window.__slate.serializeEditor().length };
    })()""" % HEAP


def edit_expr(n):
    return """(() => {
      const t0 = performance.now();
      const be = document.getElementById('body');
      for (let i = 0; i < %d; i++) {
        document.execCommand('insertText', false, 'x');
        window.__slate.flushEditorHistory();
      }
      return { ms: Math.round(performance.now() - t0), edits: %d, heapAfter: %s,
               history: window.__slate.getEditorHistory().undo,
               undoBytes: window.__slate.getEditorHistory().undoBytes,
               blocks: be.children.length };
    })()""" % (EDITS, EDITS, HEAP)


print("lines=%d edits=%d" % (LINES, EDITS), flush=True)
run_step("build", TEXT_BUILDER)
size = js_safe("window.__bigText ? window.__bigText.length : 0")
print("text_chars=%s" % size, flush=True)
run_step("fresh", fresh_expr())
before = js_safe(HEAP)
r = run_step("paste", paste_expr(), timeout=180)
time.sleep(1.0)
settle = js_safe(HEAP)
e = run_step("edits", edit_expr(EDITS), timeout=120)
out = {
    "lines": LINES, "text_chars": size, "heap_before_mb": before,
    "paste_ms": r.get("ms"), "heap_after_paste_mb": r.get("heapNow"),
    "paste_spike_mb": None if before in (None, -1) or r.get("heapNow") in (None, -1)
        else r.get("heapNow") - before,
    "blocks": r.get("blocks"), "history_after_paste": r.get("history"),
    "note_chars": r.get("noteChars"), "body_chars": r.get("bodyChars"),
    "heap_settle_1s_mb": settle,
    "edits": e.get("edits"), "edit_ms": e.get("ms"), "heap_after_edits_mb": e.get("heapAfter"),
    "history_after_edits": e.get("history"), "undo_bytes_mb": e.get("undoBytes"),
    "growth_paste_to_edits_mb": None if not r.get("heapNow") or e.get("heapAfter") in (None, -1)
        else e.get("heapAfter") - r.get("heapNow"),
}
print("RESULT " + __import__("json").dumps(out))