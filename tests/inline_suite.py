"""Inline formatting suite: bold, italic, strikethrough.

Run with:
    exec(open('/home/lukas/Desktop/apps/slate/tests/inline_suite.py').read())
"""
import sys
import time

sys.path.insert(0, "/home/lukas/Desktop/apps/slate/tests")
from slate_test import build_harness

build_harness()
cdp("Network.setCacheDisabled", cacheDisabled=True)
new_tab("http://127.0.0.1:18769/tests/harness/index.html?v=in%d" % int(time.time()))
wait_for_load()
js("localStorage.clear()")
goto_url("http://127.0.0.1:18769/tests/harness/index.html?v=infresh%d" % int(time.time()))
wait_for_load()

SUITE = r'''(() => {
  const S = window.__slate, be = document.getElementById('body'), out = [];
  const check = (name, fn) => { try { const d = fn(); out.push({name, pass: d === true, detail: d === true ? '' : String(d)}); }
    catch (e) { out.push({name, pass:false, detail:String(e)}); } };
  const blocks = () => Array.from(be.children).map(e => ({t: e.dataset.t || 'p', text: e.textContent, html: e.innerHTML}));
  const key = (k, mods) => be.dispatchEvent(new KeyboardEvent('keydown', Object.assign({key:k, bubbles:true, cancelable:true}, mods||{})));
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
    be.focus();
  };
  const setup = (text) => { S.renderEditor(text); S.commitEditor(); S.flushEditorHistory(); return be.firstElementChild; };

  check('bold wraps the selection and serializes as **', () => {
    const b0 = setup('make this bold');
    select(b0, 5, 9);                        /* "this" */
    S.applyInline('bold');
    const b = blocks()[0];
    if (!/<(b|strong)>/i.test(b.html)) return 'html=' + b.html;
    const body = S.serializeEditor();
    if (!body.includes('**this**')) return 'body=' + JSON.stringify(body);
    return true;
  });

  check('bold toggles off again', () => {
    const b0 = be.firstElementChild;
    select(b0, 5, 9);
    S.applyInline('bold');
    const body = S.serializeEditor();
    if (body.includes('**this**')) return 'still bold=' + JSON.stringify(body);
    return true;
  });

  check('italic wraps the selection and serializes as *', () => {
    const b0 = setup('make this italic');
    select(b0, 5, 9);
    S.applyInline('italic');
    const b = blocks()[0];
    if (!/<(i|em)>/i.test(b.html)) return 'html=' + b.html;
    const body = S.serializeEditor();
    if (!body.includes('*this*')) return 'body=' + JSON.stringify(body);
    return true;
  });

  check('strikethrough wraps the selection and serializes as ~~', () => {
    const b0 = setup('remove this word');
    select(b0, 7, 11);                       /* "this" */
    S.applyInline('strike');
    const b = blocks()[0];
    if (!/<(s|strike|del)>/i.test(b.html)) return 'html=' + b.html;
    const body = S.serializeEditor();
    if (!body.includes('~~this~~')) return 'body=' + JSON.stringify(body);
    return true;
  });

  check('a stored ~~strike~~ renders back as a struck element', () => {
    S.renderEditor('keep ~~old~~ note');
    const b = blocks()[0];
    if (!/<(s|strike|del)>/i.test(b.html)) return 'html=' + b.html;
    if (S.serializeEditor() !== 'keep ~~old~~ note') return 'body=' + JSON.stringify(S.serializeEditor());
    return true;
  });

  check('the toolbar B button applies bold and keeps the selection', () => {
    const b0 = setup('toolbar bold test');
    select(b0, 8, 12);                       /* "bold" */
    const btn = document.querySelector('#editorTools [data-inline="bold"]');
    btn.dispatchEvent(new MouseEvent('mousedown', {bubbles:true, cancelable:true}));
    btn.click();
    const body = S.serializeEditor();
    if (!body.includes('**bold**')) return 'body=' + JSON.stringify(body);
    return true;
  });

  check('Ctrl+B applies bold from the keyboard', () => {
    const b0 = setup('keyboard bold test');
    select(b0, 9, 13);                       /* "bold" */
    key('b', {ctrlKey:true, code:'KeyB'});
    const body = S.serializeEditor();
    if (!body.includes('**bold**')) return 'body=' + JSON.stringify(body);
    return true;
  });

  check('Ctrl+Shift+X strikes the selection', () => {
    const b0 = setup('keyboard strike test');
    select(b0, 9, 15);                       /* "strike" */
    key('X', {ctrlKey:true, shiftKey:true, code:'KeyX'});
    const body = S.serializeEditor();
    if (!body.includes('~~strike~~')) return 'body=' + JSON.stringify(body);
    return true;
  });

  check('pasted HTML strikethrough becomes ~~text~~', () => {
    S.renderEditor(''); S.commitEditor();
    be.focus();
    const dt = new DataTransfer();
    dt.setData('text/plain', 'gone later');
    dt.setData('text/html', '<div><s>gone</s> later</div>');
    be.dispatchEvent(new ClipboardEvent('paste', {clipboardData: dt, bubbles:true, cancelable:true}));
    const body = S.serializeEditor();
    if (!body.includes('~~gone~~')) return 'body=' + JSON.stringify(body);
    return true;
  });

  check('inline buttons report their pressed state', () => {
    const b0 = setup('state check');
    select(b0, 6, 11);
    S.applyInline('bold');
    S.syncInline();
    const btn = document.querySelector('#editorTools [data-inline="bold"]');
    if (!btn.classList.contains('on')) return 'not pressed';
    select(b0, 0, 0);
    S.syncInline();
    if (btn.classList.contains('on')) return 'still pressed at plain caret';
    return true;
  });

  check('bold then italic combines as ***text*** and renders nested', () => {
    const b0 = setup('mix this up');
    select(b0, 4, 8);
    S.applyInline('bold');
    S.applyInline('italic');
    const body = S.serializeEditor();
    if (!body.includes('***this***')) return 'body=' + JSON.stringify(body);
    S.renderEditor(body);
    const html = blocks()[0].html;
    if (!/<strong><em>|<em><strong>/.test(html)) return 'html=' + html;
    return true;
  });

  check('strike and bold nest and round-trip', () => {
    S.renderEditor('keep **~~old~~** note');
    const html = blocks()[0].html;
    if (!/<strong><del>|<del><strong>/.test(html)) return 'html=' + html;
    if (S.serializeEditor() !== 'keep **~~old~~** note') return 'body=' + JSON.stringify(S.serializeEditor());
    const doc = S.noteDoc({ id:'n1', title:'N', body:'keep **~~old~~** note' });
    if (!S.docMarkdown(doc, {id:'n1', title:'N'}).includes('**~~old~~**')) return 'md=' + S.docMarkdown(doc, {id:'n1', title:'N'});
    return true;
  });

  return out;
})()'''
results = js(SUITE)
for r in results:
    print(("PASS " if r["pass"] else "FAIL ") + r["name"] + (("  -> " + r["detail"][:400]) if not r["pass"] else ""))
print("INLINE %d/%d passed" % (sum(1 for r in results if r["pass"]), len(results)))
