"""Divider block regression suite.

Run with:
    exec(open('/home/lukas/Desktop/apps/slate/tests/divider_suite.py').read())
"""
import sys
import time

sys.path.insert(0, "/home/lukas/Desktop/apps/slate/tests")
from slate_test import build_harness

build_harness()
cdp("Network.setCacheDisabled", cacheDisabled=True)
new_tab("http://127.0.0.1:18769/tests/harness/index.html?v=hr%d" % int(time.time()))
wait_for_load()
js("localStorage.clear()")
goto_url("http://127.0.0.1:18769/tests/harness/index.html?v=hrfresh%d" % int(time.time()))
wait_for_load()

SUITE = r'''(() => {
  const S = window.__slate, be = document.getElementById('body'), out = [];
  const check = (name, fn) => { try { const d = fn(); out.push({name, pass: d === true, detail: d === true ? '' : String(d)}); }
    catch (e) { out.push({name, pass:false, detail:String(e)}); } };
  const blocks = () => Array.from(be.children).map(e => ({t: e.dataset.t || 'p', text: e.textContent}));
  const key = (k, mods) => be.dispatchEvent(new KeyboardEvent('keydown', Object.assign({key:k, bubbles:true, cancelable:true}, mods||{})));
  const caretEnd = () => { const b = be.lastElementChild; const r = document.createRange(); r.selectNodeContents(b); r.collapse(false);
    const s = getSelection(); s.removeAllRanges(); s.addRange(r); be.focus(); };
  const reset = () => { S.renderEditor(''); S.commitEditor(); S.flushEditorHistory(); caretEnd(); };

  check('typing --- turns the line into a divider', () => {
    reset();
    document.execCommand('insertText', false, '---');
    S.flushEditorHistory();
    const b = blocks();
    if (b.length !== 1 || b[0].t !== 'hr') return 'blocks=' + JSON.stringify(b);
    if (S.serializeEditor() !== '---') return 'body=' + JSON.stringify(S.serializeEditor());
    return true;
  });

  check('stored --- renders as a divider and round-trips', () => {
    S.renderEditor('intro\n---\nafter');
    const b = blocks();
    if (b.length !== 3 || b[1].t !== 'hr') return 'blocks=' + JSON.stringify(b);
    const body = S.serializeEditor();
    if (body !== 'intro\n---\nafter') return 'body=' + JSON.stringify(body);
    return true;
  });

  check('the toolbar divider lands between paragraphs', () => {
    reset();
    document.execCommand('insertText', false, 'above');
    const p = be.lastElementChild;
    S.setCaretOffset(p, 999);
    S.insertDivider();
    const b = blocks();
    if (b.length !== 3 || b[0].text !== 'above' || b[1].t !== 'hr' || b[2].t !== 'p') return 'blocks=' + JSON.stringify(b);
    if (S.serializeEditor() !== 'above\n---\n') return 'body=' + JSON.stringify(S.serializeEditor());
    return true;
  });

  check('an empty paragraph becomes the divider in place', () => {
    reset();
    S.insertDivider();
    const b = blocks();
    if (b.length !== 2 || b[0].t !== 'hr' || b[1].t !== 'p') return 'blocks=' + JSON.stringify(b);
    return true;
  });

  check('Enter on a divider opens a paragraph after it', () => {
    S.renderEditor('one\n---\ntwo');
    const hr = be.querySelector('.ln[data-t="hr"]');
    const r = document.createRange(); r.selectNodeContents(hr); r.collapse(true);
    const sel = getSelection(); sel.removeAllRanges(); sel.addRange(r);
    key('Enter');
    const b = blocks();
    const idx = b.findIndex(x => x.t === 'hr');
    if (idx < 0 || b[idx + 1].t !== 'p') return 'blocks=' + JSON.stringify(b);
    return true;
  });

  check('Backspace removes a divider whole', () => {
    S.renderEditor('one\n---\ntwo');
    const hr = be.querySelector('.ln[data-t="hr"]');
    const r = document.createRange(); r.selectNodeContents(hr); r.collapse(true);
    const sel = getSelection(); sel.removeAllRanges(); sel.addRange(r);
    key('Backspace');
    if (blocks().some(x => x.t === 'hr')) return 'blocks=' + JSON.stringify(blocks());
    if (S.serializeEditor() !== 'one\ntwo') return 'body=' + JSON.stringify(S.serializeEditor());
    return true;
  });

  check('typing on a divider turns it back into a paragraph', () => {
    S.renderEditor('---');
    const hr = be.querySelector('.ln[data-t="hr"]');
    const r = document.createRange(); r.selectNodeContents(hr); r.collapse(true);
    const sel = getSelection(); sel.removeAllRanges(); sel.addRange(r);
    document.execCommand('insertText', false, 'x');
    S.flushEditorHistory();
    const b = blocks();
    const last = b[b.length - 1];
    if (last.t !== 'p' || last.text !== 'x') return 'blocks=' + JSON.stringify(b);
    if (b.some(x => x.t === 'hr')) return 'divider survived typing: ' + JSON.stringify(b);
    return true;
  });

  check('undo removes an inserted divider', () => {
    reset();
    document.execCommand('insertText', false, 'above');
    S.flushEditorHistory();
    S.setCaretOffset(be.lastElementChild, 999);
    S.insertDivider();
    S.flushEditorHistory();
    if (!blocks().some(b => b.t === 'hr')) return 'divider missing before undo';
    key('z', {ctrlKey:true});
    const b = blocks();
    if (b.some(x => x.t === 'hr')) return 'divider survived undo: ' + JSON.stringify(b);
    return true;
  });

  check('a divider at the top still gets a paragraph above it', () => {
    S.renderEditor('---\ntext');
    const b = blocks();
    if (b[0].t !== 'p' || b[1].t !== 'hr') return 'blocks=' + JSON.stringify(b);
    return true;
  });

  check('pasting --- creates a divider', () => {
    reset();
    const dt = new DataTransfer();
    dt.setData('text/plain', 'a\n---\nb');
    be.focus();
    be.dispatchEvent(new ClipboardEvent('paste', {clipboardData: dt, bubbles:true, cancelable:true}));
    const b = blocks();
    if (b.length !== 3 || b[1].t !== 'hr') return 'blocks=' + JSON.stringify(b);
    if (S.serializeEditor() !== 'a\n---\nb') return 'body=' + JSON.stringify(S.serializeEditor());
    return true;
  });

  return out;
})()'''
results = js(SUITE)
for r in results:
    print(("PASS " if r["pass"] else "FAIL ") + r["name"] + (("  -> " + r["detail"][:400]) if not r["pass"] else ""))
print("DIVIDER %d/%d passed" % (sum(1 for r in results if r["pass"]), len(results)))
