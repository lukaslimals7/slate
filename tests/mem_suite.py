"""Memory regression: undo history is bounded by a byte budget on large notes.

The old editor stored a full before/after snapshot of the whole note for every
edit, so typing in a long note grew memory without limit. This checks the bound
deterministically (via the exposed undo byte total) and that the newest edit is
still undoable after pruning.

Run with: python3 tests/run_suite.py tests/mem_suite.py
"""
import sys
import time

sys.path.insert(0, "/home/lukas/Desktop/apps/slate/tests")
from slate_test import build_harness

build_harness()
PORT = 18776
URL = "http://127.0.0.1:%d/tests/harness/index.html?v=memsuite%d" % (PORT, int(time.time()))
cdp("Network.setCacheDisabled", cacheDisabled=True)
new_tab(URL)
wait_for_load()
js("localStorage.clear()")
goto_url(URL + "&fresh=1")
wait_for_load()

BIG_LINES = 4000
EDITS = 150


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
  for (let i = 0; i < %d; i++) parts.push('Line ' + i + ':' + 'x'.repeat(48));
  window.__bigText = parts.join(NL);
  return window.__bigText.length;
})()""" % BIG_LINES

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

PASTE = """(() => {
  const t0 = performance.now();
  window.__slate.pasteTest(window.__bigText, false);
  const h = window.__slate.getEditorHistory();
  return { ms: Math.round(performance.now() - t0), blocks: document.getElementById('body').children.length,
           history: h.undo, undoBytes: h.undoBytes, undoBudget: h.undoBudget, undoLimit: h.undoLimit };
})()"""

EDITS_JS = """(() => {
  const t0 = performance.now();
  for (let i = 0; i < %d; i++) {
    document.execCommand('insertText', false, 'x');
    window.__slate.flushEditorHistory();
  }
  const h = window.__slate.getEditorHistory();
  return { ms: Math.round(performance.now() - t0), edits: %d, undo: h.undo, undoBytes: h.undoBytes,
           undoBudget: h.undoBudget, undoLimit: h.undoLimit,
           bodyLen: window.__slate.serializeEditor().length };
})()""" % (EDITS, EDITS)

UNDO_LAST = """(() => {
  const before = window.__slate.serializeEditor().length;
  document.getElementById('body').dispatchEvent(new KeyboardEvent('keydown',
    {key: 'z', ctrlKey: true, bubbles: true, cancelable: true}));
  const h = window.__slate.getEditorHistory();
  return { before: before, after: window.__slate.serializeEditor().length,
           undo: h.undo, undoBytes: h.undoBytes };
})()"""

SMALL_EDITS = """(() => {
  for (let i = 0; i < 120; i++) {
    document.execCommand('insertText', false, 'x');
    window.__slate.flushEditorHistory();
  }
  const h = window.__slate.getEditorHistory();
  return { undo: h.undo, undoBytes: h.undoBytes, undoBudget: h.undoBudget, undoLimit: h.undoLimit };
})()"""


def check(name, cond, detail):
    print(("PASS " if cond else "FAIL ") + name + "  (" + detail + ")", flush=True)
    return cond


results = []
run_step("build", BUILD)
run_step("fresh", FRESH)
p = run_step("paste", PASTE, timeout=180)
results.append(check("large paste is one undo step and every line lands",
                     p.get("blocks") == BIG_LINES and p.get("history") == 1,
                     "blocks=%s history=%s ms=%s" % (p.get("blocks"), p.get("history"), p.get("ms"))))

e = run_step("edits", EDITS_JS, timeout=240)
results.append(check("large-note undo history respects the byte budget",
                     e.get("undoBytes", 10 ** 9) <= (e.get("undoBudget") or 0) + 1024 * 1024,
                     "undoBytes=%sMB budget=%sMB" % (e.get("undoBytes"), e.get("undoBudget") // 1048576 if e.get("undoBudget") else None)))
results.append(check("large-note history stays under the entry limit and prunes old steps",
                     e.get("undo", 10 ** 9) <= (e.get("undoLimit") or 0) and e.get("undo", 0) < EDITS,
                     "undo=%s limit=%s after %s edits" % (e.get("undo"), e.get("undoLimit"), EDITS)))

u = run_step("undo_last", UNDO_LAST, timeout=60)
results.append(check("the newest edit is still undoable after pruning",
                     u.get("before") == u.get("after") + 1 and u.get("undo", 0) == e.get("undo", 0) - 1,
                     "body %s -> %s undo=%s" % (u.get("before"), u.get("after"), u.get("undo"))))

run_step("fresh_small", FRESH, timeout=60)
s = run_step("small_edits", SMALL_EDITS, timeout=120)
results.append(check("a small note keeps the full 100-step undo limit",
                     s.get("undo") == s.get("undoLimit") and s.get("undoBytes", 10 ** 9) < (s.get("undoBudget") or 1) // 2,
                     "undo=%s limit=%s undoBytes=%sMB budget=%sMB" % (
                         s.get("undo"), s.get("undoLimit"), s.get("undoBytes"),
                         s.get("undoBudget", 0) // 1048576)))

print("\nMEM", "PASS" if all(results) else "FAIL")