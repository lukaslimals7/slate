"""Groups suite: folders and subgroups in the note pane.

Covers creating groups and subgroups, filing a note from the group row, drag and
drop (note into a group, group into a group, cycle refusal, note back to the loose
area), the move menu (the touch path), search flattening the tree, collapse, delete
keeping the notes, the export payload, and persistence across a reload.

Run with:
    exec(open('/home/lukas/Desktop/apps/slate/tests/groups_suite.py').read())
"""
import sys
import time

sys.path.insert(0, "/home/lukas/Desktop/apps/slate/tests")
from slate_test import build_harness

PORT = 18774
build_harness()
cdp("Network.setCacheDisabled", cacheDisabled=True)
URL = "http://127.0.0.1:%d/tests/harness/index.html?v=g%d" % (PORT, int(time.time()))
new_tab(URL)
wait_for_load()
js("localStorage.clear()")
goto_url(URL + "&fresh=1")
wait_for_load()

SUITE = r'''(() => {
  const S = window.__slate, out = [];
  const check = (name, fn) => {
    try { const d = fn(); out.push({ name, pass: d === true, detail: d === true ? '' : String(d) }); }
    catch (e) { out.push({ name, pass: false, detail: String((e && e.stack) || e) }); }
  };
  const st = () => S.groupsState();
  const rows = () => Array.from(document.querySelectorAll('#notes .g-row'));
  const rowOf = (name) => rows().find(r => r.querySelector('.g-name').textContent === name) || null;
  const grp = (name) => st().groups.find(g => g.name === name) || null;
  const noteRows = () => Array.from(document.querySelectorAll('#notes .note-row'));
  const noteGroup = (id) => { const n = st().notes.find(x => x.id === id); return n ? n.group : undefined; };
  const enter = (el, text) => {
    el.value = text;
    el.dispatchEvent(new KeyboardEvent('keydown', { key: 'Enter', bubbles: true, cancelable: true }));
  };
  const mkGroup = (name) => {
    document.getElementById('newGroupBtn').click();
    const i = document.querySelector('#notes .g-editor input');
    if (!i) return false;
    enter(i, name);
    return !!grp(name);
  };
  const openMenu = (name) => {
    const r = rowOf(name);
    if (!r) return null;
    const acts = r.querySelectorAll('.g-act');
    acts[acts.length - 1].click();
    return document.getElementById('gmenu');
  };
  const drag = (src, dst) => {
    const dt = new DataTransfer();
    src.dispatchEvent(new DragEvent('dragstart', { bubbles: true, cancelable: true, dataTransfer: dt }));
    dst.dispatchEvent(new DragEvent('dragover', { bubbles: true, cancelable: true, dataTransfer: dt }));
    dst.dispatchEvent(new DragEvent('drop', { bubbles: true, cancelable: true, dataTransfer: dt }));
    src.dispatchEvent(new DragEvent('dragend', { bubbles: true, dataTransfer: dt }));
  };
  const newNote = () => document.getElementById('newBtn').click();
  const setTitle = (text) => {
    const t = document.getElementById('title');
    t.value = text;
    t.dispatchEvent(new Event('input', { bubbles: true }));
    S.renderList();
  };

  check('New group button asks for a name and creates a top-level group', () => {
    S.__testReset();
    document.getElementById('newGroupBtn').click();
    const i = document.querySelector('#notes .g-editor input');
    if (!i) return 'no inline name field appeared';
    if (document.activeElement !== i) return 'field did not take focus';
    enter(i, 'Tech');
    const g = grp('Tech');
    if (!g) return 'groups=' + JSON.stringify(st().groups);
    if (g.parent !== null) return 'parent=' + g.parent;
    const r = rowOf('Tech');
    if (!r) return 'no group row rendered';
    if (!r.querySelector('.g-caret').classList.contains('open')) return 'group should start expanded';
    return st().groups.length === 1 ? true : 'in-memory groups=' + JSON.stringify(st().groups);
  });

  check('Escape in the name field cancels without creating anything', () => {
    document.getElementById('newGroupBtn').click();
    const i = document.querySelector('#notes .g-editor input');
    if (!i) return 'no field';
    i.value = 'Nope';
    i.dispatchEvent(new KeyboardEvent('keydown', { key: 'Escape', bubbles: true, cancelable: true }));
    if (grp('Nope')) return 'cancelled group was created';
    return document.querySelector('#notes .g-editor input') ? 'editor still open' : true;
  });

  check('Group menu creates a subgroup one level down', () => {
    const m = openMenu('Tech');
    if (!m || !m.classList.contains('show')) return 'menu did not open';
    const item = Array.from(m.querySelectorAll('.pop-item')).find(b => b.textContent.includes('New subgroup'));
    if (!item) return 'items=' + Array.from(m.querySelectorAll('.pop-item')).map(b => b.textContent).join('|');
    item.click();
    const i = document.querySelector('#notes .g-editor input');
    if (!i) return 'no field after New subgroup';
    enter(i, 'Linux');
    const linux = grp('Linux'), tech = grp('Tech');
    if (!linux) return 'subgroup not created';
    if (linux.parent !== tech.id) return 'parent=' + linux.parent;
    const r = rowOf('Linux');
    if (!r) return 'subgroup row missing';
    if (r.style.getPropertyValue('--d') !== '1') return 'depth=' + r.style.getPropertyValue('--d');
    const block = Array.from(document.querySelectorAll('#notes [data-gzone]')).find(b => b.dataset.gzone === tech.id);
    return block && block.contains(r) ? true : 'subgroup is not inside the parent block';
  });

  check('The + on a group puts the new note inside it', () => {
    const r = rowOf('Linux');
    if (!r) return 'no Linux row';
    r.querySelector('.g-act').click();
    const live = S.activeNote();
    if (!live) return 'no active note';
    const linux = grp('Linux');
    if (noteGroup(live.id) !== linux.id) return 'group=' + noteGroup(live.id);
    const nr = noteRows().find(x => x.dataset.nid === live.id);
    if (!nr) return 'filed note has no row';
    return nr.classList.contains('nested') ? true : 'row is not indented under the group';
  });

  check('Dragging a note onto a group files it there', () => {
    S.__testReset();
    mkGroup('Tech');
    newNote();
    const id = S.activeNote().id;
    setTitle('Dragged note');
    const src = noteRows().find(r => r.dataset.nid === id);
    if (!src) return 'source row missing';
    if (noteGroup(id)) return 'note started inside a group';
    drag(src, rowOf('Tech'));
    const g = grp('Tech');
    if (noteGroup(id) !== g.id) return 'group after drop=' + noteGroup(id);
    const landed = noteRows().find(r => r.dataset.nid === id);
    return landed && landed.classList.contains('nested') ? true : 'note not shown inside the group';
  });

  check('Dragging one group onto another nests it', () => {
    S.__testReset();
    mkGroup('Tasks'); mkGroup('Journal');
    const tasks = grp('Tasks');
    drag(rowOf('Journal'), rowOf('Tasks'));
    const after = st().groups.find(g => g.name === 'Journal');
    if (after.parent !== tasks.id) return 'parent=' + after.parent;
    return rowOf('Journal').style.getPropertyValue('--d') === '1' ? true : 'not indented';
  });

  check('A group cannot be dragged inside its own child', () => {
    const journalBefore = st().groups.find(g => g.name === 'Journal');
    drag(rowOf('Tasks'), rowOf('Journal'));
    const after = st().groups.find(g => g.name === 'Tasks');
    if (after.parent !== null) return 'Tasks.parent=' + after.parent;
    const journal = st().groups.find(g => g.name === 'Journal');
    return journal.parent === journalBefore.parent ? true : 'the parent changed under it';
  });

  check('Dropping a note on the loose area takes it out of its group', () => {
    S.__testReset();
    mkGroup('Tech');
    newNote();
    const id = S.activeNote().id;
    drag(noteRows().find(r => r.dataset.nid === id), rowOf('Tech'));
    if (!noteGroup(id)) return 'setup failed: the note was not filed';
    drag(noteRows().find(r => r.dataset.nid === id), document.getElementById('notes'));
    return noteGroup(id) === null ? true : 'still in ' + noteGroup(id);
  });

  check('The move menu files a note without dragging (touch path)', () => {
    S.__testReset();
    mkGroup('Tech');
    newNote();
    const id = S.activeNote().id;
    noteRows().find(r => r.dataset.nid === id).querySelector('.note-move').click();
    const pop = document.getElementById('movePop');
    if (!pop.classList.contains('show')) return 'move menu did not open';
    const item = Array.from(pop.querySelectorAll('.pop-item')).find(b => b.textContent.includes('Tech'));
    if (!item) return 'items=' + Array.from(pop.querySelectorAll('.pop-item')).map(b => b.textContent).join('|');
    item.click();
    if (document.getElementById('movePop').classList.contains('show')) return 'menu stayed open';
    const tech = grp('Tech');
    return noteGroup(id) === tech.id ? true : 'group=' + noteGroup(id);
  });

  check('Search flattens the tree and names the group on each hit', () => {
    setTitle('Kernel notes');
    const s = document.getElementById('search');
    s.value = 'Kernel';
    s.dispatchEvent(new Event('input', { bubbles: true }));
    const hits = Array.from(document.querySelectorAll('#notes .note-row'));
    if (hits.length !== 1) return 'hits=' + hits.length;
    const meta = hits[0].querySelector('.d').textContent;
    if (!meta.startsWith('Tech')) return 'meta=' + meta;
    if (document.querySelector('#notes .g-row')) return 'group headers still shown while searching';
    s.value = '';
    s.dispatchEvent(new Event('input', { bubbles: true }));
    return true;
  });

  check('Clicking a group collapses it and hides what is inside', () => {
    const r = rowOf('Tech');
    r.click();
    const g = st().groups.find(x => x.name === 'Tech');
    if (!g.collapsed) return 'not collapsed';
    const block = Array.from(document.querySelectorAll('#notes [data-gzone]')).find(b => b.dataset.gzone === g.id);
    if (!block) return 'block missing';
    if (block.querySelector('.note-row')) return 'notes still rendered inside a collapsed group';
    if (block.querySelector('.g-caret').classList.contains('open')) return 'caret still points down';
    if (block.querySelector('.g-count').textContent.trim() !== '1') return 'count=' + block.querySelector('.g-count').textContent;
    rowOf('Tech').click();
    return true;
  });

  check('Deleting a group keeps its notes and moves them up a level', () => {
    S.__testReset();
    mkGroup('Tech');
    const tech = grp('Tech');
    newNote();
    const id = S.activeNote().id;
    drag(noteRows().find(r => r.dataset.nid === id), rowOf('Tech'));
    if (!noteGroup(id)) return 'setup failed: note not filed';
    S.addGroup('Linux', tech.id);
    S.renderList();
    const realConfirm = window.confirm;
    window.confirm = () => true;
    const m = openMenu('Tech');
    const del = Array.from(m.querySelectorAll('.pop-item')).find(b => b.textContent.includes('Delete group'));
    if (!del) { window.confirm = realConfirm; return 'no delete item in the menu'; }
    del.click();
    window.confirm = realConfirm;
    const s = st();
    if (s.groups.some(g => g.name === 'Tech')) return 'group survived the delete';
    if (noteGroup(id) !== null) return 'note ended up in ' + noteGroup(id);
    const linux = s.groups.find(g => g.name === 'Linux');
    if (!linux) return 'subgroup was deleted with its parent';
    return linux.parent === null ? true : 'subgroup parent=' + linux.parent;
  });

  check('New group while searching clears the search and shows the tree', () => {
    S.__testReset();
    for (const g of st().groups) S.deleteGroup(g.id);
    S.renderList();
    const s = document.getElementById('search');
    s.value = 'zzz';
    s.dispatchEvent(new Event('input', { bubbles: true }));
    if (!document.querySelector('#notes .empty-list')) return 'search did not filter the list';
    document.getElementById('newGroupBtn').click();
    const i = document.querySelector('#notes .g-editor input');
    if (s.value !== '') return 'search box still holds the query';
    if (!i || i.getBoundingClientRect().height === 0) return 'name field is not visible';
    enter(i, 'Tech');
    return rowOf('Tech') ? true : 'group created but not shown (still filtered?)';
  });

  return out;
})()'''
results = js(SUITE)
for r in results:
    print(("PASS " if r["pass"] else "FAIL ") + r["name"] + (("  -> " + r["detail"][:500]) if not r["pass"] else ""))
print("GROUPS %d/%d passed" % (sum(1 for r in results if r["pass"]), len(results)))

# ---- export payload carries the groups -------------------------------------
payload = js(r'''(() => {
  let blob = null;
  const orig = URL.createObjectURL;
  URL.createObjectURL = (b) => { blob = b; return orig.call(URL, b); };
  document.getElementById('exportAllBtn').click();
  URL.createObjectURL = orig;
  if (!blob) return { err: 'no file was produced' };
  const u = orig.call(URL, blob);
  const xhr = new XMLHttpRequest();
  xhr.open('GET', u, false);
  xhr.send();
  URL.revokeObjectURL(u);
  const data = JSON.parse(xhr.responseText);
  return {
    version: data.version,
    groups: (data.groups || []).length,
    grouped: data.notes.filter(n => n.group).length,
    named: (data.groups || []).map(g => g.name).join(',')
  };
})()''')
ok = payload.get("groups") == 1 and payload.get("named") == "Tech" and payload.get("version") == 2
print("EXPORT", "PASS" if ok else "FAIL", payload)

# ---- collapse + filing survive a reload -----------------------------------
seeded = js(r'''(() => {
  const S = window.__slate;
  S.__testReset();
  const tech = S.addGroup('Tech', null);
  const sub = S.addGroup('Linux', tech.id);
  const id = S.activeNote().id;
  S.moveNoteToGroup(id, sub.id);
  S.renderList();
  const row = Array.from(document.querySelectorAll('#notes .g-row')).find(r => r.textContent.includes('Tech'));
  row.click();                                   /* collapse the parent */
  return { noteId: id, techId: tech.id, subId: sub.id, state: S.groupsState() };
})()''')
time.sleep(0.9)
goto_url(URL + "&reload=1")
wait_for_load()
after = js(r'''(() => {
  const S = window.__slate;
  const s = S.groupsState();
  return {
    groups: s.groups,
    noteGroup: (s.notes.find(n => n.id === '%s') || {}).group,
    techCollapsed: (s.groups.find(g => g.id === '%s') || {}).collapsed,
    rows: document.querySelectorAll('#notes .g-row').length,
    childRendered: !!document.querySelector('#notes [data-gzone] .g-block'),
    headOnly: !!document.querySelector('#notes [data-gzone]')
  };
})()''' % (seeded["noteId"], seeded["techId"]))
persist_ok = (
    len(after["groups"]) == 2
    and after["techCollapsed"] is True
    and after["noteGroup"] == seeded["subId"]
    and after["rows"] == 1
    and after["childRendered"] is False
    and after["headOnly"] is True
)
print("PERSIST", "PASS" if persist_ok else "FAIL", after)
