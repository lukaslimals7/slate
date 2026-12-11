"""Browser regression suite for Slate's paste + undo behaviour.

Run with Hermes browser tool:
    exec(open('/home/lukas/Desktop/apps/slate/tests/paste_suite.py').read())

It regenerates tests/harness/index.html from the shipped index.html, then drives
the real paste/undo handlers with synthetic ClipboardEvents and KeyboardEvents.
"""
import sys
import time
from pathlib import Path

sys.path.insert(0, "/home/lukas/Desktop/apps/slate/tests")
from slate_test import build_harness

build_harness()
cdp("Network.setCacheDisabled", cacheDisabled=True)
new_tab("http://127.0.0.1:18768/tests/harness/index.html?v=suite%d" % int(time.time()))
wait_for_load()
js("localStorage.clear()")
goto_url("http://127.0.0.1:18768/tests/harness/index.html?v=fresh%d" % int(time.time()))
wait_for_load()

SUITE = r'''(() => {
  const S = window.__slate, be = document.getElementById('body');
  const results = [];
  const caretEnd = () => {
    const b = be.lastElementChild;
    const r = document.createRange(); r.selectNodeContents(b); r.collapse(false);
    const sel = getSelection(); sel.removeAllRanges(); sel.addRange(r);
  };
  const reset = () => {
    S.renderEditor(''); S.commitEditor(); S.flushEditorHistory(); caretEnd(); be.focus();
  };
  const paste = (text, html) => {
    const dt = new DataTransfer();
    if (text != null) dt.setData('text/plain', text);
    if (html != null) dt.setData('text/html', html);
    be.focus();
    be.dispatchEvent(new ClipboardEvent('paste', {clipboardData: dt, bubbles: true, cancelable: true}));
  };
  const keydown = (key, mods) => {
    const e = new KeyboardEvent('keydown', Object.assign({key, bubbles: true, cancelable: true}, mods || {}));
    be.dispatchEvent(e);
    return !e.defaultPrevented;
  };
  const blocks = () => Array.from(be.children).map(b => ({
    t: b.dataset.t || 'p', text: b.textContent, html: b.innerHTML
  }));
  const check = (name, fn) => {
    try { const d = fn(); results.push({name, pass: d === true, detail: d === true ? '' : String(d)}); }
    catch (err) { results.push({name, pass: false, detail: String(err)}); }
  };

  check('code paste keeps every line inside the code block', () => {
    reset(); S.setBlockType(be.firstElementChild, 'code'); S.commitEditor();
    S.flushEditorHistory();
    window.__beforeBody = S.serializeEditor(); caretEnd();
    paste('alpha\nbeta\n  gamma');
    const b = blocks();
    const want = ['alpha', 'beta', '  gamma'];
    if (b.length !== 3 || b.some((x, i) => x.t !== 'code' || x.text !== want[i]))
      return 'blocks=' + JSON.stringify(b);
    const body = S.serializeEditor();
    if (body !== '```\nalpha\nbeta\n  gamma\n```') return 'body=' + JSON.stringify(body);
    return true;
  });

  check('one undo restores the empty code block after a paste', () => {
    const allowed = keydown('z', {ctrlKey: true});
    const b = blocks();
    if (b.length !== 1 || b[0].t !== 'code' || b[0].text !== '')
      return 'after undo blocks=' + JSON.stringify(b) + ' nativeFallback=' + allowed;
    if (S.serializeEditor() !== window.__beforeBody)
      return 'body=' + JSON.stringify(S.serializeEditor()) + ' before=' + JSON.stringify(window.__beforeBody);
    return true;
  });

  check('markdown paste renders and round-trips inline bold / mark / code', () => {
    reset();
    const md = '# Head\n**bold** and ==mark== and `code`\n- item\n```\ncode line\n```';
    paste(md);
    const b = blocks();
    if (b.length !== 4 || b[0].t !== 'h1' || b[2].t !== 'ul' || b[3].t !== 'code')
      return 'blocks=' + JSON.stringify(b.map(x => x.t + ':' + x.text));
    const p = be.children[1];
    if (!p.querySelector('strong') || !p.querySelector('mark') || !p.querySelector('code'))
      return 'inline html=' + p.innerHTML;
    const body = S.serializeEditor();
    if (body !== md) return 'body=' + JSON.stringify(body);
    return true;
  });

  check('one undo restores the paragraph after a markdown paste, redo brings it back', () => {
    const allowed = keydown('z', {ctrlKey: true});
    if (S.serializeEditor() !== '') return 'after undo body=' + JSON.stringify(S.serializeEditor()) + ' nativeFallback=' + allowed;
    keydown('z', {ctrlKey: true, shiftKey: true});
    const md = '# Head\n**bold** and ==mark== and `code`\n- item\n```\ncode line\n```';
    if (S.serializeEditor() !== md) return 'after redo body=' + JSON.stringify(S.serializeEditor());
    return true;
  });

  check('HTML paste preserves bold / highlight / italic / code', () => {
    reset();
    paste('bold mark italic code', '<div><b>bold</b> <mark>mark</mark> <i>italic</i> <code>code</code></div>');
    const p = be.firstElementChild;
    if (!p.querySelector('strong') || !p.querySelector('mark') || !p.querySelector('em') || !p.querySelector('code'))
      return 'html=' + p.innerHTML;
    const want = '**bold** ==mark== *italic* `code`';
    if (S.serializeEditor() !== want) return 'body=' + JSON.stringify(S.serializeEditor());
    return true;
  });

  check('stored markdown renders and serializes back unchanged', () => {
    const md = '# Head\n**bold** with ==mark== and `x` and https://example.com\n- item\n```\nraw **not bold**\n```';
    S.renderEditor(md);
    const got = S.serializeEditor();
    /* renderEditor deliberately puts an empty paragraph above the first rich block */
    if (got.replace(/^\n/, '') !== md) return 'got=' + JSON.stringify(got);
    return true;
  });

  check('pasting a fence into a code block stays literal', () => {
    reset(); S.setBlockType(be.firstElementChild, 'code'); S.commitEditor(); S.flushEditorHistory(); caretEnd();
    paste('line one\n```\nline two');
    const b = blocks();
    if (b.length !== 3 || b.some(x => x.t !== 'code')) return 'blocks=' + JSON.stringify(b);
    if (b[1].text !== '```') return 'fence line=' + JSON.stringify(b[1].text);
    return true;
  });

  check('long pasted code folds to a short preview', () => {
    reset();
    const lines = [];
    for (let i = 1; i <= 20; i++) lines.push('line ' + i);
    paste('```\n' + lines.join('\n') + '\n```');
    const code = Array.from(be.querySelectorAll('.ln[data-t="code"]'));
    if (!code.length || !code[0].classList.contains('code-folded')) return 'folded=false';
    const visible = code.filter(x => !x.classList.contains('code-fold-hidden'));
    const hidden = code.filter(x => x.classList.contains('code-fold-hidden'));
    if (visible.length !== 8 || hidden.length !== 12)
      return 'visible=' + visible.length + ' hidden=' + hidden.length;
    const end = be.querySelector('.code-fold-end');
    const btn = end && end.querySelector('.code-fold-toggle');
    if (!btn || btn.dataset.more !== '12') return 'button=' + (btn ? btn.dataset.more : 'none');
    if (btn.textContent !== '') return 'fold ui leaked into code=' + JSON.stringify(btn.textContent);
    const want = '```\n' + lines.join('\n') + '\n```';
    if (!S.serializeEditor().startsWith(want)) return 'body=' + JSON.stringify(S.serializeEditor());
    return true;
  });

  check('the fold state is stored on the note', () => {
    const n = S.activeNote();
    const folds = n && n.folds;
    if (!Array.isArray(folds) || folds.join(',') !== '0') return 'folds=' + JSON.stringify(folds);
    if (S.serializeEditor().indexOf('code-fold-toggle') !== -1) return 'fold ui leaked into body';
    return true;
  });

  check('stored folds come back when the note is rendered again', () => {
    const n = S.activeNote();
    S.renderEditor(n.body, n.folds);
    const code = Array.from(be.querySelectorAll('.ln[data-t="code"]'));
    if (!code.length || !code[0].classList.contains('code-folded')) return 'folded=false';
    const hidden = code.filter(x => x.classList.contains('code-fold-hidden')).length;
    if (hidden !== 12) return 'hidden=' + hidden;
    const btn = be.querySelector('.code-fold-end .code-fold-toggle');
    if (!btn || btn.dataset.more !== '12') return 'button=' + (btn ? btn.dataset.more : 'none');
    return true;
  });

  check('the folded code opens again from its button', () => {
    const btn = be.querySelector('.code-fold-end .code-fold-toggle');
    if (!btn) return 'no fold button';
    btn.click();
    const code = Array.from(be.querySelectorAll('.ln[data-t="code"]'));
    if (code[0].classList.contains('code-folded')) return 'still folded';
    if (code.some(x => x.classList.contains('code-fold-hidden'))) return 'lines still hidden';
    if (code[code.length - 1].textContent !== 'line 20') return 'last=' + code[code.length - 1].textContent;
    const folds = S.activeNote().folds;
    if (!Array.isArray(folds) || folds.length) return 'stored folds=' + JSON.stringify(folds);
    return true;
  });

  check('a manual collapse is stored too', () => {
    const codeLines = () => Array.from(be.querySelectorAll('.ln[data-t="code"]'));
    let btn = codeLines().pop().querySelector('.code-fold-toggle');
    if (!btn) return 'no fold button';
    btn.click();
    let code = codeLines();
    if (!code[0].classList.contains('code-folded')) return 'not folded';
    if (JSON.stringify(S.activeNote().folds) !== '[0]') return 'folds=' + JSON.stringify(S.activeNote().folds);
    btn = be.querySelector('.code-fold-end .code-fold-toggle');
    if (!btn) return 'no expand button';
    btn.click();
    code = codeLines();
    if (code[0].classList.contains('code-folded')) return 'not expanded again';
    return true;
  });

  return results;
})()'''

import json
results = js(SUITE)
for r in results:
    print(("PASS " if r["pass"] else "FAIL ") + r["name"] + (("  -> " + r["detail"][:400]) if not r["pass"] else ""))
print("TOTAL %d/%d passed" % (sum(1 for r in results if r["pass"]), len(results)))
