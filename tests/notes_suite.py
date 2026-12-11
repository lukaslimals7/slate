"""Opening notes: switch between them, keep each body, and reopen the last one.

Run with:
    exec(open('/home/lukas/Desktop/apps/slate/tests/notes_suite.py').read())
"""
import sys
import time

sys.path.insert(0, "/home/lukas/Desktop/apps/slate/tests")
from slate_test import build_harness

build_harness()
cdp("Network.setCacheDisabled", cacheDisabled=True)
URL = "http://127.0.0.1:18768/tests/harness/index.html?v=notes%d" % int(time.time())
new_tab(URL)
wait_for_load()
js("localStorage.clear()")
goto_url(URL + "&fresh=1")
wait_for_load()

NOTES = r'''(() => {
  const S = window.__slate, be = document.getElementById('body'), out = [];
  const check = (name, fn) => { try { const d = fn(); out.push({name, pass: d === true, detail: d === true ? '' : String(d)}); }
    catch (e) { out.push({name, pass:false, detail:String(e)}); } };
  const titleEl = document.getElementById('title'), newBtn = document.getElementById('newBtn');
  const rows = () => Array.from(document.querySelectorAll('.note-item'));
  const rowFor = (name) => rows().find(b => b.querySelector('.t').textContent === name);
  const open = (name) => { const r = rowFor(name); if (!r) throw new Error('no row ' + name); r.click(); };
  const current = () => ({ title: titleEl.value, body: be.innerText.trim(),
    active: (document.querySelector('.note-item.active .t') || {}).textContent || '' });
  const type = (text, fire) => {
    const blk = be.lastElementChild;
    const r = document.createRange(); r.selectNodeContents(blk); r.collapse(false);
    const s = getSelection(); s.removeAllRanges(); s.addRange(r); be.focus();
    document.execCommand('insertText', false, text);
    if (fire) be.dispatchEvent(new InputEvent('input', { bubbles:true, inputType:'insertText', data:text }));
  };
  const make = (name, text) => {
    newBtn.click();
    titleEl.value = name; titleEl.dispatchEvent(new Event('input', { bubbles:true }));
    type(text, true);
    return current();
  };

  check('a new note starts on a clean slate and is the open note', () => {
    const before = rows().length;
    newBtn.click();
    const c = current();
    if (c.title !== '') return 'title=' + JSON.stringify(c.title);
    if (c.body !== '') return 'body=' + JSON.stringify(c.body);
    if (rows().length !== before + 1) return 'rows=' + rows().length;
    const n = S.activeNote();
    if (!n) return 'no active note';
    if (localStorage.getItem('slate.open.v1') !== n.id) return 'open=' + localStorage.getItem('slate.open.v1');
    return true;
  });

  check('two notes keep their own title and body', () => {
    const a = make('Note A', 'Alpha body');
    if (a.title !== 'Note A' || a.body !== 'Alpha body') return 'A=' + JSON.stringify(a);
    const b = make('Note B', 'Beta body');
    if (b.title !== 'Note B' || b.body !== 'Beta body') return 'B=' + JSON.stringify(b);
    open('Note A');
    const back = current();
    if (back.title !== 'Note A' || back.body !== 'Alpha body') return 'reopen A=' + JSON.stringify(back);
    return true;
  });

  check('selecting a saved note opens it from the list', () => {
    open('Note B');
    const b = current();
    if (b.title !== 'Note B' || b.body !== 'Beta body') return 'B=' + JSON.stringify(b);
    if (b.active !== 'Note B') return 'active=' + b.active;
    const activeBtn = document.querySelector('.note-item.active');
    if (!activeBtn || activeBtn.getAttribute('aria-current') !== 'true') return 'aria-current missing';
    if (!/^Open Note B$/.test(activeBtn.getAttribute('aria-label') || '')) return 'label=' + activeBtn.getAttribute('aria-label');
    return true;
  });

  check('switching notes keeps text typed just before the click', () => {
    open('Note B');
    type(' tail', false);          /* deliberately no input event: leaving must flush the DOM */
    open('Note A');
    if (current().body !== 'Alpha body') return 'A changed=' + JSON.stringify(current());
    open('Note B');
    const b = current();
    if (!/Beta body tail$/.test(b.body)) return 'lost tail=' + JSON.stringify(b);
    return true;
  });

  check('notes live in local storage as JSON', () => {
    const raw = localStorage.getItem('slate.notes.v1');
    if (!raw) return 'no notes key';
    const saved = JSON.parse(raw);
    if (!Array.isArray(saved)) return 'not an array';
    const a = saved.find(n => n.title === 'Note A');
    const b = saved.find(n => n.title === 'Note B');
    if (!a || a.body !== 'Alpha body') return 'A=' + JSON.stringify(a);
    if (!b || !/Beta body tail$/.test(b.body)) return 'B=' + JSON.stringify(b);
    if (!b.id || !b.updated) return 'missing id/updated';
    return true;
  });

  /* leave Note A open: it is older than Note B, so a restart used to pick B */
  open('Note A');
  window.__notesOpenTitle = current().title;
  window.__notesOpenId = (S.activeNote() || {}).id || '';
  return out;
})()'''

results = js(NOTES)
for r in results:
    print(("PASS " if r["pass"] else "FAIL ") + r["name"] + (("  -> " + r["detail"][:400]) if not r["pass"] else ""))
print("NOTES %d/%d passed" % (sum(1 for r in results if r["pass"]), len(results)))

wanted = js("({title: window.__notesOpenTitle, id: window.__notesOpenId, stored: localStorage.getItem('slate.open.v1')})")
time.sleep(0.7)
goto_url(URL + "&reopen=1")
wait_for_load()
reopened = js(r'''(() => {
  const title = document.getElementById('title').value;
  const body = document.getElementById('body').innerText.trim();
  const active = (document.querySelector('.note-item.active .t') || {}).textContent || '';
  return { title, body, active,
    stored: localStorage.getItem('slate.open.v1'),
    rows: Array.from(document.querySelectorAll('.note-item .t')).map(t => t.textContent) };
})()''')
ok = (wanted["title"] == "Note A" and wanted["stored"] == wanted["id"]
      and reopened["title"] == "Note A" and reopened["body"] == "Alpha body"
      and reopened["active"] == "Note A" and reopened["stored"] == wanted["id"]
      and "Note B" in reopened["rows"])
print("REOPEN", "PASS" if ok else "FAIL", "wanted=%s reopened=%s" % (wanted, reopened))
