"""Partial-selection code formatting: only the selected words become code.

Run with:
    exec(open('/home/lukas/Desktop/apps/slate/tests/code_select_suite.py').read())
"""
import sys
import time

sys.path.insert(0, "/home/lukas/Desktop/apps/slate/tests")
from slate_test import build_harness

build_harness()
cdp("Network.setCacheDisabled", cacheDisabled=True)
new_tab("http://127.0.0.1:18769/tests/harness/index.html?v=cs%d" % int(time.time()))
wait_for_load()
js("localStorage.clear()")
goto_url("http://127.0.0.1:18769/tests/harness/index.html?v=csfresh%d" % int(time.time()))
wait_for_load()

SUITE = r'''(() => {
  const S = window.__slate, be = document.getElementById('body'), out = [];
  const check = (name, fn) => { try { const d = fn(); out.push({name, pass: d === true, detail: d === true ? '' : String(d)}); }
    catch (e) { out.push({name, pass:false, detail:String(e)}); } };
  const blocks = () => Array.from(be.children).map(e => ({t: e.dataset.t || 'p', text: e.textContent, html: e.innerHTML}));
  const key = (k, mods) => be.dispatchEvent(new KeyboardEvent('keydown', Object.assign({key:k, bubbles:true, cancelable:true}, mods||{})));

  /* set a selection over rendered-text offsets [a,b) inside one block */
  const select = (el, a, b) => {
    const walker = document.createTreeWalker(el, NodeFilter.SHOW_TEXT);
    let node, pos = 0, sn = null, so = 0, en = null, eo = 0;
    while ((node = walker.nextNode())) {
      const len = node.data.length;
      if (!sn && a <= pos + len) { sn = node; so = a - pos; }
      if (!en && b <= pos + len) { en = node; eo = b - pos; }
      pos += len;
    }
    const r = document.createRange();
    r.setStart(sn || el, so);
    r.setEnd(en || el, eo);
    const s = getSelection(); s.removeAllRanges(); s.addRange(r);
    el.focus ? el.focus() : null;
  };

  check('a selected word becomes code, neighbours stay text', () => {
    S.renderEditor('Hello world there'); S.commitEditor();
    const b0 = be.firstElementChild;
    select(b0, 6, 11);                       /* "world" */
    S.formatSelection('code');
    const b = blocks();
    if (b.length !== 3) return 'blocks=' + JSON.stringify(b);
    if (b[0].t !== 'p' || b[0].text !== 'Hello ') return 'before=' + JSON.stringify(b[0]);
    if (b[1].t !== 'code' || b[1].text !== 'world') return 'code=' + JSON.stringify(b[1]);
    if (b[2].t !== 'p' || b[2].text !== ' there') return 'after=' + JSON.stringify(b[2]);
    const body = S.serializeEditor();
    if (body !== 'Hello \n```\nworld\n```\n there') return 'body=' + JSON.stringify(body);
    return true;
  });

  check('a word at the start of a line leaves only the tail', () => {
    S.renderEditor('alpha beta'); S.commitEditor();
    select(be.firstElementChild, 0, 5);      /* "alpha" */
    S.formatSelection('code');
    const b = blocks();
    if (b.length !== 2 || b[0].t !== 'code' || b[0].text !== 'alpha') return 'blocks=' + JSON.stringify(b);
    if (b[1].t !== 'p' || b[1].text !== ' beta') return 'tail=' + JSON.stringify(b[1]);
    return true;
  });

  check('selecting part of two lines splits both ends', () => {
    S.renderEditor('alpha beta\ngamma delta'); S.commitEditor();
    const [a, c] = Array.from(be.children);
    /* from "beta" to "gamma" across the two blocks */
    const wa = document.createTreeWalker(a, NodeFilter.SHOW_TEXT);
    const na = wa.nextNode();
    const wc = document.createTreeWalker(c, NodeFilter.SHOW_TEXT);
    const nc = wc.nextNode();
    const r = document.createRange();
    r.setStart(na, 6); r.setEnd(nc, 5);
    const s = getSelection(); s.removeAllRanges(); s.addRange(r);
    S.formatSelection('code');
    const b = blocks();
    const flat = b.map(x => x.t + ':' + x.text);
    if (flat.length !== 4) return 'blocks=' + JSON.stringify(flat);
    if (flat[0] !== 'p:alpha ' || flat[1] !== 'code:beta' || flat[2] !== 'code:gamma' || flat[3] !== 'p: delta')
      return 'blocks=' + JSON.stringify(flat);
    return true;
  });

  check('inline formatting in the untouched part survives', () => {
    S.renderEditor('Hello **bold** world'); S.commitEditor();
    const b0 = be.firstElementChild;
    select(b0, 11, 16);                      /* "world" (markers are not rendered text) */
    S.formatSelection('code');
    const b = blocks();
    if (b.length !== 2) return 'blocks=' + JSON.stringify(b);
    if (!b[0].html.includes('<strong>bold</strong>')) return 'before html=' + b[0].html;
    if (b[1].t !== 'code' || b[1].text !== 'world') return 'code=' + JSON.stringify(b[1]);
    const body = S.serializeEditor();
    if (!body.includes('**bold**') || !body.includes('world')) return 'body=' + JSON.stringify(body);
    return true;
  });

  check('selecting the whole line still converts it whole', () => {
    S.renderEditor('only one line'); S.commitEditor();
    const b0 = be.firstElementChild;
    select(b0, 0, b0.textContent.length);
    S.formatSelection('code');
    const b = blocks();
    if (b.length !== 1 || b[0].t !== 'code' || b[0].text !== 'only one line') return 'blocks=' + JSON.stringify(b);
    return true;
  });

  check('a collapsed caret still converts the block (old behaviour)', () => {
    S.renderEditor('caret line'); S.commitEditor();
    const b0 = be.firstElementChild;
    const r = document.createRange(); r.selectNodeContents(b0); r.collapse(true);
    const s = getSelection(); s.removeAllRanges(); s.addRange(r);
    S.formatSelection('code');
    const b = blocks();
    /* the block converts; the usual empty paragraph above a first rich block may lead */
    if (!b.some(x => x.t === 'code' && x.text === 'caret line')) return 'blocks=' + JSON.stringify(b);
    return true;
  });

  check('undo restores the single paragraph after a partial code wrap', () => {
    S.renderEditor('Hello world there'); S.commitEditor();
    S.flushEditorHistory();
    select(be.firstElementChild, 6, 11);
    S.formatSelection('code');
    S.flushEditorHistory();
    if (blocks().length !== 3) return 'before undo=' + JSON.stringify(blocks());
    key('z', {ctrlKey:true});
    const b = blocks();
    if (b.length !== 1 || b[0].t !== 'p' || b[0].text !== 'Hello world there') return 'after undo=' + JSON.stringify(b);
    return true;
  });

  check('pressed via Ctrl+Backquote, only the selection changes', () => {
    S.renderEditor('one two three'); S.commitEditor();
    select(be.firstElementChild, 4, 7);      /* "two" */
    key('`', {ctrlKey:true, code:'Backquote'});
    const b = blocks();
    if (b.length !== 3 || b[1].t !== 'code' || b[1].text !== 'two') return 'blocks=' + JSON.stringify(b);
    if (b[0].text !== 'one ' || b[2].text !== ' three') return 'blocks=' + JSON.stringify(b);
    return true;
  });

  return out;
})()'''
results = js(SUITE)
for r in results:
    print(("PASS " if r["pass"] else "FAIL ") + r["name"] + (("  -> " + r["detail"][:400]) if not r["pass"] else ""))
print("CODE-SELECT %d/%d passed" % (sum(1 for r in results if r["pass"]), len(results)))
