"""Undo/redo regression suite for the Slate editor.

Run with:
    exec(open('/home/lukas/Desktop/apps/slate/tests/undo_suite.py').read())
"""
import sys
import time

sys.path.insert(0, "/home/lukas/Desktop/apps/slate/tests")
from slate_test import build_harness

build_harness()
cdp("Network.setCacheDisabled", cacheDisabled=True)
new_tab("http://127.0.0.1:18769/tests/harness/index.html?v=undo%d" % int(time.time()))
wait_for_load()
js("localStorage.clear()")
goto_url("http://127.0.0.1:18769/tests/harness/index.html?v=undofresh%d" % int(time.time()))
wait_for_load()

SUITE = r'''(() => {
  const S = window.__slate, be = document.getElementById('body'), out = [];
  const check = (name, fn) => { try { const d = fn(); out.push({name, pass: d === true, detail: d === true ? '' : String(d)}); }
    catch (e) { out.push({name, pass:false, detail:String(e)}); } };
  const blocks = () => Array.from(be.children).map(e => ({t:e.dataset.t||'p', text:e.textContent}));
  const key = (k, mods) => be.dispatchEvent(new KeyboardEvent('keydown', Object.assign({key:k, bubbles:true, cancelable:true}, mods||{})));
  const reset = () => { S.renderEditor(''); S.commitEditor(); S.flushEditorHistory();
    const b = be.lastElementChild, r = document.createRange(); r.selectNodeContents(b); r.collapse(false);
    const sel = getSelection(); sel.removeAllRanges(); sel.addRange(r); be.focus(); };

  check('undo of typed text removes the code block it emptied', () => {
    reset(); S.setBlockType(be.firstElementChild, 'code'); S.commitEditor(); S.flushEditorHistory();
    document.execCommand('insertText', false, 'hello'); S.flushEditorHistory();
    if (!blocks().some(b => b.t === 'code' && b.text === 'hello')) return 'before undo=' + JSON.stringify(blocks());
    key('z', {ctrlKey:true});
    const b = blocks();
    if (b.some(x => x.t === 'code')) return 'code block survived=' + JSON.stringify(b);
    if (S.serializeEditor() !== '') return 'body=' + JSON.stringify(S.serializeEditor());
    return true;
  });

  check('redo restores the code block and its text', () => {
    key('z', {ctrlKey:true, shiftKey:true});
    const b = blocks();
    if (!b.some(x => x.t === 'code' && x.text === 'hello')) return 'after redo=' + JSON.stringify(b);
    key('z', {ctrlKey:true});
    if (blocks().some(x => x.t === 'code')) return 'undo after redo=' + JSON.stringify(blocks());
    key('y', {ctrlKey:true});
    if (!blocks().some(x => x.t === 'code' && x.text === 'hello')) return 'redo cycle=' + JSON.stringify(blocks());
    return true;
  });

  check('undo of a formatting change removes the block', () => {
    reset();
    key('`', {ctrlKey:true, code:'Backquote'}); S.flushEditorHistory();
    if (!blocks().some(b => b.t === 'code')) return 'no code block=' + JSON.stringify(blocks());
    key('z', {ctrlKey:true});
    if (blocks().some(b => b.t === 'code')) return 'block survived=' + JSON.stringify(blocks());
    key('z', {ctrlKey:true, shiftKey:true});
    if (!blocks().some(b => b.t === 'code')) return 'redo failed=' + JSON.stringify(blocks());
    return true;
  });

  check('multi-step typing undo and redo in order', () => {
    reset();
    document.execCommand('insertText', false, 'a'); S.flushEditorHistory();
    document.execCommand('insertText', false, 'b'); S.flushEditorHistory();
    if (!blocks()[0].text.endsWith('ab')) return 'typed=' + JSON.stringify(blocks());
    key('z', {ctrlKey:true});
    if (!blocks()[0].text.endsWith('a')) return 'undo1=' + JSON.stringify(blocks());
    key('z', {ctrlKey:true});
    if (blocks()[0].text !== '') return 'undo2=' + JSON.stringify(blocks());
    key('z', {ctrlKey:true, shiftKey:true});
    if (!blocks()[0].text.endsWith('a')) return 'redo1=' + JSON.stringify(blocks());
    key('y', {ctrlKey:true});
    if (!blocks()[0].text.endsWith('ab')) return 'redo2=' + JSON.stringify(blocks());
    return true;
  });

  check('new edits clear the redo stack', () => {
    reset();
    document.execCommand('insertText', false, 'x'); S.flushEditorHistory();
    key('z', {ctrlKey:true});
    if (S.getEditorHistory().redo !== 1) return 'redo stack=' + JSON.stringify(S.getEditorHistory());
    document.execCommand('insertText', false, 'y'); S.flushEditorHistory();
    if (S.getEditorHistory().redo !== 0) return 'redo not cleared=' + JSON.stringify(S.getEditorHistory());
    return true;
  });

  check('loading another note starts a fresh undo stream', () => {
    reset();
    document.execCommand('insertText', false, 'note one'); S.flushEditorHistory();
    if (S.getEditorHistory().undo === 0) return 'history not recorded';
    S.renderEditor('new note'); S.flushEditorHistory();
    if (S.getEditorHistory().undo !== 0 || S.getEditorHistory().redo !== 0)
      return 'history=' + JSON.stringify(S.getEditorHistory());
    return true;
  });

  check('undo of a paste still restores the exact block structure', () => {
    reset(); S.setBlockType(be.firstElementChild, 'code'); S.commitEditor(); S.flushEditorHistory();
    const before = S.serializeEditor();
    const dt = new DataTransfer(); dt.setData('text/plain', 'one\ntwo\nthree');
    be.focus(); be.dispatchEvent(new ClipboardEvent('paste', {clipboardData:dt, bubbles:true, cancelable:true}));
    if (blocks().filter(b => b.t === 'code').length !== 3) return 'paste=' + JSON.stringify(blocks());
    key('z', {ctrlKey:true});
    const b = blocks();
    if (b.length !== 1 || b[0].t !== 'code' || b[0].text !== '') return 'after undo=' + JSON.stringify(b);
    if (S.serializeEditor() !== before) return 'body=' + JSON.stringify(S.serializeEditor());
    return true;
  });

  return out;
})()'''
import json
results = js(SUITE)
for r in results:
    print(("PASS " if r["pass"] else "FAIL ") + r["name"] + (("  -> " + r["detail"][:400]) if not r["pass"] else ""))
print("UNDO %d/%d passed" % (sum(1 for r in results if r["pass"]), len(results)))
