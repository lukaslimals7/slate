"""Regression: code blocks with fence-like lines survive a reload, and pasting
or typing a fence never splits or mangles the block.

Run with: python3 tests/run_suite.py tests/code_reload_suite.py
"""
import json
import sys
import time

sys.path.insert(0, "/home/lukas/Desktop/apps/slate/tests")
from slate_test import build_harness

build_harness()
cdp("Network.setCacheDisabled", cacheDisabled=True)
PORT = 18768
URL = "http://127.0.0.1:%d/tests/harness/index.html?v=crfence%d" % (PORT, int(time.time()))
new_tab(URL)
wait_for_load()
js("localStorage.clear()")
goto_url(URL + "&fresh=1")
wait_for_load()

NL = chr(10)

SETUP = r"""(() => {
  const NL = String.fromCharCode(10);
  const S = window.__slate, be = document.getElementById('body');
  S.renderEditor('```' + NL + NL + '```');
  S.commitEditor();
  const code = be.querySelectorAll('.ln[data-t="code"]');
  const last = code[code.length - 1];
  be.focus();
  const r = document.createRange(); r.selectNodeContents(last); r.collapse(false);
  const s = getSelection(); s.removeAllRanges(); s.addRange(r);
  return {codeBlocks: code.length, lastText: last.textContent};
})()"""

PASTE = r"""(() => {
  const S = window.__slate, be = document.getElementById('body');
  const dt = new DataTransfer();
  dt.setData('text/plain', window.__snippet);
  be.dispatchEvent(new ClipboardEvent('paste', {clipboardData: dt, bubbles: true, cancelable: true}));
  S.commitEditor();
  return S.serializeEditor();
})()"""

CHECK = r"""(() => {
  const NL = String.fromCharCode(10);
  const be = document.getElementById('body');
  const bs = Array.from(be.children).map(b => ({t: b.dataset.t || 'p', text: b.textContent}));
  const runs = [];
  let i = 0;
  while (i < bs.length) {
    if (bs[i].t !== 'code') { i++; continue; }
    let j = i;
    while (j + 1 < bs.length && bs[j + 1].t === 'code') j++;
    runs.push(bs.slice(i, j + 1).map(b => b.text).join(NL));
    i = j + 1;
  }
  const saved = JSON.parse(localStorage.getItem('slate.notes.v1') || '[]')[0];
  const body = saved ? saved.body : '';
  const maxRun = window.__snippet.split(NL).reduce((m, line) => {
    const mm = /^`*/.exec(line);
    return Math.max(m, mm ? mm[0].length : 0);
  }, 0);
  const fm = /^\s*(`{3,})/.exec(body);
  const fenceLen = fm ? fm[1].length : 0;
  if (runs.length !== 1) {
    return 'shattered into ' + runs.length + ' code runs; blocks=' +
      JSON.stringify(bs.map(b => b.t + ':' + JSON.stringify(b.text)));
  }
  const got = runs[0];
  if (got !== window.__snippet) return 'content mismatch got=' + JSON.stringify(got) + ' expected=' + JSON.stringify(window.__snippet);
  if (fenceLen <= maxRun) return 'saved fence too short: ' + fenceLen + ' for backtick run ' + maxRun + ' body=' + JSON.stringify(body);
  return true;
})()"""


def run_case(snippet, label):
    js("window.__snippet = " + json.dumps(snippet))
    js(SETUP)
    js(PASTE)
    time.sleep(0.8)  # let the debounced save land
    goto_url(URL + "&reload=%d" % int(time.time()))
    wait_for_load()
    js("window.__snippet = " + json.dumps(snippet))
    return js(CHECK), label


def fresh_note():
    js("localStorage.clear()")
    goto_url(URL + "&fresh=1&n=%d" % int(time.time()))
    wait_for_load()


def paste_into_empty(snippet):
    js("window.__snippet2 = " + json.dumps(snippet))
    js("""(() => {
      const S = window.__slate, be = document.getElementById('body');
      S.renderEditor('');
      S.commitEditor();
      be.focus();
      const first = be.firstElementChild;
      const r = document.createRange(); r.selectNodeContents(first); r.collapse(true);
      const sel = getSelection(); sel.removeAllRanges(); sel.addRange(r);
      const dt = new DataTransfer();
      dt.setData('text/plain', window.__snippet2);
      be.dispatchEvent(new ClipboardEvent('paste', {clipboardData: dt, bubbles: true, cancelable: true}));
      S.commitEditor();
      return true;
    })()""")
    time.sleep(0.5)


def paste_after_text(snippet):
    js("window.__snippet2 = " + json.dumps(snippet))
    js("""(() => {
      const S = window.__slate, be = document.getElementById('body');
      S.renderEditor('intro paragraph');
      S.commitEditor();
      be.focus();
      const first = be.firstElementChild;
      const r = document.createRange(); r.selectNodeContents(first); r.collapse(false);
      const sel = getSelection(); sel.removeAllRanges(); sel.addRange(r);
      const dt = new DataTransfer();
      dt.setData('text/plain', window.__snippet2);
      be.dispatchEvent(new ClipboardEvent('paste', {clipboardData: dt, bubbles: true, cancelable: true}));
      S.commitEditor();
      return true;
    })()""")
    time.sleep(0.5)


def read_runs():
    return js("""(() => {
      const NL = String.fromCharCode(10);
      const be = document.getElementById('body');
      const bs = Array.from(be.children).map(b => ({t: b.dataset.t || 'p', text: b.textContent}));
      const runs = [];
      let i = 0;
      while (i < bs.length) {
        if (bs[i].t !== 'code') { i++; continue; }
        let j = i;
        while (j + 1 < bs.length && bs[j + 1].t === 'code') j++;
        runs.push(bs.slice(i, j + 1).map(b => b.text).join(NL));
        i = j + 1;
      }
      const saved = JSON.parse(localStorage.getItem('slate.notes.v1') || '[]')[0];
      return {runs, body: saved ? saved.body : null};
    })()""")


def type_closing_fence():
    js("""(() => {
      const NL = String.fromCharCode(10);
      const S = window.__slate, be = document.getElementById('body');
      S.renderEditor('````' + NL + 'alpha' + NL + '```' + NL + '````');
      S.commitEditor();
      const lines = Array.from(be.querySelectorAll('.ln[data-t="code"]'));
      const last = lines[lines.length - 1];
      const r = document.createRange(); r.selectNodeContents(last); r.collapse(true);
      const sel = getSelection(); sel.removeAllRanges(); sel.addRange(r);
      be.focus();
      last.dispatchEvent(new InputEvent('input', {bubbles: true, inputType: 'insertText'}));
      S.commitEditor();
      return true;
    })()""")
    time.sleep(0.4)


HARD = "const x = 1;" + NL + "```" + NL + "const y = 2;" + NL + "```" + NL + "````" + NL + "tick four" + NL + "```" + NL + "```js" + NL + "info string" + NL + "```"
SIMPLE = "alpha" + NL + "beta" + NL + "gamma"
LANG = "```js" + NL + "const x = 1;" + NL + "```" + NL + "const y = 2;" + NL + "```"
LANG_INNER = "const x = 1;" + NL + "```" + NL + "const y = 2;"

passed = 0
for snippet, label in [(HARD, "code with 3/4-backtick fence lines survives reload"),
                      (SIMPLE, "ordinary code block survives reload")]:
    result, label = run_case(snippet, label)
    ok = result is True
    passed += 1 if ok else 0
    print(("PASS " if ok else "FAIL ") + label)
    if not ok:
        print("  detail: " + str(result)[:800])

# pasting a fenced block whose content has its own fence line keeps it one block
inner = "const x = 1;" + NL + "```" + NL + "const y = 2;"
fresh_note()
paste_into_empty("```" + NL + "const x = 1;" + NL + "```" + NL + "const y = 2;" + NL + "```" + NL)
st = read_runs()
okPaste = len(st["runs"]) == 1 and st["runs"][0] == inner
passed += 1 if okPaste else 0
print(("PASS " if okPaste else "FAIL ") + "pasted block with an inner fence stays one block")
if not okPaste:
    print("  detail: " + json.dumps(st))
goto_url(URL + "&reload=%d" % int(time.time()))
wait_for_load()
st = read_runs()
okPasteReload = len(st["runs"]) == 1 and st["runs"][0] == inner
passed += 1 if okPasteReload else 0
print(("PASS " if okPasteReload else "FAIL ") + "pasted inner-fence block survives reload")
if not okPasteReload:
    print("  detail: " + json.dumps(st))

# typing a closing fence on its own line closes the block instead of keeping it as content
fresh_note()
type_closing_fence()
st = read_runs()
okClose = len(st["runs"]) == 1 and st["runs"][0] == "alpha"
passed += 1 if okClose else 0
print(("PASS " if okClose else "FAIL ") + "typed closing fence closes the block")
if not okClose:
    print("  detail: " + json.dumps(st))
goto_url(URL + "&reload=%d" % int(time.time()))
wait_for_load()
st = read_runs()
okCloseReload = len(st["runs"]) == 1 and st["runs"][0] == "alpha"
passed += 1 if okCloseReload else 0
print(("PASS " if okCloseReload else "FAIL ") + "closed block survives reload")
if not okCloseReload:
    print("  detail: " + json.dumps(st))

# a fenced block carrying a language tag must still keep its inner fence line
fresh_note()
paste_into_empty(LANG)
st = read_runs()
okLang = len(st["runs"]) == 1 and st["runs"][0] == LANG_INNER
passed += 1 if okLang else 0
print(("PASS " if okLang else "FAIL ") + "language-tagged block keeps an inner fence line")
if not okLang:
    print("  detail: " + json.dumps(st))
goto_url(URL + "&reload=%d" % int(time.time()))
wait_for_load()
st = read_runs()
okLangReload = len(st["runs"]) == 1 and st["runs"][0] == LANG_INNER
passed += 1 if okLangReload else 0
print(("PASS " if okLangReload else "FAIL ") + "language-tagged block survives reload")
if not okLangReload:
    print("  detail: " + json.dumps(st))

# pasting that same block into a note that already has text keeps both parts
fresh_note()
paste_after_text(LANG)
st = read_runs()
okContext = len(st["runs"]) == 1 and st["runs"][0] == LANG_INNER \
    and str(st["body"]).startswith("intro paragraph" + NL)
passed += 1 if okContext else 0
print(("PASS " if okContext else "FAIL ") + "fenced block pasted after text stays one run")
if not okContext:
    print("  detail: " + json.dumps(st))
goto_url(URL + "&reload=%d" % int(time.time()))
wait_for_load()
st = read_runs()
okContextReload = len(st["runs"]) == 1 and st["runs"][0] == LANG_INNER \
    and str(st["body"]).startswith("intro paragraph" + NL)
passed += 1 if okContextReload else 0
print(("PASS " if okContextReload else "FAIL ") + "fenced block after text survives reload")
if not okContextReload:
    print("  detail: " + json.dumps(st))

print("CODE RELOAD %d/%d passed" % (passed, 10))