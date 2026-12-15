"""Regression: code blocks containing fence-like lines must survive a reload.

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

SETUP = r"""(() => {
  const S = window.__slate, be = document.getElementById('body');
  S.renderEditor('```\n\n```');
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
  const be = document.getElementById('body');
  const bs = Array.from(be.children).map(b => ({t: b.dataset.t || 'p', text: b.textContent}));
  const runs = [];
  let i = 0;
  while (i < bs.length) {
    if (bs[i].t !== 'code') { i++; continue; }
    let j = i;
    while (j + 1 < bs.length && bs[j + 1].t === 'code') j++;
    runs.push(bs.slice(i, j + 1));
    i = j + 1;
  }
  const saved = JSON.parse(localStorage.getItem('slate.notes.v1') || '[]');
  const note = Array.isArray(saved) ? saved[0] : (saved.notes || [])[0];
  const body = note ? note.body : '';
  const maxRun = window.__snippet.split('\n').reduce((m, line) => {
    const mm = /^`*/.exec(line);
    return Math.max(m, mm ? mm[0].length : 0);
  }, 0);
  const fm = /^\s*(`{3,})/.exec(body);
  const fenceLen = fm ? fm[1].length : 0;
  if (runs.length !== 1) {
    return 'shattered into ' + runs.length + ' code runs; blocks=' +
      JSON.stringify(bs.map(b => b.t + ':' + JSON.stringify(b.text)));
  }
  const got = runs[0].map(b => b.text).join('\n');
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


HARD = "const x = 1;\n```\nconst y = 2;\n```\n````\ntick four\n```\n```js\ninfo string\n```"
SIMPLE = "alpha\nbeta\ngamma"

cases = [(HARD, "code with 3/4-backtick fence lines survives reload"),
         (SIMPLE, "ordinary code block survives reload")]

passed = 0
for snippet, label in cases:
    result, label = run_case(snippet, label)
    ok = result is True
    passed += 1 if ok else 0
    print(("PASS " if ok else "FAIL ") + label)
    if not ok:
        print("  detail: " + str(result)[:800])
print("CODE RELOAD %d/%d passed" % (passed, len(cases)))