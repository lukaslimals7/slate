"""Workspace actions: start a new slate, or open an exported Slate JSON.

Run with:
    exec(open('/home/lukas/Desktop/apps/slate/tests/workspace_suite.py').read())
"""
import sys
import time

sys.path.insert(0, "/home/lukas/Desktop/apps/slate/tests")
from slate_test import build_harness

build_harness()
cdp("Network.setCacheDisabled", cacheDisabled=True)
URL = "http://127.0.0.1:18768/tests/harness/index.html?v=workspace%d" % int(time.time())
new_tab(URL)
wait_for_load()
js("localStorage.clear()")
goto_url(URL + "&fresh=1")
wait_for_load()

WORKSPACE = r'''(async () => {
  const S = window.__slate, be = document.getElementById('body'), titleEl = document.getElementById('title');
  const out = [], checks = [];
  const check = (name, fn) => checks.push({ name, fn });
  const sleep = (ms) => new Promise(r => setTimeout(r, ms));
  const rows = () => Array.from(document.querySelectorAll('.note-item .t')).map(t => t.textContent);
  const savedNotes = () => JSON.parse(localStorage.getItem('slate.notes.v1') || '[]');
  const savedGroups = () => JSON.parse(localStorage.getItem('slate.groups.v1') || '[]');
  const current = () => ({ title: titleEl.value, body: be.innerText.trim(), rows: rows() });
  const type = (title, text) => {
    titleEl.value = title; titleEl.dispatchEvent(new Event('input', { bubbles:true }));
    const blk = be.lastElementChild;
    const r = document.createRange(); r.selectNodeContents(blk); r.collapse(false);
    const s = getSelection(); s.removeAllRanges(); s.addRange(r); be.focus();
    document.execCommand('insertText', false, text);
    be.dispatchEvent(new InputEvent('input', { bubbles:true, inputType:'insertText', data:text }));
    S.commitEditor();
  };
  const confirmAs = (answer) => {
    const old = window.confirm; const asked = [];
    window.confirm = (message) => { asked.push(String(message)); return answer; };
    return { asked, restore: () => { window.confirm = old; } };
  };
  const openFile = async (data, name) => {
    const input = document.getElementById('openSaveInput');
    const file = new File([typeof data === 'string' ? data : JSON.stringify(data)], name, { type:'application/json' });
    const dt = new DataTransfer(); dt.items.add(file);
    input.files = dt.files;
    input.dispatchEvent(new Event('change', { bubbles:true }));
    await sleep(300);
  };
  const fixture = {
    app: 'slate', version: 2,
    groups: [{ id:'g1', name:'Saved folder', parent:null, collapsed:false }],
    notes: [
      { title:'Opened A', body:'alpha saved', group:'g1', folds:[0] },
      { title:'Opened B', body:'beta saved', group:null }
    ]
  };

  check('new slate asks first and cancel keeps the current slate', async () => {
    S.addGroup('Old group', null);
    type('Current note', 'current body');
    const before = current();
    const confirm = confirmAs(false);
    try { document.getElementById('newSlateBtn').click(); } finally { confirm.restore(); }
    await sleep(600);
    const after = current();
    if (!confirm.asked.length) return 'never asked';
    if (!/new slate/i.test(confirm.asked[0])) return 'asked=' + confirm.asked[0];
    if (after.title !== before.title || after.body !== before.body) return 'changed=' + JSON.stringify(after);
    if (savedNotes().length !== 1) return 'notes=' + savedNotes().length;
    if (savedGroups().length !== 1) return 'groups=' + savedGroups().length;
    return true;
  });

  check('new slate clears notes, groups and the open note', () => {
    const confirm = confirmAs(true);
    try { document.getElementById('newSlateBtn').click(); } finally { confirm.restore(); }
    const c = current();
    if (c.title !== '' || c.body !== '') return 'editor=' + JSON.stringify(c);
    if (c.rows.length !== 1 || c.rows[0] !== 'Untitled') return 'rows=' + JSON.stringify(c.rows);
    const notes = savedNotes(), groups = savedGroups();
    if (notes.length !== 1 || notes[0].title !== '' || notes[0].body !== '') return 'notes=' + JSON.stringify(notes);
    if (groups.length !== 0) return 'groups=' + JSON.stringify(groups);
    if (!notes[0].id || localStorage.getItem('slate.open.v1') !== notes[0].id) return 'open=' + localStorage.getItem('slate.open.v1');
    return true;
  });

  check('open save replaces the slate from an exported JSON file', async () => {
    type('Will be replaced', 'old workspace');
    S.addGroup('Will vanish', null);
    S.commitEditor();
    const confirm = confirmAs(true);
    try { await openFile(fixture, 'my-save.json'); } finally { confirm.restore(); }
    if (!confirm.asked.length) return 'never asked';
    if (!/my-save\.json/.test(confirm.asked[0])) return 'asked=' + confirm.asked[0];
    const c = current();
    if (c.title !== 'Opened A' || c.body !== 'alpha saved') return 'editor=' + JSON.stringify(c);
    if (c.rows.join(',') !== 'Opened A,Opened B') return 'rows=' + JSON.stringify(c.rows);
    const notes = savedNotes(), groups = savedGroups();
    if (notes.length !== 2) return 'notes=' + notes.length;
    if (groups.length !== 1 || groups[0].name !== 'Saved folder') return 'groups=' + JSON.stringify(groups);
    const a = notes.find(n => n.title === 'Opened A');
    if (!a || a.group !== groups[0].id) return 'group mapping=' + JSON.stringify(a);
    if (JSON.stringify(a.folds) !== '[0]') return 'folds=' + JSON.stringify(a.folds);
    if (localStorage.getItem('slate.open.v1') !== S.activeNote().id) return 'open=' + localStorage.getItem('slate.open.v1');
    return true;
  });

  check('open save keeps the current slate when cancelled', async () => {
    const before = current();
    const confirm = confirmAs(false);
    try { await openFile({ notes:[{ title:'Should not open', body:'nope' }] }, 'cancel.json'); } finally { confirm.restore(); }
    if (!confirm.asked.length) return 'never asked';
    const after = current();
    if (after.title !== before.title || after.body !== before.body) return 'changed=' + JSON.stringify(after);
    if (savedNotes().some(n => n.title === 'Should not open')) return 'note was opened';
    return true;
  });

  check('an invalid save is rejected without touching the slate', async () => {
    const before = current();
    await openFile('not json at all', 'broken.json');
    const after = current();
    if (after.title !== before.title || after.body !== before.body) return 'changed=' + JSON.stringify(after);
    if (savedNotes().length !== 2) return 'notes=' + savedNotes().length;
    return true;
  });

  for (const c of checks) {
    try { const d = await c.fn(); out.push({ name:c.name, pass:d === true, detail:d === true ? '' : String(d) }); }
    catch (e) { out.push({ name:c.name, pass:false, detail:String(e) }); }
  }
  return out;
})()'''

results = js(WORKSPACE)
for r in results:
    print(("PASS " if r["pass"] else "FAIL ") + r["name"] + (("  -> " + r["detail"][:400]) if not r["pass"] else ""))
print("WORKSPACE %d/%d passed" % (sum(1 for r in results if r["pass"]), len(results)))
