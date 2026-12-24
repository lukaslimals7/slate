"""Slash command suite: type / at the start or end of a paragraph (with or
without a trailing space) for a searchable block menu.

Run with:
    exec(open('/home/lukas/Desktop/apps/slate/tests/slash_suite.py').read())
"""
import json
import sys
import time

sys.path.insert(0, "/home/lukas/Desktop/apps/slate/tests")
from slate_test import build_harness

build_harness()
cdp("Network.setCacheDisabled", cacheDisabled=True)
new_tab("http://127.0.0.1:18769/tests/harness/index.html?v=sl%d" % int(time.time()))
wait_for_load()
js("localStorage.clear()")
goto_url("http://127.0.0.1:18769/tests/harness/index.html?v=slf%d" % int(time.time()))
wait_for_load()

SUITE = r'''(() => {
  const S = window.__slate, be = document.getElementById('body'), out = [];
  let passed = 0;
  const check = (name, fn) => {
    try { const d = fn(); if (d === true) { passed++; out.push({name, pass:true}); } else out.push({name, pass:false, detail:String(d)}); }
    catch (e) { out.push({name, pass:false, detail:String(e)}); }
  };
  const blocks = () => Array.from(be.children).map(e => ({t: e.dataset.t || 'p', text: e.textContent, html: e.innerHTML}));
  const last = () => blocks()[blocks().length - 1];
  const closeMenu = () => {
    const menu = document.getElementById('slashMenu');
    if (!menu.classList.contains('show')) return;
    const input = document.getElementById('slashInput');
    input.focus();
    input.dispatchEvent(new KeyboardEvent('keydown', {key:'Escape', bubbles:true, cancelable:true}));
  };
  const put = (src) => { closeMenu(); S.renderEditor(src); S.commitEditor(); };
  const caretEnd = () => {
    const p = be.lastElementChild;
    be.focus();
    const r = document.createRange(); r.selectNodeContents(p); r.collapse(false);
    const s = getSelection(); s.removeAllRanges(); s.addRange(r);
    return p;
  };
  const open = () => {
    const p = caretEnd();
    const ev = new KeyboardEvent('keydown', {key:'/', bubbles:true, cancelable:true});
    p.dispatchEvent(ev);
    return {menu: document.getElementById('slashMenu'), input: document.getElementById('slashInput'), prevented: ev.defaultPrevented};
  };
  const setQuery = (q) => {
    const i = document.getElementById('slashInput');
    i.focus(); i.value = q;
    i.dispatchEvent(new Event('input', {bubbles:true}));
  };
  const press = (k) => document.getElementById('slashInput')
    .dispatchEvent(new KeyboardEvent('keydown', {key:k, bubbles:true, cancelable:true}));
  const activeLabel = () => document.querySelector('#slashList .slash-item.active .lbl')?.textContent;
  const caretType = () => {
    const el = S.blockOfCaret();
    return el ? S.blockType(el) : null;
  };
  const caretInTh = () => {
    const s = getSelection(); if (!s.rangeCount) return false;
    const n = s.getRangeAt(0).startContainer;
    const el = n.nodeType === 3 ? n.parentNode : n;
    return !!(el && el.closest && el.closest('th'));
  };

  check('opens the menu and swallows the slash', () => {
    put('Hi\n\n\n'); const o = open();
    if (!o.menu.classList.contains('show')) return 'menu closed';
    if (o.prevented !== true) return 'slash was inserted';
    const labels = [...document.querySelectorAll('#slashList .slash-item .lbl')].map(el => el.textContent);
    for (const label of ['Paragraph', 'New Doc', 'Linked Doc', 'Attachment', 'PDF', 'YouTube', 'Align center', 'Underline']) {
      if (!labels.includes(label)) return 'missing ' + label;
    }
    if (Number(document.getElementById('slashCount').textContent) !== labels.length) return 'wrong result count';
    if (S.serializeEditor() !== 'Hi\n\n\n') return 'text changed: ' + S.serializeEditor();
    return true;
  });

  check('search filters the list', () => {
    put('Hi\n\n\n'); open(); setQuery('he');
    const labels = Array.from(document.querySelectorAll('#slashList .slash-item .lbl')).map(e => e.textContent);
    if (labels.length !== 3 || labels[0] !== 'Heading 1') return JSON.stringify(labels);
    if (document.getElementById('slashCount').textContent !== '3') return 'count=' + document.getElementById('slashCount').textContent;
    if (S.serializeEditor() !== 'Hi\n\n\n') return 'query leaked into the note';
    return true;
  });

  check('no results shows an empty state and inserts nothing', () => {
    put('Hi\n\n\n'); open(); setQuery('zzz');
    if (document.querySelectorAll('#slashList .slash-item').length !== 0) return 'items left';
    if (!document.querySelector('#slashList .slash-empty')) return 'no empty state';
    if (S.serializeEditor() !== 'Hi\n\n\n') return 'text changed';
    return true;
  });

  check('arrow keys move and Enter picks Heading 2', () => {
    put('Hi\n\n\n'); open(); setQuery('he');
    press('ArrowDown');
    if (activeLabel() !== 'Heading 2') return 'active=' + activeLabel();
    press('Enter');
    if (!S.serializeEditor().includes('## ')) return 'no heading: ' + S.serializeEditor();
    if (caretType() !== 'h2') return 'caret block=' + caretType();
    if (document.getElementById('slashMenu').classList.contains('show')) return 'menu still open';
    return true;
  });

  check('typing a query does not move into the note', () => {
    put('Hi\n\n\n'); open(); setQuery('table');
    if (document.querySelectorAll('#slashList .slash-item').length !== 1) return 'filtered wrong';
    if (S.serializeEditor() !== 'Hi\n\n\n') return 'query typed into note: ' + S.serializeEditor();
    return true;
  });

  check('table inserts a real editable 2x2 table and parks the caret in the header', () => {
    put('Hi\n\n\n'); open(); setQuery('tab'); press('Enter');
    const table = be.querySelector('table.nt');
    if (!table) return 'no table';
    if (table.rows.length !== 2) return 'rows=' + table.rows.length;
    if (table.rows[0].children.length !== 2) return 'cols=' + table.rows[0].children.length;
    if (S.blockType(table.closest('.ln')) !== 'table') return 'block type=' + S.blockType(table.closest('.ln'));
    if (!caretInTh()) return 'caret not in header cell';
    if (!S.serializeEditor().includes(':::table')) return 'not serialized as a table';
    if (S.serializeEditor().indexOf('/') !== -1) return 'slash leaked';
    return true;
  });

  check('clicking a row inserts the block', () => {
    put('Hi\n\n\n'); open(); setQuery('div');
    document.querySelector('#slashList .slash-item').click();
    if (!be.querySelector('[data-t="hr"]')) return 'no divider';
    if (!be.querySelector('.ln:last-child')) return 'no trailing paragraph';
    if (S.serializeEditor().indexOf('---') === -1) return 'not serialized as a rule';
    return true;
  });

  check('embed inserts the URL prompt result as a card', () => {
    put('Hi\n\n\n'); open(); setQuery('embed');
    window.prompt = () => 'example.com/a';
    press('Enter');
    const emb = be.querySelector('[data-t="embed"]');
    if (!emb) return 'no embed block';
    if (!emb.dataset.url.startsWith('https://example.com/a')) return 'url=' + emb.dataset.url;
    if (!emb.querySelector('.embed-card')) return 'no link card';
    if (!S.serializeEditor().includes('@[embed](https://example.com/a)')) return 'not serialized';
    return true;
  });

  check('embed cancel leaves the block alone', () => {
    put('Hi\n\n\n'); open(); setQuery('embed');
    window.prompt = () => '';
    press('Enter');
    if (be.querySelector('[data-t="embed"]')) return 'embed inserted anyway';
    if (last().t !== 'p') return 'block type=' + last().t;
    return true;
  });

  check('Escape closes and leaves the line empty', () => {
    put('Hi\n\n\n'); open();
    press('Escape');
    if (document.getElementById('slashMenu').classList.contains('show')) return 'menu still open';
    if (S.serializeEditor() !== 'Hi\n\n\n') return 'text changed';
    return true;
  });

  check('Escape gives typing back to the note', () => {
    put('Hi\n\n\n'); open(); setQuery('he'); press('Escape');
    const p = be.lastElementChild;
    if (S.blockOfCaret() !== p) return 'caret left the note';
    document.execCommand('insertText', false, 'x');
    if (!S.serializeEditor().includes('x')) return 'text did not land in the note';
    return true;
  });

  check('slash inside a heading does not open', () => {
    put('# hi\n');
    const h = be.querySelector('[data-t="h1"]');
    be.focus();
    const r = document.createRange(); r.selectNodeContents(h); r.collapse(false);
    const s = getSelection(); s.removeAllRanges(); s.addRange(r);
    const ev = new KeyboardEvent('keydown', {key:'/', bubbles:true, cancelable:true});
    h.dispatchEvent(ev);
    if (document.getElementById('slashMenu').classList.contains('show')) return 'menu opened in a heading';
    if (ev.defaultPrevented) return 'heading slash was swallowed';
    return true;
  });

  check('slash mid-paragraph does not open', () => {
    put('hello\n\n');
    const p = Array.from(be.children).find(e => e.textContent === 'hello');
    S.setCaretOffset(p, 2);
    const ev = new KeyboardEvent('keydown', {key:'/', bubbles:true, cancelable:true});
    p.dispatchEvent(ev);
    if (document.getElementById('slashMenu').classList.contains('show')) return 'menu opened mid-text';
    if (ev.defaultPrevented) return 'slash swallowed mid-text';
    return true;
  });

  check('slash after a space and text opens at the end', () => {
    put('hello ');
    const o = open();
    if (!o.menu.classList.contains('show')) return 'menu closed';
    if (!o.prevented) return 'slash was inserted';
    if (S.serializeEditor() !== 'hello ') return 'text changed: ' + JSON.stringify(S.serializeEditor());
    return true;
  });

  check('slash after a trailing space but not at the end does not open', () => {
    put('hello ');
    const p = be.lastElementChild;
    if (!p) return 'no last block';
    S.setCaretOffset(p, 2);
    const ev = new KeyboardEvent('keydown', {key:'/', bubbles:true, cancelable:true});
    p.dispatchEvent(ev);
    if (document.getElementById('slashMenu').classList.contains('show')) return 'menu opened mid-text';
    if (ev.defaultPrevented) return 'slash swallowed mid-text';
    return true;
  });

  check('slash at the end after text opens without needing a space', () => {
    put('hello');
    const p = be.lastElementChild;
    if (!p) return 'no last block';
    be.focus();
    const r = document.createRange(); r.selectNodeContents(p); r.collapse(false);
    const s = getSelection(); s.removeAllRanges(); s.addRange(r);
    const ev = new KeyboardEvent('keydown', {key:'/', bubbles:true, cancelable:true});
    p.dispatchEvent(ev);
    if (!document.getElementById('slashMenu').classList.contains('show')) return 'menu did not open';
    if (!ev.defaultPrevented) return 'slash was inserted';
    if (S.serializeEditor() !== 'hello') return 'text changed: ' + S.serializeEditor();
    press('Escape');
    if (S.blockOfCaret() !== p) return 'Esc did not return to block';
    if (S.caretOffset(p) !== 5) return 'Esc moved caret to ' + S.caretOffset(p);
    return true;
  });

  check('slash at the start of a non-empty paragraph keeps the text and Esc restores the caret', () => {
    put('hello');
    const p = be.lastElementChild;
    if (!p) return 'no block';
    be.focus();
    S.setCaretOffset(p, 0);
    const ev = new KeyboardEvent('keydown', {key:'/', bubbles:true, cancelable:true});
    p.dispatchEvent(ev);
    if (!document.getElementById('slashMenu').classList.contains('show')) return 'menu did not open';
    if (!ev.defaultPrevented) return 'slash was inserted';
    press('Escape');
    if (S.caretOffset(p) !== 0) return 'caret restored to ' + S.caretOffset(p);
    /* reopen at the start and choose Heading 2: existing text is kept */
    const ev2 = new KeyboardEvent('keydown', {key:'/', bubbles:true, cancelable:true});
    S.setCaretOffset(p, 0); p.dispatchEvent(ev2);
    setQuery('heading2'); press('Enter');
    if (S.blockType(be.lastElementChild) !== 'h2') return 'type=' + S.blockType(be.lastElementChild);
    if (be.lastElementChild.textContent !== 'hello') return 'text=' + be.lastElementChild.textContent;
    return true;
  });

  check('slash inside URL schemes and paths stays literal', () => {
    for (const text of ['https:', 'https:/', 'www.example.com', '/usr/local']) {
      put(text);
      const p = be.lastElementChild;
      be.focus();
      const r = document.createRange(); r.selectNodeContents(p); r.collapse(false);
      const s = getSelection(); s.removeAllRanges(); s.addRange(r);
      const ev = new KeyboardEvent('keydown', {key:'/', bubbles:true, cancelable:true});
      p.dispatchEvent(ev);
      if (document.getElementById('slashMenu').classList.contains('show')) return 'menu opened for ' + text;
      if (ev.defaultPrevented) return 'slash swallowed for ' + text;
    }
    return true;
  });

  check('heading after text keeps the text', () => {
    put('hello ');
    open();
    setQuery('heading1');
    press('Enter');
    const p = last();
    if (p.t !== 'h1') return 'type=' + p.t;
    if (!p.text.trim().startsWith('hello')) return 'text lost: ' + JSON.stringify(p.text);
    if (document.getElementById('slashMenu').classList.contains('show')) return 'menu still open';
    return true;
  });

  check('divider after text keeps the text before it', () => {
    put('hello ');
    open();
    setQuery('div');
    press('Enter');
    const hr = be.querySelector('[data-t="hr"]');
    if (!hr) return 'no divider';
    const prev = hr.previousElementSibling;
    if (!prev || !prev.textContent.trim().startsWith('hello')) return 'text not kept: ' + (prev && prev.textContent);
    if (!be.querySelector('.ln:last-child')) return 'no trailing paragraph';
    return true;
  });

  check('table after text keeps the text and parks the caret in the header', () => {
    put('hello ');
    open();
    setQuery('tab');
    press('Enter');
    const table = be.querySelector('table.nt');
    if (!table) return 'no table';
    const block = table.closest('.ln');
    const prev = block && block.previousElementSibling;
    if (!prev || !prev.textContent.includes('hello')) return 'text not kept: ' + (prev && prev.textContent);
    if (!caretInTh()) return 'caret not in header';
    return true;
  });

  check('embed after text keeps the text before it', () => {
    put('hello ');
    open();
    setQuery('embed');
    window.prompt = () => 'example.com/a';
    press('Enter');
    const emb = be.querySelector('[data-t="embed"]');
    if (!emb) return 'no embed';
    const block = emb.closest('.ln');
    const prev = block && block.previousElementSibling;
    if (!prev || !prev.textContent.includes('hello')) return 'text not kept: ' + (prev && prev.textContent);
    return true;
  });

  check('search wraps at the end of the list', () => {
    put('Hi\n\n\n'); open(); setQuery('heading');
    press('ArrowDown'); press('ArrowDown'); press('ArrowDown');
    if (activeLabel() !== 'Heading 1') return 'active=' + activeLabel();
    return true;
  });

  check('menu closes on outside click', () => {
    put('Hi\n\n\n'); open();
    document.body.dispatchEvent(new PointerEvent('pointerdown', {bubbles:true, cancelable:true}));
    if (document.getElementById('slashMenu').classList.contains('show')) return 'still open';
    return true;
  });

  check('closing the menu keeps the editor scrolled where it was', () => {
    let src = '';
    for (let i = 0; i < 60; i++) src += 'line ' + i + '\n\n';
    put(src);
    const p = caretEnd();
    const max = Math.max(0, be.scrollHeight - be.clientHeight);
    const want = Math.min(200, max);
    be.scrollTop = want;
    if (be.scrollTop !== want) return 'scroll setup failed';
    const ev = new KeyboardEvent('keydown', {key:'/', bubbles:true, cancelable:true});
    p.dispatchEvent(ev);
    const menu = document.getElementById('slashMenu');
    if (!menu.classList.contains('show')) return 'menu did not open';
    if (be.scrollTop !== want) return 'open moved scroll ' + want + ' -> ' + be.scrollTop;
    be.scrollTop = 0; /* what a focus() jump used to do */
    press('Escape');
    if (menu.classList.contains('show')) return 'menu still open';
    if (be.scrollTop !== want) return 'close moved scroll ' + want + ' -> ' + be.scrollTop;
    return true;
  });

  return {passed, total: out.length, results: out};
})()'''
res = js(SUITE)
for r in res["results"]:
    print(("PASS  " if r["pass"] else "FAIL  ") + r["name"].strip() + ("" if r["pass"] else "   -> " + r.get("detail", "")))
print("SLASH %d/%d" % (res["passed"], res["total"]))
