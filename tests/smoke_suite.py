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

  check('the notes pane toggles and remembers its state', () => {
    const btn = document.getElementById('sideBtn'), a = document.getElementById('app');
    if (!btn) return 'no side toggle';
    if (a.classList.contains('side-collapsed')) btn.click();
    if (a.classList.contains('side-collapsed')) return 'did not expand';
    btn.click();
    if (!a.classList.contains('side-collapsed')) return 'did not collapse';
    if (btn.getAttribute('aria-pressed') !== 'true') return 'aria=' + btn.getAttribute('aria-pressed');
    if (localStorage.getItem('slate.side.v1') !== '1') return 'stored=' + localStorage.getItem('slate.side.v1');
    btn.click();
    if (a.classList.contains('side-collapsed')) return 'did not expand again';
    if (localStorage.getItem('slate.side.v1') !== '0') return 'stored2=' + localStorage.getItem('slate.side.v1');
    return true;
  });

  check('accent moods change and persist', () => {
    const btn = document.getElementById('themeBtn'), pop = document.getElementById('themePop'), root = document.documentElement;
    const side = document.getElementById('sidebar');
    const sideBg = () => getComputedStyle(side).backgroundColor;
    const editorBg = () => getComputedStyle(document.querySelector('.editor-pane')).backgroundColor;
    btn.click();
    if (!pop.classList.contains('show')) return 'pop did not open';
    const capp = pop.querySelector('[data-accent-set="cappuccino"]');
    if (!capp) return 'no cappuccino swatch';
    capp.click();
    if (root.getAttribute('data-accent') !== 'cappuccino') return 'accent=' + root.getAttribute('data-accent');
    if (localStorage.getItem('slate.accent.v1') !== 'cappuccino') return 'stored=' + localStorage.getItem('slate.accent.v1');
    if (sideBg() !== 'rgb(251, 247, 241)') return 'cappuccino pane=' + sideBg();
    if (editorBg() !== 'rgb(255, 252, 247)') return 'cappuccino editor=' + editorBg();
    const min = pop.querySelector('[data-accent-set="minimal"]');
    if (!min) return 'no minimal swatch';
    min.click();
    if (root.getAttribute('data-accent') !== 'minimal') return 'minimal=' + root.getAttribute('data-accent');
    if (sideBg() !== 'rgb(250, 249, 246)') return 'minimal pane=' + sideBg();
    if (editorBg() !== 'rgb(253, 252, 250)') return 'minimal editor=' + editorBg();
    pop.querySelector('[data-theme-set="dark"]').click();
    if (root.getAttribute('data-theme') !== 'dark') return 'dark=' + root.getAttribute('data-theme');
    if (sideBg() !== 'rgb(27, 26, 23)') return 'minimal dark pane=' + sideBg();
    if (editorBg() !== 'rgb(26, 25, 22)') return 'minimal dark editor=' + editorBg();
    pop.querySelector('[data-theme-set="light"]').click();
    if (root.getAttribute('data-theme') !== 'light') return 'light=' + root.getAttribute('data-theme');
    btn.click();
    if (pop.classList.contains('show')) return 'pop still open';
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
  const lines = []; for (let i = 1; i <= 20; i++) lines.push('line ' + i);
  dt.setData('text/plain', '# Persist\n**bold** and ==mark==\n```\n' + lines.join('\n') + '\n```');
  be.dispatchEvent(new ClipboardEvent('paste', {clipboardData:dt, bubbles:true, cancelable:true}));
  return S.serializeEditor();
})()''')
js("localStorage.setItem('slate.side.v1','1')")
js("localStorage.setItem('slate.accent.v1','cappuccino')")
time.sleep(0.8)
goto_url(URL.replace("v=smoke", "v=reload"))
wait_for_load()
persisted = js(r'''(() => {
  const be = document.getElementById('body');
  const saved = JSON.parse(localStorage.getItem('slate.notes.v1') || '[]');
  const note = Array.isArray(saved) ? saved[0] : (saved.notes || [])[0];
  const code = be.querySelectorAll('.ln[data-t="code"]');
  return {hasStrong: !!be.querySelector('strong'), hasMark: !!be.querySelector('mark'),
          hasCodeBlock: code.length === 20,
          folded: !!(code[0] && code[0].classList.contains('code-folded')),
          hidden: be.querySelectorAll('.code-fold-hidden').length,
          folds: note ? JSON.stringify(note.folds) : '(no note)',
          sideCollapsed: document.getElementById('app').classList.contains('side-collapsed'),
          accent: document.documentElement.getAttribute('data-accent'),
          accentColor: getComputedStyle(document.documentElement).getPropertyValue('--accent').trim(),
          sideBg: getComputedStyle(document.getElementById('sidebar')).backgroundColor,
          editorBg: getComputedStyle(document.querySelector('.editor-pane')).backgroundColor,
          body: note ? note.body : '(no note)'};
})()''')
ok = (persisted["hasStrong"] and persisted["hasMark"] and persisted["hasCodeBlock"]
      and persisted["folded"] and persisted["hidden"] == 12 and persisted["folds"] == "[0]"
      and persisted["sideCollapsed"] and persisted["accent"] == "cappuccino"
      and persisted["accentColor"] == "#9a6b45" and persisted["sideBg"] == "rgb(251, 247, 241)"
      and persisted["editorBg"] == "rgb(255, 252, 247)")
print("PERSIST", "PASS" if ok else "FAIL", json.dumps(persisted)[:500])
