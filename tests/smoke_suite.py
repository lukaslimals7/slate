"""Smoke checks for editor paths that the paste fix must not break.

Run with:
    exec(open('/home/lukas/Desktop/apps/slate/tests/smoke_suite.py').read())
"""
import sys
import time
from pathlib import Path

sys.path.insert(0, "/home/lukas/Desktop/apps/slate/tests")
from slate_test import build_harness

build_harness()
cdp("Network.setCacheDisabled", cacheDisabled=True)
URL = "http://127.0.0.1:18768/tests/harness/index.html?v=smoke%d" % int(time.time())
new_tab(URL)
wait_for_load()
js("localStorage.clear()")
goto_url(URL + "&fresh=1")
wait_for_load()

SMOKE = r'''(() => {
  const S = window.__slate, be = document.getElementById('body'), out = [];
  const check = (name, fn) => { try { const d = fn(); out.push({name, pass: d === true, detail: d === true ? '' : String(d)}); }
    catch (e) { out.push({name, pass:false, detail:String(e)}); } };
  const reset = () => { S.renderEditor(''); S.commitEditor(); S.flushEditorHistory(); const b = be.lastElementChild;
    const r = document.createRange(); r.selectNodeContents(b); r.collapse(false);
    const s = getSelection(); s.removeAllRanges(); s.addRange(r); be.focus(); };
  const key = (k, mods) => be.dispatchEvent(new KeyboardEvent('keydown', Object.assign({key:k, bubbles:true, cancelable:true}, mods||{})));
  const blocks = () => Array.from(be.children).map(e => ({t:e.dataset.t||'p', html:e.innerHTML, text:e.textContent}));

  check('typed marker becomes a block, inline markers render on leaving the line', () => {
    reset(); document.execCommand('insertText', false, '# Head');
    const h = blocks()[0];
    if (h.t !== 'h1' || h.text !== 'Head') return 'heading=' + JSON.stringify(h);
    S.setCaretOffset(be.firstElementChild, 0);
    document.execCommand('insertText', false, '**typed bold**');
    /* leave the block so linkifyBlock renders it */
    document.execCommand('insertParagraph');
    const p = blocks().find(b => b.text === 'typed bold');
    if (!p || !p.html.includes('<strong>')) return 'inline=' + JSON.stringify(blocks());
    return true;
  });

  check('Enter after bold text starts a clean paragraph', () => {
    const b = blocks().find(x => x.text === 'typed bold');
    const el = Array.from(be.children).find(x => x.textContent === b.text);
    S.setCaretOffset(el, 999);
    key('Enter');
    const last = blocks()[blocks().length - 1];
    if (last.html.includes('<strong>') || last.html.includes('<code>')) return 'new block=' + JSON.stringify(last);
    return true;
  });

  check('Backspace at offset 0 turns a heading back into a paragraph', () => {
    reset(); document.execCommand('insertText', false, '# Head');
    S.setCaretOffset(be.firstElementChild, 0);
    key('Backspace');
    const b = blocks()[0];
    if (b.t !== 'p' || b.text !== 'Head') return 'block=' + JSON.stringify(b);
    return true;
  });

  check('URLs still become links when the caret leaves the line', () => {
    reset(); document.execCommand('insertText', false, 'see https://example.com now');
    document.execCommand('insertParagraph');
    const a = be.querySelector('a[href^="https://example.com"]');
    if (!a) return 'html=' + JSON.stringify(blocks());
    if (S.serializeEditor().indexOf('https://example.com') === -1) return 'body=' + S.serializeEditor();
    return true;
  });

  check('code run keeps its copyable text through a paste', () => {
    reset(); const dt = new DataTransfer();
    dt.setData('text/plain', '```\nfirst **literal**\nsecond ==literal==\n```');
    be.focus(); be.dispatchEvent(new ClipboardEvent('paste', {clipboardData:dt, bubbles:true, cancelable:true}));
    const body = S.serializeEditor();
    if (!body.includes('first **literal**\nsecond ==literal==')) return 'body=' + JSON.stringify(body);
    const copy = Array.from(be.querySelectorAll('.ln[data-t="code"]')).map(e => e.textContent).join('\n');
    if (copy !== 'first **literal**\nsecond ==literal==') return 'copy=' + JSON.stringify(copy);
    return true;
  });

  check('delete uses a bin icon, not an X', () => {
    const b = document.getElementById('deleteBtn');
    if (!b) return 'no delete button';
    if (!b.querySelector('svg')) return 'no svg inside';
    if (b.textContent.trim()) return 'still has text: ' + b.textContent.trim();
    if (!/delete/i.test(b.getAttribute('title') || '')) return 'title=' + b.getAttribute('title');
    if (b.querySelectorAll('path').length < 3) return 'icon too simple';
    return true;
  });

  return out;
})()'''
import json
results = js(SMOKE)
for r in results:
    print(("PASS " if r["pass"] else "FAIL ") + r["name"] + (("  -> " + r["detail"][:400]) if not r["pass"] else ""))
print("SMOKE %d/%d passed" % (sum(1 for r in results if r["pass"]), len(results)))

# persistence: paste a marked-up document, wait past the debounce, reload, verify rendering
js(r'''(() => {
  const S = window.__slate, be = document.getElementById('body');
  S.renderEditor(''); S.commitEditor();
  const b = be.lastElementChild, r = document.createRange(); r.selectNodeContents(b); r.collapse(false);
  const sel = getSelection(); sel.removeAllRanges(); sel.addRange(r); be.focus();
  const dt = new DataTransfer();
  dt.setData('text/plain', '# Persist\n**bold** and ==mark==\n```\nraw text\n```');
  be.dispatchEvent(new ClipboardEvent('paste', {clipboardData:dt, bubbles:true, cancelable:true}));
  return S.serializeEditor();
})()''')
time.sleep(0.8)
goto_url(URL.replace("v=smoke", "v=reload"))
wait_for_load()
persisted = js(r'''(() => {
  const be = document.getElementById('body');
  const saved = JSON.parse(localStorage.getItem('slate.notes.v1') || '[]');
  const note = Array.isArray(saved) ? saved[0] : (saved.notes || [])[0];
  return {hasStrong: !!be.querySelector('strong'), hasMark: !!be.querySelector('mark'),
          hasCodeBlock: !!be.querySelector('.ln[data-t="code"]'),
          body: note ? note.body : '(no note)'};
})()''')
print("PERSIST", "PASS" if (persisted["hasStrong"] and persisted["hasMark"] and persisted["hasCodeBlock"]) else "FAIL", json.dumps(persisted)[:500])
