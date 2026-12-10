"""Large-paste performance: is a big paste or a long note a stalling point?

The clipboard cannot be trusted from here (the harness mangles string literals),
so the text is built from character codes and fed to the same pastePlain() the
paste handler calls. Each step runs in a setTimeout and is polled from Python,
because a synchronous CDP round-trip would time out while the main thread is
blocked — which is the bug being measured.

    SLATE_PORT=18776 SLATE_LINES=1200 SLATE_SKIP_BUILD=1 \
        exec(open('/home/lukas/Desktop/apps/slate/tests/perf_suite.py').read())
"""
import json
import os
import sys
import time
from pathlib import Path

ROOT = Path("/home/lukas/Desktop/apps/slate")
sys.path.insert(0, str(ROOT / "tests"))

PORT = int(os.environ.get("SLATE_PORT", "18776"))
# LINES stays small: the suite must never be the thing that slows the machine
LINES = int(os.environ.get("SLATE_LINES", "300"))
SKIP_BUILD = os.environ.get("SLATE_SKIP_BUILD") == "1"

if not SKIP_BUILD:
    from slate_test import build_harness
    build_harness()

URL = "http://127.0.0.1:%d/tests/harness/index.html?v=perf%d" % (PORT, int(time.time()))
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


def run_step(label, expr, timeout=45):
    """Schedule `expr` (an expression returning a dict) in a task, poll for it."""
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


TEXT_BUILDER = r"""(() => {
  const NL = String.fromCharCode(10);
  const W = String.fromCharCode(76,105,110,101);          // "Line"
  const sp = String.fromCharCode(32), colon = String.fromCharCode(58);
  const x = String.fromCharCode(120);                      // "x"
  const parts = [];
  for (let i = 0; i < %d; i++) parts.push(W + sp + i + colon + sp + x.repeat(48));
  window.__bigText = parts.join(NL);
  return window.__bigText.length;
})()""" % LINES


def paste_expr(literal):
    return """(() => {
      const be = document.getElementById('body');
      const t0 = performance.now();
      window.__slate.pasteTest(window.__bigText, %s);
      const ms = performance.now() - t0;
      const saved = JSON.parse(localStorage.getItem('slate.notes.v1') || '[]');
      const n = saved[0] || {};
      const body = window.__slate.serializeEditor();   /* live DOM, not the debounced save */
      return { ms: Math.round(ms), blocks: be.children.length,
               chars: body.length,
               fence: body.trim().startsWith('```') && body.trim().endsWith('```'),
               history: window.__slate.getEditorHistory().undo,
               heap: performance.memory ? Math.round(performance.memory.usedJSHeapSize / 1048576) : -1 };
    })()""" % ("true" if literal else "false")


def type_expr(n):
    return """(() => {
      const t0 = performance.now(); let done = 0;
      for (let i = 0; i < %d; i++) { document.execCommand('insertText', false, 'x'); done++; }
      return { ms: Math.round(performance.now() - t0), chars: done,
               heap: performance.memory ? Math.round(performance.memory.usedJSHeapSize / 1048576) : -1 };
    })()""" % n


def fresh(with_code=False):
    code = ("window.__slate.insertStructured('code');" if with_code else "")
    return ("(() => { document.getElementById('newBtn').click(); "
            "window.__slate.renderEditor(''); window.__slate.commitEditor(); "
            "window.__slate.flushEditorHistory(); const be = document.getElementById('body'); "
            "be.focus(); const b0 = be.firstElementChild; "
            "if (b0) { const r = document.createRange(); r.selectNodeContents(b0); r.collapse(true); "
            "window.__slate.setCaretOffset(b0, 0); } %s "
            "return { blocks: be.children.length, focused: document.activeElement === be }; })()" % code)


def do(label, expr, timeout=240):
    try:
        r = run_step(label, expr, timeout=timeout) or {}
        print("  %-22s %8s ms  blocks=%-6s history=%-4s heap=%sMB" % (
            label, r.get("ms"), r.get("blocks"), r.get("history"), r.get("heap")), flush=True)
        return r
    except Exception as e:
        print("  %-22s BLOCKED/FAILED: %s" % (label, e), flush=True)
        return {}


print("-- building %d lines of text (~%.0f KB) --" % (LINES, LINES * 60 / 1024), flush=True)
run_step("build", TEXT_BUILDER)
size = js_safe("window.__bigText ? window.__bigText.length : 0")
print("  text length:", size, flush=True)

print("-- measuring --", flush=True)
do("setup", fresh())
r_paste1 = do("paste1", paste_expr(False), timeout=45)
r_type1 = do("type1", type_expr(60), timeout=30)
r_paste4 = do("paste4", """(() => {
  let total = 0;
  for (let k = 0; k < 2; k++) {
    const t0 = performance.now();
    window.__slate.pasteTest(window.__bigText, false);
    total += performance.now() - t0;
  }
  return { ms: Math.round(total), blocks: document.getElementById('body').children.length,
           history: window.__slate.getEditorHistory().undo,
           heap: performance.memory ? Math.round(performance.memory.usedJSHeapSize / 1048576) : -1 };
})()""", timeout=45)
do("setup2", fresh(True))
r_code = do("pasteCode", paste_expr(True), timeout=45)
r_type2 = do("type2", type_expr(40), timeout=30)

print("\n-- verdict --")
ok = True


def check(name, cond, detail):
    global ok
    print(("PASS " if cond else "FAIL ") + name + "  (" + detail + ")")
    ok = ok and cond


check("one big paste is not a multi-second freeze", r_paste1.get("ms", 10 ** 6) < 3000,
      "%sms" % r_paste1.get("ms"))
check("the paste produced every line", r_paste1.get("blocks") == LINES,
      "blocks=%s (expected %d)" % (r_paste1.get("blocks"), LINES))
check("the paste is one undo step, not hundreds", r_paste1.get("history") == 1,
      "history=%s" % r_paste1.get("history"))
check("typing right after a big paste stays responsive", r_type1.get("ms", 10 ** 6) < 2500,
      "%sms for 60 keystrokes" % r_type1.get("ms"))
check("repeated big pastes keep history and heap bounded",
      r_paste4.get("history", 999) <= 60 and r_paste4.get("heap", 10 ** 6) < 400,
      "history=%s heap=%sMB" % (r_paste4.get("history"), r_paste4.get("heap")))
check("pasting into a code block keeps one fence and one undo step",
      r_code.get("fence") is True and r_code.get("blocks") == LINES and r_code.get("history") == 1,
      "fence=%s blocks=%s history=%s" % (r_code.get("fence"), r_code.get("blocks"), r_code.get("history")))
check("typing inside the big code block stays responsive", r_type2.get("ms", 10 ** 6) < 2500,
      "%sms for 40 keystrokes" % r_type2.get("ms"))
print("\nPERF", "PASS" if ok else "FAIL")
