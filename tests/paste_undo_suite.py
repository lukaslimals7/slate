"""Repro/regression for: paste code snippet -> undo breaks it / duplicates it /
splits blank lines; slash after undo.

Run with: python3 tests/run_suite.py tests/paste_undo_suite.py
"""
import sys
import time

sys.path.insert(0, "/home/lukas/Desktop/apps/slate/tests")
from slate_test import build_harness

build_harness()
cdp("Network.setCacheDisabled", cacheDisabled=True)
new_tab("http://127.0.0.1:18768/tests/harness/index.html?v=repro%d" % int(time.time()))
wait_for_load()
js("localStorage.clear()")
goto_url("http://127.0.0.1:18768/tests/harness/index.html?v=reprofresh%d" % int(time.time()))
wait_for_load()

SUITE = r'''(() => {
  const S = window.__slate, be = document.getElementById('body'), out = [];
  const check = (name, fn) => { try { const d = fn(); out.push({name, pass: d === true, detail: d === true ? '' : String(d)}); }
    catch (e) { out.push({name, pass:false, detail:String(e)}); } };
  const blocks = () => Array.from(be.children).map(b => ({t: b.dataset.t || 'p', text: b.textContent, html: b.innerHTML}));
  const codeRuns = () => {
    const bs = blocks(); const runs = []; let i = 0;
    while (i < bs.length) {
      if (bs[i].t !== 'code') { i++; continue; }
      let j = i; while (j + 1 < bs.length && bs[j + 1].t === 'code') j++;
      runs.push(bs.slice(i, j + 1)); i = j + 1;
    }
    return runs;
  };
  const foldedRuns = () => codeRuns().filter(r => r[0] && r[0]._folded);
  const caretEnd = () => { const b = be.lastElementChild; be.focus();
    const r = document.createRange(); r.selectNodeContents(b); r.collapse(false);
    const s = getSelection(); s.removeAllRanges(); s.addRange(r); return b; };
  const reset = () => { S.renderEditor(''); S.commitEditor(); S.flushEditorHistory(); caretEnd(); };
  const paste = (text) => { const dt = new DataTransfer(); dt.setData('text/plain', text);
    be.focus(); be.dispatchEvent(new ClipboardEvent('paste', {clipboardData: dt, bubbles:true, cancelable:true})); };
  const key = (k, mods) => be.dispatchEvent(new KeyboardEvent('keydown', Object.assign({key:k, bubbles:true, cancelable:true}, mods||{})));
  const undo = () => key('z', {ctrlKey:true});
  const redo = () => key('y', {ctrlKey:true});
  const dump = (label) => label + ' blocks=' + JSON.stringify(blocks().map(b => b.t + ':' + JSON.stringify(b.text))) +
    ' folds=' + JSON.stringify(S.activeNote().folds) + ' undo=' + S.getEditorHistory().undo + ' redo=' + S.getEditorHistory().redo;

  check('A paste fenced code into a paragraph, undo restores the single paragraph, no duplicates', () => {
    reset(); caretEnd();
    paste('```\nalpha\nbeta\n  gamma\n```');
    if (blocks().filter(b => b.t === 'code').length !== 3) return 'paste=' + dump('A1');
    undo();
    const b = blocks();
    if (b.length !== 1 || b[0].t !== 'p' || b[0].text !== '') return 'after undo=' + dump('A2');
    if (S.activeNote().folds.length) return 'folds not cleared=' + JSON.stringify(S.activeNote().folds);
    redo();
    const r = blocks();
    if (r.filter(x => x.t === 'code').length !== 3) return 'after redo=' + dump('A3');
    if (S.serializeEditor() !== '```\nalpha\nbeta\n  gamma\n```') return 'redo body=' + JSON.stringify(S.serializeEditor());
    return true;
  });

  check('B paste fenced code before text at caret start, undo restores the text paragraph', () => {
    reset();
    const p = be.firstElementChild; p.textContent = 'hello'; S.commitEditor(); S.flushEditorHistory(); caretEnd();
    S.setCaretOffset(p, 0);
    paste('```\nx1\nx2\n```');
    const after = blocks();
    if (!after.some(b => b.t === 'code' && b.text === 'x1') || !after.some(b => b.text === 'hello'))
      return 'paste=' + dump('B1');
    if (after.some(b => b.t === 'code' && /hello/.test(b.text))) return 'text glued into code=' + dump('B1b');
    undo();
    const b = blocks();
    if (b.length !== 1 || b[0].text !== 'hello') return 'after undo=' + dump('B2');
    if (S.activeNote().folds.length) return 'folds=' + JSON.stringify(S.activeNote().folds);
    return true;
  });

  check('C paste fenced code into an existing code block, undo restores it exactly', () => {
    reset(); S.setBlockType(be.firstElementChild, 'code'); S.commitEditor(); S.flushEditorHistory();
    const before = S.serializeEditor();
    paste('```\np1\np2\n```');
    if (!blocks().filter(b => b.t === 'code').length) return 'paste=' + dump('C1');
    undo();
    if (S.serializeEditor() !== before) return 'after undo=' + dump('C2');
    if (blocks().length !== 1 || blocks()[0].t !== 'code' || blocks()[0].text !== '') return 'shape=' + dump('C3');
    return true;
  });

  check('D long code paste auto-folds, undo clears the fold, redo re-folds it', () => {
    reset(); caretEnd();
    const lines = []; for (let i = 1; i <= 20; i++) lines.push('line ' + i);
    paste('```\n' + lines.join('\n') + '\n```');
    const runs = codeRuns();
    if (runs.length !== 1 || runs[0].length !== 20) return 'paste runs=' + dump('D1');
    if (!be.querySelector('.ln[data-t="code"].code-folded')) return 'paste was not auto-folded';
    undo();
    const b = blocks();
    if (b.some(x => x.t === 'code')) return 'code survived undo=' + dump('D2');
    if (S.activeNote().folds.length) return 'folds not cleared=' + JSON.stringify(S.activeNote().folds);
    redo();
    const r = codeRuns();
    if (r.length !== 1 || r[0].length !== 20) return 'redo runs=' + dump('D3');
    if (!be.querySelector('.ln[data-t="code"].code-folded')) return 'redo did not restore the fold folds=' + JSON.stringify(S.activeNote().folds);
    if (JSON.stringify(S.activeNote().folds) !== '[0]') return 'redo folds=' + JSON.stringify(S.activeNote().folds);
    return true;
  });

  check('E paste after a folded code run, undo keeps the old run folded and drops the new one', () => {
    reset(); caretEnd();
    const old = []; for (let i = 1; i <= 20; i++) old.push('old ' + i);
    paste('```\n' + old.join('\n') + '\n```');
    if (!be.querySelector('.ln[data-t="code"].code-folded')) return 'old run not folded';
    const oldFolds = S.activeNote().folds.slice();
    caretEnd();
    paste('new\nlines\nhere');
    undo();
    const b = blocks();
    if (b.filter(x => x.t === 'code').length !== 20) return 'new code survived=' + dump('E2');
    if (!be.querySelector('.ln[data-t="code"].code-folded')) return 'old run lost its fold folds=' + JSON.stringify(S.activeNote().folds);
    if (JSON.stringify(S.activeNote().folds) !== JSON.stringify(oldFolds)) return 'folds changed ' + JSON.stringify(oldFolds) + ' -> ' + JSON.stringify(S.activeNote().folds);
    return true;
  });

  check('F slash opens after undo and picks a block', () => {
    reset(); caretEnd();
    paste('```\na\nb\n```');
    undo();
    const p = be.lastElementChild;
    if (!p || S.blockType(p) !== 'p') return 'no paragraph after undo=' + dump('F1');
    const ev = new KeyboardEvent('keydown', {key:'/', bubbles:true, cancelable:true});
    p.dispatchEvent(ev);
    if (!document.getElementById('slashMenu').classList.contains('show')) return 'menu closed after undo=' + dump('F2');
    const input = document.getElementById('slashInput'); input.focus(); input.value = 'heading2';
    input.dispatchEvent(new Event('input', {bubbles:true}));
    input.dispatchEvent(new KeyboardEvent('keydown', {key:'Enter', bubbles:true, cancelable:true}));
    const b = blocks();
    if (!b.some(x => x.t === 'h2')) return 'heading not inserted=' + dump('F3');
    return true;
  });

  check('G undo then redo chain keeps exactly one copy of each block', () => {
    reset(); caretEnd();
    paste('one\ntwo\nthree');
    undo(); undo();
    let b = blocks();
    if (b.length !== 1 || b[0].text !== '') return 'double undo=' + dump('G1');
    redo(); redo();
    b = blocks();
    const texts = b.map(x => x.text);
    if (new Set(texts).size !== texts.length) return 'duplicates after double redo=' + dump('G2');
    if (texts.join('|') !== 'one|two|three') return 'order/content=' + dump('G3');
    return true;
  });

  check('H paste in the middle of a paragraph, undo restores everything around it', () => {
    reset();
    const p = be.firstElementChild; p.textContent = 'start MIDDLE end'; S.commitEditor(); S.flushEditorHistory();
    S.setCaretOffset(p, 6);
    paste('```\nmid1\nmid2\n```');
    if (!blocks().some(b => b.t === 'code' && b.text === 'mid1')) return 'paste=' + dump('H1');
    undo();
    const b = blocks();
    if (b.length !== 1 || b[0].text !== 'start MIDDLE end') return 'after undo=' + dump('H2');
    return true;
  });

  check('I paste in the middle of a note, undo keeps neighbours and restores the empty block', () => {
    reset();
    S.renderEditor('top\n\n'); S.commitEditor(); S.flushEditorHistory(); caretEnd();
    if (blocks().length !== 3) return 'setup blocks=' + dump('I1');
    paste('bottom');
    if (blocks().map(b => b.text).join('|') !== 'top||bottom') return 'setup paste=' + dump('I2');
    undo();
    const b = blocks();
    if (b.length !== 3 || b[0].text !== 'top' || b[1].text !== '' || b[2].text !== '') return 'after undo=' + dump('I3');
    if (b.filter(x => x.t === 'code').length) return 'code survived=' + dump('I4');
    return true;
  });

  check('J paste fenced code into a non-first empty paragraph, undo restores exact blocks', () => {
    reset();
    S.renderEditor('top\n\n\n'); S.commitEditor(); S.flushEditorHistory(); caretEnd();
    const before = S.serializeEditor();
    paste('```\nj1\nj2\n```');
    if (!blocks().some(b => b.t === 'code' && b.text === 'j1')) return 'paste=' + dump('J1');
    undo();
    if (S.serializeEditor() !== before) return 'after undo=' + dump('J2');
    if (S.activeNote().folds.length) return 'folds=' + JSON.stringify(S.activeNote().folds);
    return true;
  });

  check('K literal multi-line paste inside a code block, undo restores exactly', () => {
    reset(); S.setBlockType(be.firstElementChild, 'code'); S.commitEditor(); S.flushEditorHistory();
    const p = be.firstElementChild; p.textContent = 'abc'; S.commitEditor(); S.flushEditorHistory();
    S.setCaretOffset(p, 1);
    const before = S.serializeEditor();
    paste('x\ny\nz');
    if (!blocks().filter(b => b.t === 'code').length) return 'paste=' + dump('K1');
    undo();
    if (S.serializeEditor() !== before) return 'after undo=' + dump('K2');
    return true;
  });

  check('L two fenced snippets separated by a blank line, undo restores and folds clear', () => {
    reset(); caretEnd();
    paste('```\na\nb\n```\n\n```\nc\nd\n```');
    const runs = codeRuns();
    if (runs.length !== 2) return 'paste runs=' + dump('L1');
    undo();
    const b = blocks();
    if (b.length !== 1 || b[0].t !== 'p' || b[0].text !== '') return 'after undo=' + dump('L2');
    if (S.activeNote().folds.length) return 'folds not cleared=' + JSON.stringify(S.activeNote().folds);
    redo();
    const r = codeRuns();
    if (r.length !== 2) return 'redo runs=' + dump('L3');
    if (S.activeNote().folds.length) return 'redo has stale folds=' + JSON.stringify(S.activeNote().folds);
    return true;
  });

  check('M manual fold then undo an unrelated edit keeps the fold', () => {
    reset(); caretEnd();
    const lines = []; for (let i = 1; i <= 20; i++) lines.push('m ' + i);
    paste('```\n' + lines.join('\n') + '\n```');
    const btn = be.querySelector('.code-fold-toggle');
    if (!btn) return 'no fold button';
    btn.click();                                   /* expand */
    be.querySelector('.code-fold-toggle').click();  /* fold again */
    if (!be.querySelector('.ln[data-t="code"].code-folded')) return 'manual fold failed';
    const folds = S.activeNote().folds.slice();
    /* an unrelated edit after the fold */
    const p = be.querySelector('.ln:last-child');
    p.textContent = 'tail'; S.commitEditor(); S.flushEditorHistory();
    undo();
    if (!be.querySelector('.ln[data-t="code"].code-folded')) return 'fold lost on undo folds=' + JSON.stringify(S.activeNote().folds);
    if (JSON.stringify(S.activeNote().folds) !== JSON.stringify(folds)) return 'folds changed ' + JSON.stringify(folds) + ' -> ' + JSON.stringify(S.activeNote().folds);
    return true;
  });

  check('N fenced snippet with a trailing newline, undo restores and redo matches exactly', () => {
    reset(); caretEnd();
    const text = '```\na\nb\n```\n';
    paste(text);
    const afterPaste = S.serializeEditor();
    undo();
    if (blocks().length !== 1 || blocks()[0].t !== 'p' || blocks()[0].text !== '') return 'after undo=' + dump('N1');
    redo();
    if (S.serializeEditor() !== afterPaste) return 'redo mismatch=' + dump('N2');
    return true;
  });

  check('O blank line inside a fenced snippet stays one code run and undo restores', () => {
    reset(); caretEnd();
    const text = '```\na\n\nb\n```';
    paste(text);
    const runs = codeRuns();
    if (runs.length !== 1 || runs[0].length !== 3) return 'paste runs=' + dump('O1');
    if (runs[0].map(b => b.text).join('|') !== 'a||b') return 'blank line lost=' + dump('O2');
    undo();
    if (blocks().length !== 1 || blocks()[0].t !== 'p') return 'after undo=' + dump('O3');
    redo();
    if (S.serializeEditor() !== text) return 'redo body=' + dump('O4');
    return true;
  });

  check('P slash does not hijack a code block: / types as code text', () => {
    reset(); S.setBlockType(be.firstElementChild, 'code'); S.commitEditor(); S.flushEditorHistory();
    const p = be.firstElementChild;
    S.setCaretOffset(p, 0);
    const ev = new KeyboardEvent('keydown', {key:'/', bubbles:true, cancelable:true});
    p.dispatchEvent(ev);
    if (document.getElementById('slashMenu').classList.contains('show')) return 'menu opened in code';
    if (ev.defaultPrevented) return 'code slash was swallowed';
    document.execCommand('insertText', false, '/');
    if (!p.textContent.endsWith('/')) return 'slash not typed: ' + JSON.stringify(p.textContent);
    return true;
  });

  check('Q slash works after redo and picks a block after the folded code', () => {
    reset(); caretEnd();
    const lines = []; for (let i = 1; i <= 20; i++) lines.push('q ' + i);
    paste('```\n' + lines.join('\n') + '\n```');
    undo(); redo();
    const p = be.lastElementChild;
    if (!p || S.blockType(p) !== 'p') return 'no trailing paragraph=' + dump('Q1');
    const ev = new KeyboardEvent('keydown', {key:'/', bubbles:true, cancelable:true});
    p.dispatchEvent(ev);
    if (!document.getElementById('slashMenu').classList.contains('show')) return 'menu closed after redo=' + dump('Q2');
    const input = document.getElementById('slashInput'); input.focus(); input.value = 'heading1';
    input.dispatchEvent(new Event('input', {bubbles:true}));
    input.dispatchEvent(new KeyboardEvent('keydown', {key:'Enter', bubbles:true, cancelable:true}));
    if (!blocks().some(b => b.t === 'h1')) return 'heading not inserted=' + dump('Q3');
    if (document.getElementById('slashMenu').classList.contains('show')) return 'menu still open';
    return true;
  });

  check('R slash opens in a non-last empty paragraph', () => {
    reset();
    S.renderEditor('a\n\n\nb'); S.commitEditor(); S.flushEditorHistory();
    const p = be.children[1];
    if (!p || S.blockType(p) !== 'p' || p.textContent !== '') return 'setup=' + dump('R1');
    S.setCaretOffset(p, 0);
    const ev = new KeyboardEvent('keydown', {key:'/', bubbles:true, cancelable:true});
    p.dispatchEvent(ev);
    if (!document.getElementById('slashMenu').classList.contains('show')) return 'menu closed=' + dump('R2');
    if (ev.defaultPrevented !== true) return 'slash was inserted';
    return true;
  });

  check('S slash reopens immediately after Escape', () => {
    reset(); caretEnd();
    const p = be.lastElementChild;
    const slash = () => { const ev = new KeyboardEvent('keydown', {key:'/', bubbles:true, cancelable:true});
      p.dispatchEvent(ev); return ev; };
    if (!slash() || !document.getElementById('slashMenu').classList.contains('show')) return 'first open failed';
    const input = document.getElementById('slashInput');
    input.focus();
    input.dispatchEvent(new KeyboardEvent('keydown', {key:'Escape', bubbles:true, cancelable:true}));
    if (document.getElementById('slashMenu').classList.contains('show')) return 'menu still open after Escape';
    if (!slash()) return 'second slash did not reopen';
    if (!document.getElementById('slashMenu').classList.contains('show')) return 'menu did not reopen';
    if (S.serializeEditor() !== '') return 'text changed: ' + JSON.stringify(S.serializeEditor());
    return true;
  });

  check('T slash reopens after an outside click', () => {
    reset(); caretEnd();
    const p = be.lastElementChild;
    const slash = () => { const ev = new KeyboardEvent('keydown', {key:'/', bubbles:true, cancelable:true});
      p.dispatchEvent(ev); return ev; };
    if (!slash() || !document.getElementById('slashMenu').classList.contains('show')) return 'first open failed';
    document.body.dispatchEvent(new PointerEvent('pointerdown', {bubbles:true, cancelable:true}));
    if (document.getElementById('slashMenu').classList.contains('show')) return 'menu still open after outside click';
    if (!slash()) return 'second slash did not reopen';
    if (!document.getElementById('slashMenu').classList.contains('show')) return 'menu did not reopen';
    return true;
  });

  check('U paste undo paste the same snippet again, second undo restores the original with no duplicates', () => {
    reset();
    const p = be.firstElementChild; p.textContent = 'start END'; S.commitEditor(); S.flushEditorHistory();
    S.setCaretOffset(p, 6);
    const text = '```\na\nb\n```';
    paste(text);
    undo();
    paste(text);
    undo();
    const b = blocks();
    if (b.length !== 1 || b[0].text !== 'start END') return 'after second undo=' + dump('U1');
    if (b.some(x => x.t === 'code')) return 'code survived=' + dump('U2');
    if (S.activeNote().folds.length) return 'folds=' + JSON.stringify(S.activeNote().folds);
    return true;
  });

  check('V undo of typing inside a snippet keeps blank lines in one code run', () => {
    reset(); caretEnd();
    const src = '```\nA PROJECT ON DEFENCE\n\nIntern Name\n\nLUKAS LIMA\n```';
    paste(src);
    let runs = codeRuns();
    if (runs.length !== 1 || runs[0].length !== 5) return 'paste=' + dump('V1');
    const mid = be.querySelectorAll('[data-t="code"]')[2];
    S.setCaretOffset(mid, mid.textContent.length);
    document.execCommand('insertText', false, ' X');
    S.flushEditorHistory();
    undo();
    runs = codeRuns();
    if (runs.length !== 1) return 'snippet split into ' + runs.length + ' runs ' + dump('V2');
    if (runs[0].length !== 5) return 'run length=' + runs[0].length + ' ' + dump('V3');
    if (blocks().some(x => x.t === 'p')) return 'blank lines became paragraphs=' + dump('V4');
    if (S.serializeEditor() !== src) return 'body=' + JSON.stringify(S.serializeEditor());
    return true;
  });

  return out;
})()'''
import json
results = js(SUITE)
for r in results:
    print(("PASS " if r["pass"] else "FAIL ") + r["name"] + (("  -> " + r["detail"][:600]) if not r["pass"] else ""))
print("TOTAL %d/%d passed" % (sum(1 for r in results if r["pass"]), len(results)))