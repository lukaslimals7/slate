"""Edgeless canvas: blocks placed freely on a pannable, zoomable board.

Covers adding and editing every block type (rich text, sticky note, shape,
embedded web page, multi-view database, linked page, slide, image) plus freehand
ink drawn directly on the board, dragging, resizing, panning, zooming, selection
actions, slideshow presentation, saving and reloading, Export all, Open save
remapping of page links, backwards compatibility with notes that predate the
canvas, and share links.

Run with: python3 tests/run_suite.py tests/canvas_suite.py
"""
import json
import sys
import time

sys.path.insert(0, "/home/lukas/Desktop/apps/slate/tests")
from slate_test import build_harness

build_harness()
cdp("Network.setCacheDisabled", cacheDisabled=True)
PORT = 18768
BASE = "http://127.0.0.1:%d/tests/harness/index.html" % PORT
URL = BASE + "?v=canvas%d" % int(time.time())
new_tab(URL)
wait_for_load()
js("localStorage.clear()")
goto_url(URL + "&fresh=1")
wait_for_load()

results = []


def report(batch, label=""):
    passed = sum(1 for r in batch if r["pass"])
    for r in batch:
        print(("PASS " if r["pass"] else "FAIL ") + r["name"] +
              (("  -> " + r["detail"][:500]) if not r["pass"] else ""))
    results.extend(batch)
    return passed


# ---------------------------------------------------------------------------
# Stage 1: in-page interaction checks
# ---------------------------------------------------------------------------
STAGE1 = r'''(async () => {
  const S = window.__slate;
  const q = (s) => document.querySelector(s);
  const qa = (s) => Array.from(document.querySelectorAll(s));
  const board = q('#board'), world = q('#boardWorld');
  const sleep = (ms) => new Promise(r => setTimeout(r, ms));
  const frames = () => new Promise(r => requestAnimationFrame(() => requestAnimationFrame(r)));
  const click = (el) => { el.click(); };
  const itemEl = (id) => q('.board-item[data-id="' + id + '"]');
  const stateItem = (id) => (S.boardState().items || []).find(i => i.id === id);
  const countItems = () => S.boardState().items.length;
  const pe = (type, target, x, y, extra) => target.dispatchEvent(new PointerEvent(type, Object.assign({
    bubbles: true, cancelable: true, clientX: x, clientY: y, pointerId: 7, button: 0, pointerType: 'mouse'
  }, extra || {})));
  const bang = (el) => { el.dispatchEvent(new KeyboardEvent('keydown', { bubbles: true, cancelable: true, key: el.__key, ctrlKey: !!el.__ctrl, shiftKey: !!el.__shift })); };
  const key = (k, opts) => document.body.dispatchEvent(new KeyboardEvent('keydown', Object.assign({ bubbles: true, cancelable: true, key: k }, opts || {})));
  const focusout = (el) => el.dispatchEvent(new FocusEvent('focusout', { bubbles: true }));
  const setField = (el, value) => { el.value = value; el.dispatchEvent(new Event('input', { bubbles: true })); };
  const selectItem = (id) => {
    const el = itemEl(id); if (!el) return false;
    const target = el.querySelector('.board-rich, .board-sticky-card, .board-page-card, .board-slide-card, .board-shape, .board-image, .board-embed-head, .board-db-head') || el.querySelector('.board-body');
    if (!target) return false;
    const r = target.getBoundingClientRect();
    const x = r.left + r.width / 2, y = r.top + r.height / 2;
    pe('pointerdown', target, x, y);
    pe('pointerup', board, x, y);
    return S.boardUi().selectedId === id;
  };
  const checks = [];
  const check = (name, fn) => checks.push({ name, fn });
  let n1 = null, n2 = null, firstId = null, otherId = null;
  const ids = {};

  check('canvas mode shows the board and hides the editor', () => {
    const btn = q('#modeSeg [data-mode="canvas"]');
    if (!btn) return 'no canvas mode button';
    click(btn);
    if (document.getElementById('app').getAttribute('data-mode') !== 'canvas') return 'mode=' + document.getElementById('app').getAttribute('data-mode');
    if (!btn.classList.contains('on')) return 'mode button not active';
    if (getComputedStyle(q('.board-pane')).display !== 'flex') return 'board hidden';
    if (getComputedStyle(q('.editor-pane')).display !== 'none') return 'editor still visible';
    if (getComputedStyle(q('.canvas-pane')).display !== 'none') return 'draw pane still visible';
    if (q('#boardEmpty').hidden) return 'empty hint missing';
    return true;
  });

  check('text block is added, edited as rich text, and leaves the note body alone', () => {
    S.renderEditor('Original body stays here');
    S.commitEditor();
    const bodyBefore = S.activeNote().body;
    click(q('#boardTools [data-add="text"]'));
    const it = S.boardState().items[S.boardState().items.length - 1];
    if (!it || it.type !== 'text') return 'item=' + JSON.stringify(it);
    if (S.boardUi().editingId !== it.id) return 'did not start editing';
    const ta = itemEl(it.id).querySelector('textarea.board-field');
    if (!ta) return 'no textarea';
    setField(ta, '# Heading\n**bold** and ==mark==\n- bullet\n> quote\n---\n```js\ncode x\n```\nhttps://example.com');
    focusout(ta);
    const card = itemEl(it.id).querySelector('.board-rich');
    if (!card) return 'not rendered as rich text';
    if (!card.querySelector('.br-h1') || card.querySelector('.br-h1').textContent !== 'Heading') return 'no h1: ' + card.innerHTML;
    if (!card.querySelector('strong') || !card.querySelector('mark')) return 'inline styles missing: ' + card.innerHTML;
    if (!card.querySelector('.br-bullet') || !card.querySelector('.br-quote')) return 'lines missing: ' + card.innerHTML;
    if (!card.querySelector('.br-hr') || !card.querySelector('.br-code')) return 'hr/code missing: ' + card.innerHTML;
    if (!card.querySelector('a[href^="https://example.com"]')) return 'link missing: ' + card.innerHTML;
    if (itemEl(it.id).querySelector('textarea')) return 'still editing after blur';
    if (S.activeNote().body.indexOf('Original body stays here') !== 0) return 'note body changed: ' + S.activeNote().body;
    if (S.serializeEditor().indexOf('Heading') >= 0) return 'canvas text leaked into editor';
    if (bodyBefore !== 'Original body stays here') return 'setup body=' + bodyBefore;
    ids.text = it.id;
    window.__canvasTextId = it.id;
    return true;
  });

  check('sticky notes render markdown, switch tones, and reopen on double-click / Esc', () => {
    click(q('#boardTools [data-add="sticky"]'));
    const it = S.boardState().items[S.boardState().items.length - 1];
    if (!it || it.type !== 'sticky' || it.tone !== 'yellow') return 'item=' + JSON.stringify(it);
    const ta = itemEl(it.id).querySelector('textarea.board-field');
    if (!ta) return 'no auto-edit textarea';
    setField(ta, 'Call **Ada** about the launch');
    focusout(ta);
    if (!itemEl(it.id).querySelector('.board-rich strong')) return 'sticky markdown not rendered';
    const swatches = qa('#boardSelbar .sel-swatch');
    if (swatches.length !== 28) return 'swatches=' + swatches.length;
    if (qa('#boardSelbar .sel-div').length !== 4) return 'group dividers=' + qa('#boardSelbar .sel-div').length;
    const whiteSwatch = q('#boardSelbar .sel-swatch[data-sel-tone="white"]');
    if (!whiteSwatch || !whiteSwatch.previousElementSibling || !whiteSwatch.previousElementSibling.classList.contains('sel-div')) return 'monochrome group divider missing';
    const redSwatch = q('#boardSelbar .sel-swatch[data-sel-tone="red"]');
    if (!redSwatch || !redSwatch.previousElementSibling || !redSwatch.previousElementSibling.classList.contains('sel-div')) return 'bright group divider missing';
    if (redSwatch.getAttribute('aria-label') !== 'Red sticky') return 'red swatch label=' + redSwatch.getAttribute('aria-label');
    const crimsonSwatch = q('#boardSelbar .sel-swatch[data-sel-tone="crimson"]');
    if (!crimsonSwatch || !crimsonSwatch.previousElementSibling || !crimsonSwatch.previousElementSibling.classList.contains('sel-div')) return 'contrast group divider missing';
    if (whiteSwatch.getAttribute('aria-label') !== 'White sticky') return 'swatch label=' + whiteSwatch.getAttribute('aria-label');
    click(q('#boardSelbar .sel-swatch[data-sel-tone="rose"]'));
    if (stateItem(it.id).tone !== 'rose') return 'tone=' + stateItem(it.id).tone;
    if (itemEl(it.id).dataset.tone !== 'rose') return 'dataset tone=' + itemEl(it.id).dataset.tone;
    if (!q('#boardSelbar .sel-swatch[data-sel-tone="rose"]').classList.contains('on')) return 'swatch not selected';
    const card = itemEl(it.id).querySelector('.board-sticky-card');
    card.dispatchEvent(new MouseEvent('dblclick', { bubbles: true, cancelable: true }));
    if (S.boardUi().editingId !== it.id) return 'dblclick did not edit';
    const edit = itemEl(it.id).querySelector('textarea.board-field');
    if (!edit) return 'no edit textarea';
    edit.dispatchEvent(new KeyboardEvent('keydown', { bubbles: true, cancelable: true, key: 'Escape' }));
    if (S.boardUi().editingId !== null) return 'Esc did not end editing';
    if (itemEl(it.id).querySelector('textarea')) return 'textarea left behind';
    if (!itemEl(it.id).querySelector('.board-rich strong')) return 'label lost';
    ids.sticky = it.id;
    return true;
  });

  check('sticky palette adds pastels, bright basics, contrast tones and monochrome with readable styles', () => {
    const id = ids.sticky;
    if (!selectItem(id)) return 'could not select sticky';
    const palette = [
      ['yellow', 'rgb(247, 231, 164)'], ['rose', 'rgb(246, 215, 220)'],
      ['sage', 'rgb(220, 232, 207)'], ['sky', 'rgb(214, 230, 242)'],
      ['lilac', 'rgb(231, 222, 244)'], ['peach', 'rgb(248, 221, 198)'],
      ['mint', 'rgb(212, 234, 223)'], ['sand', 'rgb(239, 225, 192)'],
      ['red', 'rgb(255, 107, 107)'], ['orange', 'rgb(255, 146, 43)'],
      ['gold', 'rgb(252, 196, 25)'], ['green', 'rgb(81, 207, 102)'],
      ['teal', 'rgb(32, 201, 151)'], ['blue', 'rgb(77, 171, 247)'],
      ['violet', 'rgb(167, 139, 250)'], ['pink', 'rgb(247, 131, 172)'],
      ['brown', 'rgb(201, 138, 90)'], ['crimson', 'rgb(166, 30, 46)'],
      ['ember', 'rgb(168, 67, 27)'], ['forest', 'rgb(31, 107, 69)'],
      ['navy', 'rgb(31, 63, 122)'], ['plum', 'rgb(100, 43, 115)'],
      ['berry', 'rgb(156, 35, 102)'], ['white', 'rgb(255, 253, 248)'],
      ['stone', 'rgb(235, 229, 218)'], ['ash', 'rgb(216, 213, 207)'],
      ['slate', 'rgb(92, 100, 109)'], ['charcoal', 'rgb(47, 46, 44)']
    ];
    const darkInk = new Set(['slate', 'charcoal', 'crimson', 'ember', 'forest', 'navy', 'plum', 'berry']);
    const parseRgb = (v) => (String(v).match(/\d+/g) || []).slice(0, 3).map(Number);
    const lin = (v) => { v /= 255; return v <= 0.04045 ? v / 12.92 : Math.pow((v + 0.055) / 1.055, 2.4); };
    const lum = (rgb) => 0.2126 * lin(rgb[0]) + 0.7152 * lin(rgb[1]) + 0.0722 * lin(rgb[2]);
    const contrast = (a, b) => { const la = lum(a), lb = lum(b); return (Math.max(la, lb) + 0.05) / (Math.min(la, lb) + 0.05); };
    if (qa('#boardSelbar .sel-swatch[data-sel-tone]').length !== palette.length) return 'palette count=' + qa('#boardSelbar .sel-swatch[data-sel-tone]').length;
    for (const [tone, bg] of palette) {
      const sw = q('#boardSelbar .sel-swatch[data-sel-tone="' + tone + '"]');
      if (!sw) return 'missing swatch ' + tone;
      const label = tone.charAt(0).toUpperCase() + tone.slice(1) + ' sticky';
      if (sw.title !== label || sw.getAttribute('aria-label') !== label) return tone + ' label';
      click(sw);
      if (stateItem(id).tone !== tone || itemEl(id).dataset.tone !== tone) return 'tone not applied: ' + tone;
      if (!q('#boardSelbar .sel-swatch[data-sel-tone="' + tone + '"]').classList.contains('on')) return tone + ' swatch not on';
      const card = itemEl(id).querySelector('.board-sticky-card');
      const cs = getComputedStyle(card);
      if (cs.backgroundColor !== bg) return tone + ' bg=' + cs.backgroundColor + ' expected=' + bg;
      const expectedFg = tone === 'charcoal' ? 'rgb(244, 239, 230)' : darkInk.has(tone) ? 'rgb(251, 250, 247)' : 'rgb(42, 37, 31)';
      if (cs.color !== expectedFg) return tone + ' text=' + cs.color + ' expected=' + expectedFg;
      const ratio = contrast(parseRgb(cs.color), parseRgb(cs.backgroundColor));
      if (ratio < 4.5) return tone + ' contrast=' + ratio.toFixed(2);
    }
    /* dark monochrome notes switch to light ink, including while editing */
    click(q('#boardSelbar .sel-swatch[data-sel-tone="charcoal"]'));
    const darkCard = itemEl(id).querySelector('.board-sticky-card');
    if (getComputedStyle(darkCard).color !== 'rgb(244, 239, 230)') return 'charcoal text=' + getComputedStyle(darkCard).color;
    S.editBoardItem(id);
    const edit = itemEl(id).querySelector('textarea.board-field');
    if (!edit) return 'charcoal editor missing';
    if (getComputedStyle(edit).color !== 'rgb(244, 239, 230)') return 'charcoal field text=' + getComputedStyle(edit).color;
    edit.dispatchEvent(new KeyboardEvent('keydown', { bubbles: true, cancelable: true, key: 'Escape' }));
    if (S.boardUi().editingId !== null) return 'Esc did not end editing';
    /* sanitizer keeps every new tone */
    const cleaned = S.cleanCanvas({ items: [
      { id: 'p1', type: 'sticky', tone: 'peach' }, { id: 'p2', type: 'sticky', tone: 'mint' },
      { id: 'p3', type: 'sticky', tone: 'sand' }, { id: 'p4', type: 'sticky', tone: 'white' },
      { id: 'p5', type: 'sticky', tone: 'stone' }, { id: 'p6', type: 'sticky', tone: 'ash' },
      { id: 'p7', type: 'sticky', tone: 'slate' }, { id: 'p8', type: 'sticky', tone: 'charcoal' },
      { id: 'p9', type: 'sticky', tone: 'red' }, { id: 'p10', type: 'sticky', tone: 'orange' },
      { id: 'p11', type: 'sticky', tone: 'gold' }, { id: 'p12', type: 'sticky', tone: 'green' },
      { id: 'p13', type: 'sticky', tone: 'teal' }, { id: 'p14', type: 'sticky', tone: 'blue' },
      { id: 'p15', type: 'sticky', tone: 'violet' }, { id: 'p16', type: 'sticky', tone: 'pink' },
      { id: 'p17', type: 'sticky', tone: 'brown' }, { id: 'p18', type: 'sticky', tone: 'crimson' },
      { id: 'p19', type: 'sticky', tone: 'ember' }, { id: 'p20', type: 'sticky', tone: 'forest' },
      { id: 'p21', type: 'sticky', tone: 'navy' }, { id: 'p22', type: 'sticky', tone: 'plum' },
      { id: 'p23', type: 'sticky', tone: 'berry' }
    ] });
    const kept = cleaned.items.map(i => i.tone).join(',');
    if (kept !== 'peach,mint,sand,white,stone,ash,slate,charcoal,red,orange,gold,green,teal,blue,violet,pink,brown,crimson,ember,forest,navy,plum,berry') return 'sanitizer tones=' + kept;
    /* leave the note on a new monochrome tone for reload */
    if (!selectItem(id)) return 'could not reselect sticky';
    click(q('#boardSelbar .sel-swatch[data-sel-tone="stone"]'));
    if (stateItem(id).tone !== 'stone') return 'final tone=' + stateItem(id).tone;
    return true;
  });

  check('shapes cycle geometry, take tones, and edit labels', () => {
    click(q('#boardTools [data-add="shape"]'));
    const it = S.boardState().items[S.boardState().items.length - 1];
    if (!it || it.type !== 'shape' || it.shape !== 'rect') return 'item=' + JSON.stringify(it);
    if (S.boardUi().editingId !== null) return 'shape auto-edited';
    const card = itemEl(it.id);
    if (!card.querySelector('svg rect')) return 'rect svg missing';
    selectItem(it.id);
    const shapes = ['ellipse', 'diamond', 'arrow', 'line', 'rect'];
    for (const shape of shapes) {
      click(q('#boardSelbar [data-selact="shape"]'));
      if (stateItem(it.id).shape !== shape) return 'expected ' + shape + ' got ' + stateItem(it.id).shape;
      const svg = itemEl(it.id).querySelector('svg');
      if (shape === 'ellipse' && !svg.querySelector('ellipse')) return 'no ellipse';
      if (shape === 'diamond' && !svg.querySelector('polygon')) return 'no diamond';
      if (shape === 'arrow' && (!svg.querySelector('line') || !svg.querySelector('polygon'))) return 'no arrow';
      if (shape === 'line' && (!svg.querySelector('line') || svg.querySelector('polygon'))) return 'no line';
      if (shape === 'rect' && !svg.querySelector('rect')) return 'no rect';
    }
    click(q('#boardSelbar .sel-swatch[data-sel-tone="ink"]'));
    if (stateItem(it.id).tone !== 'ink' || itemEl(it.id).dataset.tone !== 'ink') return 'tone not ink';
    click(q('#boardSelbar [data-selact="edit"]'));
    const label = itemEl(it.id).querySelector('input.board-field');
    if (!label || S.boardUi().editingId !== it.id) return 'label edit not open';
    setField(label, 'Decision');
    focusout(label);
    const txt = itemEl(it.id).querySelector('.board-shape-text');
    if (!txt || txt.textContent !== 'Decision') return 'label=' + (txt && txt.textContent);
    ids.shape = it.id;
    return true;
  });

  check('freehand drawing works directly on the board with pen, eraser, colour, size, undo and clear', () => {
    const ink = q('#boardInk');
    if (!ink || !ink.width || !ink.height) return 'board ink canvas missing or unsized';
    const v0 = S.boardState().view;
    if (S.boardState().strokes.length !== 0) return 'default strokes=' + JSON.stringify(S.boardState().strokes);
    click(q('#boardPen'));
    if (!board.classList.contains('ink-on')) return 'pen did not switch board ink on';
    if (!q('#boardTools').classList.contains('inking')) return 'ink tools not revealed';
    if (S.boardUi().selectedId !== null) return 'pen mode kept a selection';
    const at = (fx, fy) => {
      const r = board.getBoundingClientRect();
      return [r.left + r.width * fx, r.top + r.height * fy];
    };
    const stroke = (pid, pts) => {
      const p0 = at(pts[0][0], pts[0][1]);
      pe('pointerdown', ink, p0[0], p0[1], { pointerId: pid });
      for (let i = 1; i < pts.length; i++) {
        const p = at(pts[i][0], pts[i][1]);
        pe('pointermove', ink, p[0], p[1], { pointerId: pid });
      }
      const pn = at(pts[pts.length - 1][0], pts[pts.length - 1][1]);
      pe('pointerup', ink, pn[0], pn[1], { pointerId: pid });
    };
    const br = board.getBoundingClientRect();
    stroke(31, [[0.2, 0.3], [0.45, 0.5], [0.75, 0.35]]);
    let strokes = S.boardState().strokes;
    if (strokes.length !== 1) return 'stroke count=' + strokes.length;
    if (strokes[0].p.length < 3) return 'points=' + strokes[0].p.length;
    const expX = (br.width * 0.2 - v0.x) / v0.z, expY = (br.height * 0.3 - v0.y) / v0.z;
    if (Math.abs(strokes[0].p[0][0] - expX) > 1.5 || Math.abs(strokes[0].p[0][1] - expY) > 1.5) return 'board coordinates wrong=' + JSON.stringify({ got: strokes[0].p[0], exp: [expX, expY] });
    if (strokes[0].e !== false) return 'first stroke marked eraser';
    const v1 = S.boardState().view;
    if (v1.x !== v0.x || v1.y !== v0.y || v1.z !== v0.z) return 'drawing panned the board=' + JSON.stringify(v1);
    if (ink.dataset.ink !== '1') return 'ink canvas stroke count=' + ink.dataset.ink;
    const pix = ink.getContext('2d').getImageData(0, 0, ink.width, ink.height).data;
    let painted = false;
    for (let i = 3; i < pix.length; i += 4) if (pix[i]) { painted = true; break; }
    if (!painted) return 'board ink pixels not painted';
    const swatches = qa('#boardInkOpts [data-ink-color]');
    if (swatches.length !== 6) return 'colour swatches=' + swatches.length;
    const inkColor = swatches[1].dataset.inkColor;
    click(swatches[1]);
    if (!q('#boardInkOpts [data-ink-color="' + inkColor + '"]').classList.contains('on')) return 'colour not selected';
    stroke(32, [[0.15, 0.65], [0.6, 0.25]]);
    strokes = S.boardState().strokes;
    if (strokes.length !== 2 || strokes[1].c !== inkColor || strokes[1].e !== false) return 'colour stroke=' + JSON.stringify(strokes[1] && { c: strokes[1].c, e: strokes[1].e });
    click(q('#boardInkOpts [data-ink-act="erase"]'));
    if (!ink.classList.contains('erase')) return 'eraser cursor state missing';
    stroke(33, [[0.3, 0.4], [0.5, 0.55]]);
    strokes = S.boardState().strokes;
    if (strokes.length !== 3 || strokes[2].e !== true) return 'eraser stroke=' + JSON.stringify(strokes[2] && { e: strokes[2].e });
    click(q('#boardInkOpts [data-ink-act="erase"]'));
    if (ink.classList.contains('erase')) return 'pen toggle failed';
    const sizeLabel = q('#boardInkOpts [data-ink-act="size"]').textContent;
    click(q('#boardInkOpts [data-ink-act="size"]'));
    if (q('#boardInkOpts [data-ink-act="size"]').textContent === sizeLabel) return 'brush size did not change';
    stroke(34, [[0.2, 0.2], [0.7, 0.75]]);
    strokes = S.boardState().strokes;
    if (strokes.length !== 4 || strokes[3].w === strokes[0].w) return 'new brush size not applied=' + JSON.stringify({ before: strokes[0].w, after: strokes[3].w });
    click(q('#boardInkOpts [data-ink-act="undo"]'));
    if (S.boardState().strokes.length !== 3) return 'undo count=' + S.boardState().strokes.length;
    click(q('#boardInkOpts [data-ink-act="clear"]'));
    if (S.boardState().strokes.length !== 0) return 'clear left strokes=' + S.boardState().strokes.length;
    if (ink.dataset.ink !== '0') return 'clear did not repaint ink=' + ink.dataset.ink;
    click(qa('#boardInkOpts [data-ink-color]')[1]);
    stroke(35, [[0.15, 0.2], [0.5, 0.55], [0.85, 0.4]]);
    strokes = S.boardState().strokes;
    if (strokes.length !== 1 || strokes[0].c !== inkColor || strokes[0].p.length < 3) return 'final drawing=' + JSON.stringify(strokes);
    click(q('#boardPen'));
    if (board.classList.contains('ink-on')) return 'pen did not switch off';
    if (q('#boardTools').classList.contains('inking')) return 'ink tools still shown after pen off';
    return true;
  });

  check('embed card takes a URL, normalizes it, and shows an inline frame', () => {
    click(q('#boardTools [data-add="embed"]'));
    const it = S.boardState().items[S.boardState().items.length - 1];
    if (!it || it.type !== 'embed') return 'item=' + JSON.stringify(it);
    if (!itemEl(it.id).querySelector('.board-embed-empty')) return 'empty hint missing';
    if (!/youtube-nocookie|youtube\.com\/embed/.test(S.embedSrc('https://www.youtube.com/watch?v=dQw4w9WgXcQ'))) return 'youtube embedSrc broken';
    const head = itemEl(it.id).querySelector('.board-embed-head');
    head.dispatchEvent(new MouseEvent('dblclick', { bubbles: true, cancelable: true }));
    const inp = itemEl(it.id).querySelector('input.board-field');
    if (!inp || S.boardUi().editingId !== it.id) return 'url edit not open';
    setField(inp, '127.0.0.1:18768/?embedded=1');
    focusout(inp);
    if (stateItem(it.id).url !== 'https://127.0.0.1:18768/?embedded=1') return 'normalized=' + stateItem(it.id).url;
    const frame = itemEl(it.id).querySelector('iframe');
    if (!frame) return 'no iframe';
    if (frame.getAttribute('src') !== 'https://127.0.0.1:18768/?embedded=1') return 'frame src=' + frame.getAttribute('src');
    const open = itemEl(it.id).querySelector('.board-embed-head a');
    if (!open || open.getAttribute('href') !== stateItem(it.id).url || open.target !== '_blank') return 'open link missing';
    if (!itemEl(it.id).querySelector('.board-embed-head .embed-host').textContent.trim()) return 'host label missing';
    ids.embed = it.id;
    return true;
  });

  check('database supports table, board and list views plus row edits', () => {
    click(q('#boardTools [data-add="database"]'));
    const it = S.boardState().items[S.boardState().items.length - 1];
    if (!it || it.type !== 'database') return 'item=' + JSON.stringify(it);
    if (stateItem(it.id).rows.length !== 3) return 'default rows=' + stateItem(it.id).rows.length;
    const el = () => itemEl(it.id);
    if (!el().querySelector('.board-db-content table')) return 'no table view';
    if (el().querySelectorAll('tbody tr').length !== 3) return 'table row count wrong';
    const title = el().querySelector('.board-db-title');
    setField(title, 'Roadmap');
    if (stateItem(it.id).title !== 'Roadmap') return 'title not saved';
    const firstRow = stateItem(it.id).rows[0];
    setField(el().querySelector('.db-name'), 'Ship canvas');
    if (stateItem(it.id).rows[0].name !== 'Ship canvas') return 'row name not saved';
    if (stateItem(it.id).rows[0].id !== firstRow.id) return 'row id changed';
    const statusBefore = stateItem(it.id).rows[0].status;
    click(el().querySelector('[data-db-status]'));
    const statusAfter = stateItem(it.id).rows[0].status;
    if (statusAfter === statusBefore) return 'status did not cycle';
    click(el().querySelector('[data-db-add]'));
    if (stateItem(it.id).rows.length !== 4) return 'row not added';
    if (stateItem(it.id).rows[3].name !== 'New item') return 'new row=' + JSON.stringify(stateItem(it.id).rows[3]);
    click(el().querySelectorAll('[data-db-del]')[3]);
    if (stateItem(it.id).rows.length !== 3) return 'row not deleted';
    click(el().querySelector('[data-db-view="board"]'));
    if (stateItem(it.id).view !== 'board') return 'view not board';
    if (el().querySelectorAll('.db-col').length !== 3) return 'board columns=' + el().querySelectorAll('.db-col').length;
    const total = qa('.board-item[data-id="' + it.id + '"] .db-board-card').length;
    if (total !== 3) return 'board cards=' + total;
    click(el().querySelector('[data-db-add]'));
    if (stateItem(it.id).rows.length !== 4) return 'board add failed';
    click(el().querySelectorAll('[data-db-del]')[0]);
    if (stateItem(it.id).rows.length !== 3) return 'board delete failed';
    click(el().querySelector('[data-db-view="list"]'));
    if (el().querySelectorAll('.db-list-row').length !== 3) return 'list rows=' + el().querySelectorAll('.db-list-row').length;
    if (getComputedStyle(q('#boardSelbar')).display === 'none' && !q('#boardSelbar').hidden) return 'selbar should be hidden when nothing selected';
    ids.database = it.id;
    return true;
  });

  check('linked page cards show the page, refresh with its title, relink and jump', () => {
    n1 = S.activeNote();
    firstId = n1.id;
    const titleEl = q('#title');
    setField(titleEl, 'My home canvas');
    click(q('#newBtn'));
    n2 = S.activeNote();
    otherId = n2.id;
    if (otherId === firstId) return 'new note reused id';
    setField(titleEl, 'Second page');
    S.renderEditor('Snippet from beta');
    S.commitEditor();
    n2 = S.activeNote();
    S.selectNote(firstId);
    if (S.activeNote().id !== firstId) return 'could not return to first note';
    if (!q('#boardEmpty').hidden) return 'empty hint still shown on note with blocks';
    click(q('#boardTools [data-add="page"]'));
    const it = S.boardState().items[S.boardState().items.length - 1];
    if (!it || it.type !== 'page') return 'item=' + JSON.stringify(it);
    if (it.noteId !== otherId) return 'default link=' + it.noteId;
    let card = itemEl(it.id);
    if (card.querySelector('.board-page-title').textContent !== 'Second page') return 'title=' + card.querySelector('.board-page-title').textContent;
    if (card.querySelector('.board-page-snip').textContent.indexOf('Snippet from beta') < 0) return 'snippet=' + card.querySelector('.board-page-snip').textContent;
    if (!card.querySelector('[data-page-open]')) return 'no open button';
    selectItem(it.id);
    click(q('#boardSelbar [data-selact="link"]'));
    const pop = q('#pagePop');
    if (!pop.classList.contains('show')) return 'page picker did not open';
    const selfBtn = Array.from(pop.querySelectorAll('.pop-item')).find(b => b.textContent.indexOf('My home canvas') >= 0);
    if (!selfBtn) return 'self note missing from picker: ' + pop.textContent;
    click(selfBtn);
    if (stateItem(it.id).noteId !== firstId) return 'self link not set: ' + stateItem(it.id).noteId;
    if (pop.classList.contains('show')) return 'picker did not close';
    card = itemEl(it.id);
    if (card.querySelector('.board-page-title').textContent !== 'My home canvas') return 'self title=' + card.querySelector('.board-page-title').textContent;
    setField(q('#title'), 'Renamed home');
    card = itemEl(it.id);
    if (card.querySelector('.board-page-title').textContent !== 'Renamed home') return 'card did not refresh on title input';
    selectItem(it.id);
    click(q('#boardSelbar [data-selact="link"]'));
    const betaBtn = Array.from(q('#pagePop').querySelectorAll('.pop-item')).find(b => b.textContent.indexOf('Second page') >= 0);
    if (!betaBtn) return 'second page missing from picker';
    click(betaBtn);
    if (stateItem(it.id).noteId !== otherId) return 'link back failed';
    setField(q('#title'), 'My home canvas');
    card = itemEl(it.id);
    click(card.querySelector('[data-page-open]'));
    if (S.activeNote().id !== otherId) return 'open did not jump to linked page';
    if (q('#boardEmpty').hidden) return 'target note board not empty';
    S.selectNote(firstId);
    selectItem(it.id);
    click(q('#boardSelbar [data-selact="link"]'));
    const unlink = Array.from(q('#pagePop').querySelectorAll('.pop-item')).find(b => /Unlink page/.test(b.textContent));
    if (!unlink) return 'unlink missing';
    click(unlink);
    if (stateItem(it.id).noteId !== '') return 'unlink failed';
    card = itemEl(it.id);
    if (card.querySelector('.board-page-title').textContent !== 'No page linked') return 'unlinked title wrong';
    const pick = card.querySelector('[data-page-pick]');
    if (!pick) return 'choose page button missing';
    click(pick);
    if (!q('#pagePop').classList.contains('show')) return 'choose page picker did not open';
    const chooseBeta = Array.from(q('#pagePop').querySelectorAll('.pop-item')).find(b => b.textContent.indexOf('Second page') >= 0);
    click(chooseBeta);
    if (stateItem(it.id).noteId !== otherId) return 'relink from choose failed';
    ids.page = it.id;
    return true;
  });

  check('slides edit their title/body and present with buttons and keyboard', () => {
    click(q('#boardTools [data-add="slide"]'));
    let it = S.boardState().items[S.boardState().items.length - 1];
    if (!it || it.type !== 'slide') return 'item=' + JSON.stringify(it);
    if (S.boardUi().editingId !== it.id) return 'slide did not auto-edit';
    let title = itemEl(it.id).querySelector('input.board-field[data-field="title"]');
    let body = itemEl(it.id).querySelector('textarea.board-field[data-field="body"]');
    if (!title || !body) return 'slide edit fields missing';
    setField(title, 'Launch plan');
    setField(body, '- One\n- Two');
    focusout(body);
    let card = itemEl(it.id);
    if (!card.querySelector('.board-slide-title') || card.querySelector('.board-slide-title').textContent !== 'Launch plan') return 'slide title not rendered';
    if (card.querySelectorAll('.board-slide-body .br-bullet').length !== 2) return 'slide bullets=' + card.querySelectorAll('.board-slide-body .br-bullet').length;
    click(q('#boardTools [data-add="slide"]'));
    const it2 = S.boardState().items[S.boardState().items.length - 1];
    if (it2.id === it.id) return 'second slide same id';
    title = itemEl(it2.id).querySelector('input.board-field[data-field="title"]');
    body = itemEl(it2.id).querySelector('textarea.board-field[data-field="body"]');
    setField(title, 'Second slide');
    setField(body, 'Plain text');
    focusout(body);
    if (S.boardUi().editingId !== null) return 'slide still editing';
    const slides = S.slideItems();
    if (slides.length !== 2) return 'slide count=' + slides.length;
    click(q('#boardPresent'));
    const show = q('#slideshow');
    if (show.hidden) return 'slideshow did not open';
    if (q('#slidePos').textContent !== '1 / 2') return 'pos=' + q('#slidePos').textContent;
    if (q('.slide-frame-title').textContent !== 'Launch plan') return 'first title=' + q('.slide-frame-title').textContent;
    if (!q('#slidePrev').disabled) return 'prev should be disabled on first';
    click(q('#slideNext'));
    if (q('#slidePos').textContent !== '2 / 2') return 'next pos=' + q('#slidePos').textContent;
    if (q('.slide-frame-title').textContent !== 'Second slide') return 'second title=' + q('.slide-frame-title').textContent;
    if (!q('#slideNext').disabled) return 'next should be disabled on last';
    if (q('.slide-frame-body').textContent.indexOf('Plain text') < 0) return 'second body missing';
    key('ArrowLeft');
    if (q('#slidePos').textContent !== '1 / 2') return 'ArrowLeft pos=' + q('#slidePos').textContent;
    key('ArrowRight');
    key('ArrowRight');
    if (q('#slidePos').textContent !== '2 / 2') return 'ArrowRight clamp failed';
    key(' ');
    if (q('#slidePos').textContent !== '2 / 2') return 'Space should not pass last slide';
    key('ArrowLeft');
    if (q('#slidePos').textContent !== '1 / 2') return 'ArrowLeft after space failed';
    key('Escape');
    if (!show.hidden) return 'Esc did not close slideshow';
    click(q('#boardPresent'));
    if (show.hidden) return 'slideshow did not reopen';
    click(q('#slideClose'));
    if (!show.hidden) return 'close button did not close';
    ids.slide1 = it.id; ids.slide2 = it2.id;
    return true;
  });

  check('dragging moves blocks past a threshold and resizing respects minimums', async () => {
    click(q('#boardTools [data-add="sticky"]'));
    const it = S.boardState().items[S.boardState().items.length - 1];
    const ta = itemEl(it.id).querySelector('textarea.board-field');
    setField(ta, 'Drag me');
    focusout(ta);
    const el = () => itemEl(it.id);
    const card = el().querySelector('.board-rich');
    let r = card.getBoundingClientRect();
    const cx = r.left + r.width / 2, cy = r.top + r.height / 2;
    const v = S.boardState().view;
    const before = { x: stateItem(it.id).x, y: stateItem(it.id).y };
    pe('pointerdown', card, cx, cy);
    pe('pointermove', board, cx + 2, cy + 2);
    pe('pointerup', board, cx + 2, cy + 2);
    if (stateItem(it.id).x !== before.x || stateItem(it.id).y !== before.y) return 'tiny drag moved item';
    if (S.boardUi().selectedId !== it.id) return 'pointerdown did not select';
    r = el().querySelector('.board-rich').getBoundingClientRect();
    pe('pointerdown', el().querySelector('.board-rich'), r.left + 10, r.top + 10);
    pe('pointermove', board, r.left + 30, r.top + 20);
    pe('pointermove', board, r.left + 70, r.top + 50);
    if (!el().classList.contains('dragging')) return 'no dragging class while moved';
    pe('pointerup', board, r.left + 70, r.top + 50);
    if (el().classList.contains('dragging')) return 'dragging class stuck';
    const moved = stateItem(it.id);
    const expX = before.x + Math.round(60 / v.z), expY = before.y + Math.round(40 / v.z);
    if (Math.abs(moved.x - expX) > 1 || Math.abs(moved.y - expY) > 1) return 'moved=' + JSON.stringify({ x: moved.x, y: moved.y }) + ' expected=' + JSON.stringify({ x: expX, y: expY });

    /* resize via the bottom-right handle */
    const rz = el().querySelector('.board-resize');
    if (!rz) return 'no resize handle';
    const rr = rz.getBoundingClientRect();
    const w0 = moved.w, h0 = moved.h;
    pe('pointerdown', rz, rr.left + 5, rr.top + 5);
    pe('pointermove', board, rr.left + 45, rr.top + 30);
    pe('pointermove', board, rr.left + 85, rr.top + 55);
    pe('pointerup', board, rr.left + 85, rr.top + 55);
    const resized = stateItem(it.id);
    const expW = Math.round(w0 + 80 / v.z), expH = Math.round(h0 + 50 / v.z);
    if (Math.abs(resized.w - expW) > 1 || Math.abs(resized.h - expH) > 1) return 'resized=' + JSON.stringify({ w: resized.w, h: resized.h }) + ' expected=' + JSON.stringify({ w: expW, h: expH });
    const rz2 = el().querySelector('.board-resize').getBoundingClientRect();
    pe('pointerdown', el().querySelector('.board-resize'), rz2.left + 5, rz2.top + 5);
    pe('pointermove', board, rz2.left - 500, rz2.top - 500);
    pe('pointermove', board, rz2.left - 1000, rz2.top - 1000);
    pe('pointerup', board, rz2.left - 1000, rz2.top - 1000);
    const min = stateItem(it.id);
    if (min.w !== 120 || min.h !== 120) return 'sticky min=' + min.w + 'x' + min.h;
    ids.drag = it.id;
    return true;
  });

  check('panning, wheel zoom around the pointer, zoom buttons and Fit work', () => {
    key('Escape');
    if (S.boardUi().selectedId !== null) return 'Escape did not deselect';
    const br = board.getBoundingClientRect();
    let v = S.boardState().view;
    const start = { x: v.x, y: v.y };
    pe('pointerdown', board, br.left + 8, br.top + 8);
    pe('pointermove', board, br.left + 30, br.top + 22);
    pe('pointermove', board, br.left + 48, br.top + 38);
    pe('pointerup', board, br.left + 48, br.top + 38);
    v = S.boardState().view;
    if (Math.abs(v.x - (start.x + 40)) > 0.01 || Math.abs(v.y - (start.y + 30)) > 0.01) return 'pan=' + JSON.stringify({ x: v.x, y: v.y }) + ' expected=' + JSON.stringify({ x: start.x + 40, y: start.y + 30 });
    const worldTransform = world.style.transform;
    if (worldTransform.indexOf('translate(' + v.x + 'px, ' + v.y + 'px)') !== 0) return 'transform=' + worldTransform;
    board.dispatchEvent(new WheelEvent('wheel', { bubbles: true, cancelable: true, deltaY: 100 }));
    const afterWheel = S.boardState().view;
    if (Math.abs(afterWheel.y - (v.y - 100)) > 0.01) return 'wheel pan y=' + afterWheel.y;
    if (afterWheel.x !== v.x) return 'wheel pan changed x';
    const px = Math.round(br.left + br.width * 0.6), py = Math.round(br.top + br.height * 0.4);
    v = S.boardState().view;
    const wx = (px - br.left - v.x) / v.z, wy = (py - br.top - v.y) / v.z;
    board.dispatchEvent(new WheelEvent('wheel', { bubbles: true, cancelable: true, ctrlKey: true, deltaY: -200, clientX: px, clientY: py }));
    const z = S.boardState().view;
    if (!(z.z > v.z)) return 'ctrl wheel did not zoom in: ' + v.z + ' -> ' + z.z;
    const wx2 = (px - br.left - z.x) / z.z, wy2 = (py - br.top - z.y) / z.z;
    if (Math.abs(wx2 - wx) > 0.2 || Math.abs(wy2 - wy) > 0.2) return 'zoom not around pointer: ' + JSON.stringify({ wx, wy, wx2, wy2 });
    S.zoomBoardBy(100); if (S.boardState().view.z !== 2.5) return 'max zoom=' + S.boardState().view.z;
    S.zoomBoardBy(0.0001); if (S.boardState().view.z !== 0.25) return 'min zoom=' + S.boardState().view.z;
    click(q('#boardZoomIn'));
    if (!(S.boardState().view.z > 0.25)) return 'zoom in button failed';
    click(q('#boardZoomOut'));
    click(q('#boardZoom'));
    if (Math.abs(S.boardState().view.z - 1) > 1e-6) return '100% reset z=' + S.boardState().view.z;
    if (q('#boardZoom').textContent !== '100%') return 'zoom label=' + q('#boardZoom').textContent;
    click(q('#boardFit'));
    const fv = S.boardState().view;
    if (!(fv.z >= 0.25 && fv.z <= 1.4)) return 'fit z=' + fv.z;
    const r = board.getBoundingClientRect(), bw = board.clientWidth, bh = board.clientHeight;
    for (const it of S.boardState().items) {
      const left = it.x * fv.z + fv.x, top = it.y * fv.z + fv.y;
      const right = left + it.w * fv.z, bottom = top + it.h * fv.z;
      if (left < -1 || top < -1 || right > bw + 1 || bottom > bh + 1) return 'item outside fitted view: ' + JSON.stringify({ it: it.id, left, top, right, bottom, bw, bh, fv });
    }
    if (q('#boardEmpty').hidden !== true) return 'empty hint should be hidden';
    return true;
  });

  check('selection bar duplicates, reorders, deletes, and keyboard shortcuts work', () => {
    const sticky = ids.drag;
    if (!selectItem(sticky)) return 'could not select sticky';
    const before = countItems();
    click(q('#boardSelbar [data-selact="duplicate"]'));
    if (countItems() !== before + 1) return 'duplicate count=' + countItems();
    const copyId = S.boardUi().selectedId;
    if (!copyId || copyId === sticky) return 'copy not selected';
    const orig = stateItem(sticky), copy = stateItem(copyId);
    if (copy.x !== orig.x + 26 || copy.y !== orig.y + 26) return 'copy offset=' + JSON.stringify({ x: copy.x, y: copy.y });
    if (!itemEl(copyId)) return 'copy not rendered';
    click(q('#boardSelbar [data-selact="back"]'));
    if (S.boardState().items[0].id !== copyId) return 'not sent to back';
    if (S.boardUi().selectedId !== copyId) return 'selection lost after back';
    click(q('#boardSelbar [data-selact="front"]'));
    const arr = S.boardState().items;
    if (arr[arr.length - 1].id !== copyId) return 'not brought to front';
    key('Delete');
    if (countItems() !== before) return 'Delete count=' + countItems();
    if (itemEl(copyId)) return 'deleted element still present';
    if (S.boardUi().selectedId !== null) return 'selection not cleared after delete';
    if (!q('#boardSelbar').hidden) return 'selbar visible with no selection';
    if (!selectItem(sticky)) return 'reselect failed';
    key('d', { ctrlKey: true });
    if (countItems() !== before + 1) return 'Ctrl+D count=' + countItems();
    const dupId = S.boardUi().selectedId;
    if (!dupId || dupId === sticky) return 'Ctrl+D did not select copy';
    key('Escape');
    if (S.boardUi().selectedId !== null) return 'Escape did not deselect after dup';
    if (!q('#boardSelbar').hidden) return 'selbar visible after Escape';
    /* clean up the duplicate so later snapshots stay tidy */
    if (selectItem(dupId)) { key('Delete'); }
    if (countItems() !== before) return 'cleanup count=' + countItems();
    return true;
  });

  check('Link tool connects two blocks with a curved arrow and Esc cancels linking', () => {
    const before = (S.boardState().links || []).length;
    const srcId = ids.text, tgtId = ids.shape;
    const srcEl = () => itemEl(srcId), tgtEl = () => itemEl(tgtId);
    const srcCard = srcEl().querySelector('.board-card');
    const tgtCard = tgtEl().querySelector('.board-shape');
    click(q('#boardLink'));
    if (!board.classList.contains('link-on')) return 'board not in link mode';
    if (!q('#boardLink').classList.contains('on') || q('#boardLink').getAttribute('aria-pressed') !== 'true') return 'link button state';
    if (S.boardUi().boardLinkMode !== true) return 'state not link mode';
    if (!/Linking/.test(q('#boardHint').textContent)) return 'hint=' + q('#boardHint').textContent;
    const rr = srcCard.getBoundingClientRect();
    pe('pointerdown', srcCard, rr.left + 5, rr.top + 5);
    pe('pointerup', srcCard, rr.left + 5, rr.top + 5);
    if (S.boardUi().boardLinkPick !== srcId) return 'pick=' + S.boardUi().boardLinkPick;
    if (!srcEl().classList.contains('link-source')) return 'source class missing';
    if (!/Linking from/.test(q('#boardHint').textContent)) return 'pick hint=' + q('#boardHint').textContent;
    /* clicking the same source cancels the pick */
    pe('pointerdown', srcCard, rr.left + 5, rr.top + 5);
    pe('pointerup', srcCard, rr.left + 5, rr.top + 5);
    if (S.boardUi().boardLinkPick !== null) return 'same source did not cancel pick';
    if (srcEl().classList.contains('link-source')) return 'source class stuck';
    /* pick again and connect */
    pe('pointerdown', srcCard, rr.left + 5, rr.top + 5);
    pe('pointerup', srcCard, rr.left + 5, rr.top + 5);
    const tr = tgtCard.getBoundingClientRect();
    pe('pointerdown', tgtCard, tr.left + 4, tr.top + 4);
    pe('pointerup', tgtCard, tr.left + 4, tr.top + 4);
    if (S.boardUi().boardLinkMode) return 'link mode stayed on after connecting';
    if (board.classList.contains('link-on')) return 'board link-on class stuck';
    const links = S.boardState().links || [];
    if (links.length !== before + 1) return 'links=' + JSON.stringify(links);
    const link = links[links.length - 1];
    if (link.from !== srcId || link.to !== tgtId || link.kind !== 'arrow' || link.color !== 'accent') return 'link=' + JSON.stringify(link);
    if (S.boardUi().selectedLinkId !== link.id) return 'new link not selected';
    if (S.boardUi().selectedId !== null) return 'block selection not cleared';
    const g = q('.board-link[data-link="' + link.id + '"]');
    if (!g) return 'link svg missing';
    const line = g.querySelector('.link-line'), hit = g.querySelector('.link-hit'), head = g.querySelector('.link-head');
    if (!line || !hit || !head) return 'svg parts missing';
    if (!/^M .* C /.test(line.getAttribute('d'))) return 'not a curved path: ' + line.getAttribute('d');
    if (!hit.classList.contains('board-edge-hit')) return 'hit path class';
    if (world.firstElementChild.id !== 'boardEdges') return 'edge layer not first in world';
    if (!q('#boardSelbar').textContent.includes('Arrow') || !q('#boardSelbar button[data-selact="deleteLink"]')) return 'link selbar missing';
    /* Esc cancels link mode and any source pick */
    click(q('#boardLink'));
    const srcCard2 = srcEl().querySelector('.board-card');
    const rr2 = srcCard2.getBoundingClientRect();
    pe('pointerdown', srcCard2, rr2.left + 5, rr2.top + 5);
    pe('pointerup', srcCard2, rr2.left + 5, rr2.top + 5);
    if (S.boardUi().boardLinkPick !== srcId) return 'second pick setup failed';
    key('Escape');
    if (S.boardUi().boardLinkMode || S.boardUi().boardLinkPick !== null) return 'Esc did not cancel link mode';
    if (board.classList.contains('link-on') || srcEl().classList.contains('link-source')) return 'Esc left link state behind';
    if ((S.boardState().links || []).length !== before + 1) return 'Esc changed links';
    ids.link1 = link.id;
    return true;
  });

  check('dragging a block handle previews and creates a link, empty release cancels', () => {
    const srcId = ids.slide1, tgtId = ids.slide2;
    S.moveBoardItem(srcId, 'front');
    S.moveBoardItem(tgtId, 'front');
    const srcItem = () => stateItem(srcId), tgtItem = () => stateItem(tgtId);
    const before = (S.boardState().links || []).length;
    const handle = itemEl(srcId).querySelector('.board-connect');
    if (!handle) return 'connect handle missing';
    const hr = handle.getBoundingClientRect();
    const boardRect = board.getBoundingClientRect();
    const v = S.boardState().view;
    const at = (it) => [boardRect.left + (it.x + it.w / 2) * v.z + v.x, boardRect.top + (it.y + it.h / 2) * v.z + v.y];
    const all = S.boardState().items;
    let minX = Infinity, minY = Infinity;
    for (const it of all) { minX = Math.min(minX, it.x); minY = Math.min(minY, it.y); }
    const [ex, ey] = [boardRect.left + (minX - 200) * v.z + v.x, boardRect.top + (minY - 200) * v.z + v.y];
    const [tx, ty] = at(tgtItem());
    pe('pointerdown', handle, hr.left + hr.width / 2, hr.top + hr.height / 2);
    if (!board.classList.contains('link-dragging') || !S.boardUi().boardLinkDragging) return 'drag state not set';
    if (S.boardUi().selectedId !== srcId) return 'source not selected';
    pe('pointermove', board, ex, ey);
    if (!q('.board-link-preview .link-line')) return 'preview path missing';
    if (q('.board-item.link-target')) return 'empty point marked target';
    pe('pointermove', board, tx, ty);
    if (!itemEl(tgtId).classList.contains('link-target')) return 'target highlight missing';
    if (!q('.board-link-preview .link-line')) return 'preview disappeared over target';
    pe('pointerup', board, tx, ty);
    if (S.boardUi().boardLinkDragging || board.classList.contains('link-dragging')) return 'drag state stuck';
    if (q('.board-item.link-target')) return 'target class stuck';
    const links = S.boardState().links || [];
    if (links.length !== before + 1) return 'handle link not created: ' + JSON.stringify(links);
    const link = links[links.length - 1];
    if (link.from !== srcId || link.to !== tgtId || link.kind !== 'arrow') return 'handle link=' + JSON.stringify(link);
    if (S.boardUi().selectedLinkId !== link.id) return 'created link not selected';
    if (q('.board-link-preview')) return 'preview left behind';
    if (qa('.board-link').length !== links.length) return 'rendered link count=' + qa('.board-link').length;
    ids.link2 = link.id;
    /* releasing on empty space cancels, and pointercancel cancels too */
    const h2 = itemEl(ids.shape).querySelector('.board-connect');
    const hr2 = h2.getBoundingClientRect();
    pe('pointerdown', h2, hr2.left + 4, hr2.top + 4);
    pe('pointermove', board, ex, ey);
    if (!q('.board-link-preview')) return 'preview missing for cancel drag';
    pe('pointerup', board, ex, ey);
    if ((S.boardState().links || []).length !== before + 1) return 'empty release created link';
    if (q('.board-link-preview') || S.boardUi().boardLinkDragging) return 'empty release left drag state';
    pe('pointerdown', h2, hr2.left + 4, hr2.top + 4);
    pe('pointermove', board, tx, ty);
    pe('pointercancel', board, tx, ty);
    if ((S.boardState().links || []).length !== before + 1) return 'pointercancel created link';
    if (q('.board-link-preview') || S.boardUi().boardLinkDragging) return 'pointercancel left drag state';
    return true;
  });

  check('selected links take colour, line/arrow, reverse and delete', () => {
    const l1id = ids.link1;
    const hit = q('.board-link[data-link="' + l1id + '"] .link-hit');
    if (!hit) return 'link hit path missing';
    pe('pointerdown', hit, 5, 5);
    pe('pointerup', board, 5, 5);
    if (S.boardUi().selectedLinkId !== l1id) return 'edge click did not select link';
    if (S.boardUi().selectedId !== null) return 'block stayed selected';
    if (q('#boardSelbar').hidden) return 'link selbar hidden';
    const swatches = qa('#boardSelbar [data-sel-link-color]');
    if (swatches.length < 6) return 'colour swatches=' + swatches.length;
    click(q('#boardSelbar [data-sel-link-color="rose"]'));
    let link = (S.boardState().links || []).find(l => l.id === l1id);
    if (link.color !== 'rose') return 'color=' + link.color;
    if (!q('#boardSelbar [data-sel-link-color="rose"]').classList.contains('on')) return 'rose swatch not on';
    let g = q('.board-link[data-link="' + l1id + '"]');
    if (g.style.getPropertyValue('--link-color') !== '#c0677e') return 'svg colour=' + g.style.getPropertyValue('--link-color');
    click(q('#boardSelbar [data-selact="linkKind"]'));
    link = (S.boardState().links || []).find(l => l.id === l1id);
    if (link.kind !== 'line') return 'kind=' + link.kind;
    if (q('.board-link[data-link="' + l1id + '"] .link-head')) return 'line still has arrowhead';
    click(q('#boardSelbar [data-selact="linkKind"]'));
    link = (S.boardState().links || []).find(l => l.id === l1id);
    if (link.kind !== 'arrow' || !q('.board-link[data-link="' + l1id + '"] .link-head')) return 'kind toggle back failed';
    const fromBefore = link.from, toBefore = link.to;
    click(q('#boardSelbar [data-selact="linkReverse"]'));
    link = (S.boardState().links || []).find(l => l.id === l1id);
    if (link.from !== toBefore || link.to !== fromBefore) return 'reverse failed=' + JSON.stringify(link);
    if (S.boardUi().selectedLinkId !== l1id) return 'selection lost after reverse';
    /* leave it as a reversed rose line for reload, export and open-save checks */
    click(q('#boardSelbar [data-selact="linkKind"]'));
    const tmp = S.addBoardLink(ids.text, ids.embed, { color: 'sky', kind: 'line' });
    if (!tmp) return 'temp link not created';
    const count = S.boardState().links.length;
    if (S.boardUi().selectedLinkId !== tmp.id) return 'temp link not selected';
    click(q('#boardSelbar [data-selact="deleteLink"]'));
    if (S.boardState().links.length !== count - 1) return 'Unlink button did not remove';
    if (S.boardState().links.some(l => l.id === tmp.id)) return 'temp link still in state';
    if (S.boardUi().selectedLinkId !== null || !q('#boardSelbar').hidden) return 'link selection not cleared';
    const tmp2 = S.addBoardLink(ids.text, ids.database, { color: 'sage', kind: 'arrow' });
    if (!tmp2) return 'second temp link not created';
    key('Delete');
    if (S.boardState().links.some(l => l.id === tmp2.id)) return 'Delete key did not remove link';
    if (!q('#boardSelbar').hidden) return 'selbar still visible after Delete';
    /* selecting a block clears link selection */
    const hit2 = q('.board-link[data-link="' + ids.link2 + '"] .link-hit');
    pe('pointerdown', hit2, 5, 5); pe('pointerup', board, 5, 5);
    if (S.boardUi().selectedLinkId !== ids.link2) return 'L2 not selected';
    if (!selectItem(ids.drag)) return 'could not select a block';
    if (S.boardUi().selectedLinkId !== null) return 'link stayed selected when block selected';
    key('Escape');
    return true;
  });

  check('links follow moved blocks and are removed with their endpoints', () => {
    const sel = '.board-link[data-link="' + ids.link2 + '"] .link-line';
    const beforeD = q(sel).getAttribute('d');
    const card = itemEl(ids.slide2).querySelector('.board-slide-card');
    if (!card) return 'slide card missing';
    pe('pointerdown', card, 200, 200);
    pe('pointermove', board, 240, 210);
    pe('pointerup', board, 240, 210);
    const afterD = q(sel).getAttribute('d');
    if (beforeD === afterD) return 'edge did not follow moved block';
    const tmpItem = S.addBoardItem('sticky', { x: -2600, y: -2600, text: 'Temp link' }, { noEdit: true });
    if (!tmpItem) return 'temp block not created';
    const tmpLink = S.addBoardLink(ids.text, tmpItem.id);
    if (!tmpLink) return 'temp block link not created';
    const total = S.boardState().links.length;
    if (!q('.board-link[data-link="' + tmpLink.id + '"]')) return 'temp link svg missing';
    if (!selectItem(tmpItem.id)) return 'temp block not selectable';
    key('Delete');
    if (S.boardState().items.some(i => i.id === tmpItem.id)) return 'temp block not deleted';
    if (S.boardState().links.length !== total - 1) return 'link survived block deletion';
    if (S.boardState().links.some(l => l.id === tmpLink.id)) return 'orphan link in state';
    if (q('.board-link[data-link="' + tmpLink.id + '"]')) return 'orphan link svg still rendered';
    key('Escape');
    return true;
  });

  check('canvas editing keeps the note editor and ink undo stacks untouched', async () => {
    S.applyMode('draw');
    await frames();
    const cv = q('#canvas');
    const r = cv.getBoundingClientRect();
    if (r.width < 10 || r.height < 10) return 'draw canvas has no size';
    const before = S.activeNote().strokes.length;
    pe('pointerdown', cv, r.left + 20, r.top + 20, { pointerId: 9 });
    pe('pointermove', cv, r.left + 60, r.top + 50, { pointerId: 9 });
    pe('pointerup', cv, r.left + 60, r.top + 50, { pointerId: 9 });
    if (S.activeNote().strokes.length !== before + 1) return 'ink stroke not recorded';
    S.applyMode('canvas');
    await frames();
    if (S.currentMode() !== 'canvas') return 'did not return to canvas';
    key('z', { ctrlKey: true });
    if (S.activeNote().strokes.length !== before + 1) return 'Ctrl+Z in canvas undid ink';
    if (!S.boardState().items.length) return 'board emptied after Ctrl+Z';
    /* drop the test stroke again so the persisted note stays text-only */
    S.activeNote().strokes.length = before;
    return true;
  });

  check('mode toggle cycles write -> draw -> canvas -> write', () => {
    const tg = q('#modeToggle');
    const before = S.currentMode();
    if (before !== 'canvas') return 'expected canvas, got ' + before;
    click(tg);
    if (S.currentMode() !== 'write') return 'canvas -> ' + S.currentMode();
    click(tg);
    if (S.currentMode() !== 'draw') return 'write -> ' + S.currentMode();
    click(tg);
    if (S.currentMode() !== 'canvas') return 'draw -> ' + S.currentMode();
    return true;
  });

  check('split canvas shows the writing editor beside the edgeless board', async () => {
    const btn = q('#modeSeg [data-mode="split-canvas"]');
    if (!btn) return 'no split canvas button';
    click(btn);
    if (S.currentMode() !== 'split-canvas') return 'mode=' + S.currentMode();
    if (!btn.classList.contains('on')) return 'split canvas button not active';
    if (q('#app').getAttribute('data-mode') !== 'split-canvas') return 'app mode=' + q('#app').getAttribute('data-mode');
    if (localStorage.getItem('slate.mode') !== 'split-canvas') return 'mode not remembered';
    if (getComputedStyle(q('.board-pane')).display !== 'flex') return 'board hidden';
    if (getComputedStyle(q('.editor-pane')).display !== 'flex') return 'editor hidden';
    if (getComputedStyle(q('.canvas-pane')).display !== 'none') return 'draw pane visible';
    await frames();
    const er = q('.editor-pane').getBoundingClientRect(), br = q('.board-pane').getBoundingClientRect();
    if (er.width < 100 || br.width < 100) return 'panes not sized: ' + er.width + '/' + br.width;
    if (er.right > br.left + 2) return 'panes not side by side: ' + er.right + ' vs ' + br.left;
    if (Math.abs(er.top - br.top) > 2 || Math.abs(er.bottom - br.bottom) > 2) return 'panes not aligned';
    if (q('#body').innerText.indexOf('Original body stays here') < 0) return 'editor body missing';
    if (!q('#boardWorld .board-item')) return 'board blocks missing';
    const ink = q('#boardInk');
    if (!ink || !ink.width || !ink.height) return 'board ink not sized';
    return true;
  });

  check('split canvas keeps board and editor actions independent', async () => {
    const bodyBefore = S.activeNote().body;
    click(q('#boardTools [data-add="sticky"]'));
    const added = S.boardState().items[S.boardState().items.length - 1];
    if (!added || added.type !== 'sticky') return 'sticky not added in split';
    if (S.boardUi().editingId !== added.id) return 'sticky did not enter editing';
    if (!document.activeElement || !document.activeElement.classList.contains('board-field')) return 'sticky editor not focused';
    if (S.activeNote().body !== bodyBefore) return 'board action changed note body';
    const ta = itemEl(added.id).querySelector('textarea.board-field');
    ta.dispatchEvent(new KeyboardEvent('keydown', { bubbles: true, cancelable: true, key: 'Escape' }));
    if (S.boardUi().editingId !== null) return 'Esc did not end editing';
    if (!selectItem(added.id)) return 'could not select temp block';
    /* Delete inside the writing editor must not touch the selected board block */
    q('#body').dispatchEvent(new KeyboardEvent('keydown', { bubbles: true, cancelable: true, key: 'Delete' }));
    if (!S.boardState().items.some(i => i.id === added.id)) return 'Delete in editor removed board block';
    key('Delete');
    if (S.boardState().items.some(i => i.id === added.id)) return 'Delete key did not remove block in split canvas';
    if (S.activeNote().body !== bodyBefore) return 'board delete changed note body';
    /* Switching notes in split canvas refreshes both sides */
    S.selectNote(otherId);
    await frames();
    if (S.activeNote().id !== otherId) return 'note switch failed';
    if (q('#body').innerText.indexOf('Snippet from beta') < 0) return 'editor not updated in split';
    if (q('#boardWorld .board-item')) return 'old board blocks leaked on note switch in split';
    if (q('#boardEmpty').hidden) return 'empty board hint missing for second note in split';
    S.selectNote(firstId);
    await frames();
    if (S.activeNote().id !== firstId) return 'did not return to first note';
    if (!q('#boardWorld .board-item')) return 'board not restored on note switch in split';
    /* leave split for the reload test */
    click(q('#modeSeg [data-mode="canvas"]'));
    if (S.currentMode() !== 'canvas') return 'return to canvas failed';
    return true;
  });

  check('an image can be added to the canvas and stays out of the note body', async () => {
    const b64 = 'iVBORw0KGgoAAAANSUhEUgAAAAIAAAACCAYAAABytg0kAAAAFElEQVR42mP8z8Dwn4GBgYGJAQoAHgQCAZ7f2kQAAAAASUVORK5CYII=';
    const bin = atob(b64);
    const bytes = new Uint8Array(bin.length);
    for (let i = 0; i < bin.length; i++) bytes[i] = bin.charCodeAt(i);
    const file = new File([bytes], 'dot.png', { type: 'image/png' });
    const beforeCount = countItems();
    await S.attachBoardImage(file, { cx: 200, cy: 160 });
    if (countItems() !== beforeCount + 1) return 'image item not added';
    const it = S.boardState().items[S.boardState().items.length - 1];
    if (!it || it.type !== 'image' || !it.imgId) return 'image item=' + JSON.stringify(it);
    const n = S.activeNote();
    if (!n.images.some(im => im.id === it.imgId)) return 'image not stored on note';
    const img = itemEl(it.id).querySelector('.board-image img');
    if (!img || !/^data:image\//.test(img.src)) return 'image not rendered: ' + (img && img.src.slice(0, 40));
    if (Math.round(200 - it.w / 2) !== it.x || Math.round(160 - it.h / 2) !== it.y) return 'image position=' + JSON.stringify({ x: it.x, y: it.y, w: it.w, h: it.h });
    if (it.w < 120 || it.h < 80) return 'image too small: ' + it.w + 'x' + it.h;
    if (S.activeNote().body.indexOf('slateimg') >= 0) return 'image token leaked into body';
    ids.image = it.id;
    return true;
  });

  check('cleanCanvas drops broken blocks and clamps hostile values', () => {
    const cleaned = S.cleanCanvas({
      view: { x: 'nan', y: 5, z: 99 },
      items: [
        null, {}, { id: 'bad', type: 'virus' },
        { id: 'dup', type: 'text', x: 1, y: 2, w: 1e9, h: -50, text: 'keep' },
        { id: 'dup', type: 'text', x: 5, y: 6, text: 'second' },
        { id: 's', type: 'sticky', tone: 'neon', text: 'x' },
        { id: 'sh', type: 'shape', shape: 'star', tone: 'rainbow', w: 99999 },
        { id: 'e', type: 'embed', url: 'javascript:alert(1)' },
        { id: 'e2', type: 'embed', url: 'example.org/a' },
        { id: 'd', type: 'database', rows: [{ id: 'r1', name: 'a', status: 'weird' }, { id: 'r1', name: 'b', status: 'doing' }], view: 'gantt' },
        { id: 'p', type: 'page', noteId: 42 },
        { id: 'sl', type: 'slide', title: 'T', body: 'B' },
        { id: 'im', type: 'image', imgId: 'abc' }
      ],
      strokes: [
        { c: 'javascript:alert(1)', w: 999, e: 'yes', p: [[2, -1, 5], [100001, -100001, 0.4]] },
        { c: '#b3572f', w: 2.4, e: true, p: [] },
        null
      ]
    });
    const noStrokes = S.cleanCanvas({ strokes: 'not-an-array' });
    if (!Array.isArray(noStrokes.strokes) || noStrokes.strokes.length !== 0) return 'bad strokes kept=' + JSON.stringify(noStrokes.strokes);
    if (cleaned.view.z !== 2.5 || cleaned.view.y !== 5 || cleaned.view.x !== 0) return 'view=' + JSON.stringify(cleaned.view);
    const byType = {};
    for (const it of cleaned.items) byType[it.type] = (byType[it.type] || []).concat(it);
    if (cleaned.items.length !== 10) return 'count=' + cleaned.items.length;
    const texts = byType.text || [];
    if (texts.length !== 2 || texts[0].id === texts[1].id) return 'dup ids=' + JSON.stringify(texts.map(t => t.id));
    if (texts[0].w > 2400 || texts[0].h < 50) return 'clamp=' + JSON.stringify(texts[0]);
    if (byType.sticky[0].tone !== 'yellow') return 'sticky tone=' + byType.sticky[0].tone;
    if (byType.shape[0].shape !== 'rect' || byType.shape[0].tone !== 'accent' || byType.shape[0].w > 2400) return 'shape=' + JSON.stringify(byType.shape[0]);
    if (byType.embed[0].url !== '' || byType.embed[1].url !== 'https://example.org/a') return 'embed urls=' + JSON.stringify(byType.embed.map(e => e.url));
    if (byType.database[0].view !== 'table' || byType.database[0].rows[1].status !== 'doing') return 'db=' + JSON.stringify(byType.database[0]);
    if (byType.database[0].rows[1].id === byType.database[0].rows[0].id) return 'row ids not deduped';
    if (byType.database[0].rows[0].status !== 'todo') return 'status sanitize=' + byType.database[0].rows[0].status;
    if (byType.page[0].noteId !== '') return 'page id=' + JSON.stringify(byType.page[0].noteId);
    if (byType.image[0].imgId !== 'abc') return 'imgId=' + byType.image[0].imgId;
    if (cleaned.strokes.length !== 1) return 'ink strokes=' + JSON.stringify(cleaned.strokes);
    const st = cleaned.strokes[0];
    if (st.c !== '#1b1a17') return 'ink colour=' + st.c;
    if (st.w !== 40 || st.e !== false) return 'ink sanitize=' + JSON.stringify({ w: st.w, e: st.e });
    if (st.p.length !== 2 || st.p[0][0] !== 2 || st.p[0][1] !== -1 || st.p[0][2] !== 1) return 'ink point clamp=' + JSON.stringify(st.p);
    if (st.p[1][0] !== 100000 || st.p[1][1] !== -100000 || st.p[1][2] !== 0.4) return 'ink world bounds=' + JSON.stringify(st.p[1]);
    return true;
  });

  check('cleanCanvas validates connectors, drops orphans, self-links and duplicates', () => {
    const c = S.cleanCanvas({
      items: [
        { id: 'a', type: 'text', x: 0, y: 0, w: 200, h: 100 },
        { id: 'b', type: 'sticky', x: 300, y: 0, w: 200, h: 100 }
      ],
      links: [
        { id: 'l1', from: 'a', to: 'b', color: 'rose', kind: 'line' },
        { id: 'l1', from: 'a', to: 'a', color: 'rose', kind: 'arrow' },
        { id: 'l2', from: 'a', to: 'b', color: 'sky', kind: 'line' },
        { id: 'l3', from: 'a', to: 'missing', color: 'sky', kind: 'line' },
        { id: 'l4', from: 'missing', to: 'b' },
        { id: 'l5', from: 'b', to: 'a', color: 'neon', kind: 'laser' },
        null, 'x', {}
      ]
    });
    if (!Array.isArray(c.links)) return 'links missing';
    if (c.links.length !== 2) return 'links=' + JSON.stringify(c.links);
    const l1 = c.links[0], l5 = c.links[1];
    if (l1.id !== 'l1' || l1.from !== 'a' || l1.to !== 'b' || l1.color !== 'rose' || l1.kind !== 'line') return 'l1=' + JSON.stringify(l1);
    if (l5.id !== 'l5' || l5.from !== 'b' || l5.to !== 'a' || l5.color !== 'accent' || l5.kind !== 'arrow') return 'l5=' + JSON.stringify(l5);
    const dup = S.cleanCanvas({
      items: [{ id: 'a', type: 'text' }, { id: 'b', type: 'sticky' }],
      links: [{ id: 'same', from: 'a', to: 'b' }, { id: 'same', from: 'b', to: 'a' }]
    });
    if (dup.links.length !== 2 || dup.links[0].id === dup.links[1].id) return 'dup link ids=' + JSON.stringify(dup.links);
    const self = S.cleanCanvas({ items: [{ id: 'a', type: 'sticky' }], links: [{ from: 'a', to: 'a' }] });
    if (self.links.length !== 0) return 'self link kept';
    const none = S.cleanCanvas({ links: 'nope' });
    if (!Array.isArray(none.links) || none.links.length !== 0) return 'bad links=' + JSON.stringify(none.links);
    return true;
  });

  for (const c of checks) {
    try {
      const d = await c.fn();
      out.push({ name: c.name, pass: d === true, detail: d === true ? '' : String(d) });
    } catch (e) {
      out.push({ name: c.name, pass: false, detail: String(e && e.stack || e) });
    }
  }
  return out;
})()'''

STAGE1 = STAGE1.replace("  const checks = [];\n  const check = (name, fn) => checks.push({ name, fn });", "  const out = [];\n  const checks = [];\n  const check = (name, fn) => checks.push({ name, fn });")

print("\n== canvas interactions ==")
batch = js(STAGE1)

# Real mouse double-click on a text block (the synthetic dblclick above bypasses
# pointer capture, which is exactly what used to break double-click-to-edit).
dbl = js("""(() => {
  const S = window.__slate;
  const id = window.__canvasTextId;
  if (!id) return { error: 'text block id missing' };
  S.moveBoardItem(id, 'front');
  const card = document.querySelector('.board-item[data-id="' + id + '"] .board-rich');
  if (!card) return { error: 'text card missing' };
  const r = card.getBoundingClientRect();
  return { id, x: r.left + r.width / 2, y: r.top + r.height / 2 };
})()""")
if "error" not in dbl:
    x, y = dbl["x"], dbl["y"]
    for count in (1, 2):
        cdp("Input.dispatchMouseEvent", type="mousePressed", x=x, y=y, button="left", buttons=1, clickCount=count)
        cdp("Input.dispatchMouseEvent", type="mouseReleased", x=x, y=y, button="left", buttons=0, clickCount=count)
    time.sleep(0.15)
    detail = js("""(() => {
      const S = window.__slate, q = (s) => document.querySelector(s);
      const id = window.__canvasTextId;
      if (S.boardUi().editingId !== id) return 'editingId=' + S.boardUi().editingId;
      const ta = q('.board-item[data-id="' + id + '"] textarea.board-field');
      if (!ta) return 'textarea missing';
      if (document.activeElement !== ta) return 'textarea not focused';
      ta.dispatchEvent(new KeyboardEvent('keydown', { bubbles: true, cancelable: true, key: 'Escape' }));
      if (S.boardUi().editingId !== null) return 'Esc did not end editing';
      if (q('.board-item[data-id="' + id + '"] textarea')) return 'textarea left behind';
      return true;
    })()""")
    batch.append({"name": "real mouse double-click opens a text block for editing", "pass": detail is True, "detail": "" if detail is True else str(detail)})
else:
    batch.append({"name": "real mouse double-click opens a text block for editing", "pass": False, "detail": dbl["error"]})

report(batch)
time.sleep(1.0)

snap = js("""(() => {
  const S = window.__slate, n = S.activeNote();
  return {
    id: n.id, title: n.title, body: n.body,
    canvas: S.boardState(),
    images: (n.images || []).map(i => i.id),
    notes: S.groupsState().notes.map(x => ({ id: x.id, title: x.title }))
  };
})()""")

# ---------------------------------------------------------------------------
# Stage 2: reload and verify persistence
# ---------------------------------------------------------------------------
goto_url(URL + "&reload=1&t=%d" % int(time.time()))
wait_for_load()

STAGE2 = r'''(async () => {
  const S = window.__slate;
  const q = (s) => document.querySelector(s);
  const out = [];
  const check = (name, fn) => { checks.push({ name, fn }); };
  const checks = [];
  const n = S.activeNote();
  check('canvas mode, active note, blocks and view survive reload', () => {
    if (S.currentMode() !== 'canvas') return 'mode=' + S.currentMode();
    if (!q('#modeSeg [data-mode="canvas"]').classList.contains('on')) return 'canvas button not active';
    if (n.id !== window.__snap.id) return 'active=' + n.id + ' expected=' + window.__snap.id;
    if (n.title !== window.__snap.title) return 'title=' + n.title;
    if (n.body !== window.__snap.body) return 'body=' + n.body;
    const want = window.__snap.canvas, got = S.boardState();
    if (got.items.length !== want.items.length) return 'items ' + got.items.length + ' vs ' + want.items.length;
    if (got.items.map(i => i.id).join(',') !== want.items.map(i => i.id).join(',')) return 'item order/ids differ';
    if (JSON.stringify(got.items) !== JSON.stringify(want.items)) {
      for (let i = 0; i < got.items.length; i++) {
        if (JSON.stringify(got.items[i]) !== JSON.stringify(want.items[i])) return 'item ' + i + ' differs got=' + JSON.stringify(got.items[i]) + ' want=' + JSON.stringify(want.items[i]);
      }
    }
    if (Math.abs(got.view.x - want.view.x) > 1e-6 || Math.abs(got.view.y - want.view.y) > 1e-6 || Math.abs(got.view.z - want.view.z) > 1e-6) return 'view=' + JSON.stringify(got.view) + ' want=' + JSON.stringify(want.view);
    if (JSON.stringify(got.strokes) !== JSON.stringify(want.strokes)) return 'ink strokes differ got=' + JSON.stringify(got.strokes) + ' want=' + JSON.stringify(want.strokes);
    if (JSON.stringify(got.links) !== JSON.stringify(want.links)) return 'links differ got=' + JSON.stringify(got.links) + ' want=' + JSON.stringify(want.links);
    if (document.querySelectorAll('#boardWorld .board-item').length !== want.items.length) return 'rendered=' + document.querySelectorAll('#boardWorld .board-item').length;
    return true;
  });
  check('connectors reload as curved SVG links with styles, direction and hit targets', () => {
    const links = S.boardState().links || [];
    if (links.length !== 2) return 'links=' + JSON.stringify(links);
    const byId = new Map(S.boardState().items.map(i => [i.id, i]));
    const line = links.find(l => l.color === 'rose' && l.kind === 'line');
    const arrow = links.find(l => l.color === 'accent' && l.kind === 'arrow');
    if (!line || !arrow) return 'missing styled links=' + JSON.stringify(links);
    if (byId.get(line.from).type !== 'shape' || byId.get(line.to).type !== 'text') return 'reversed link not persisted: ' + JSON.stringify(line);
    if (byId.get(arrow.from).type !== 'slide' || byId.get(arrow.to).type !== 'slide') return 'arrow endpoints=' + JSON.stringify(arrow);
    const groups = Array.from(document.querySelectorAll('#boardEdges .board-link:not(.board-link-preview)'));
    if (groups.length !== links.length) return 'groups=' + groups.length;
    const lg = document.querySelector('#boardEdges .board-link[data-link="' + line.id + '"]');
    const ag = document.querySelector('#boardEdges .board-link[data-link="' + arrow.id + '"]');
    if (!lg || !ag) return 'rendered link groups missing';
    if (lg.querySelector('.link-head')) return 'line link got an arrowhead';
    if (!ag.querySelector('.link-head')) return 'arrow link lost its arrowhead';
    for (const g of groups) {
      const p = g.querySelector('.link-line');
      if (!p || !/^M .* C /.test(p.getAttribute('d'))) return 'edge path not curved';
      if (!g.querySelector('.link-hit.board-edge-hit')) return 'edge hit target missing';
    }
    if (lg.style.getPropertyValue('--link-color') !== '#c0677e') return 'line colour=' + lg.style.getPropertyValue('--link-color');
    if (document.querySelectorAll('#boardEdges .board-link .link-hit').length !== links.length) return 'hit target count wrong';
    return true;
  });
  check('all block types and board ink render after reload, including linked page and image', () => {
    const types = ['text', 'sticky', 'shape', 'embed', 'database', 'page', 'slide', 'image'];
    for (const t of types) {
      if (!document.querySelector('#boardWorld .board-item[data-type="' + t + '"]')) return 'missing type ' + t;
    }
    const strokes = S.boardState().strokes;
    if (strokes.length !== 1 || strokes[0].p.length < 3) return 'ink strokes not persisted: ' + JSON.stringify(strokes);
    const ink = document.querySelector('#boardInk');
    if (!ink || !ink.width || !ink.height) return 'board ink canvas missing after reload';
    if (ink.dataset.ink !== '1') return 'board ink not painted count=' + ink.dataset.ink;
    const ipix = ink.getContext('2d').getImageData(0, 0, ink.width, ink.height).data;
    let iink = false;
    for (let i = 3; i < ipix.length; i += 4) if (ipix[i]) { iink = true; break; }
    if (!iink) return 'board ink blank after reload';
    const page = S.boardState().items.find(i => i.type === 'page');
    const linked = S.groupsState().notes.find(x => x.id === page.noteId);
    if (!linked) return 'page link broken: ' + page.noteId;
    if (page.noteId === window.__snap.id) return 'page should link to the other note';
    if (linked.title !== 'Second page') return 'linked title=' + linked.title;
    const pageEl = document.querySelector('.board-item[data-id="' + page.id + '"]');
    if (!pageEl || pageEl.querySelector('.board-page-title').textContent !== 'Second page') return 'linked card not showing page';
    const img = S.boardState().items.find(i => i.type === 'image');
    const imgEl = document.querySelector('.board-item[data-id="' + img.id + '"] img');
    if (!imgEl || !/^data:image\//.test(imgEl.src)) return 'canvas image not rendered or pruned';
    if (!n.images.some(im => im.id === img.imgId)) return 'image removed from note images';
    const sticky = document.querySelector('.board-item[data-type="sticky"]');
    if (sticky.dataset.tone !== 'stone') return 'sticky tone=' + sticky.dataset.tone;
    const stickyBg = getComputedStyle(sticky.querySelector('.board-sticky-card')).backgroundColor;
    if (stickyBg !== 'rgb(235, 229, 218)') return 'sticky stone bg=' + stickyBg;
    const shape = document.querySelector('.board-item[data-type="shape"]');
    if (shape.dataset.tone !== 'ink' || !shape.querySelector('.board-shape-text')) return 'shape lost';
    const db = document.querySelector('.board-item[data-type="database"]');
    if (db.querySelector('.board-db-title').value !== 'Roadmap') return 'database title lost';
    if (db.querySelectorAll('.db-list-row').length !== 3) return 'database list lost';
    return true;
  });
  check('note exports stay based on the note body, not canvas blocks', () => {
    const md = S.docMarkdown(S.noteDoc(n), n);
    if (md.indexOf('Original body stays here') < 0) return 'md missing body: ' + md.slice(0, 200);
    if (md.indexOf('Heading') >= 0 || md.indexOf('Call **Ada**') >= 0) return 'canvas text leaked to export: ' + md.slice(0, 400);
    if (S.serializeEditor().indexOf('Original body stays here') !== 0) return 'editor text=' + S.serializeEditor();
    return true;
  });
  check('Export all writes the whole canvas inside the save file', async () => {
    const oldClick = HTMLAnchorElement.prototype.click;
    const oldCreate = URL.createObjectURL;
    const oldRevoke = URL.revokeObjectURL;
    const links = [], blobs = [];
    HTMLAnchorElement.prototype.click = function () { links.push({ name: this.download, href: this.href }); };
    URL.createObjectURL = function (b) { blobs.push(b); return 'blob:test'; };
    URL.revokeObjectURL = function () {};
    try {
      document.getElementById('exportAllBtn').click();
      if (!blobs.length) return 'no blob created';
      const text = await blobs[0].text();
      const data = JSON.parse(text);
      if (data.version !== 2) return 'version=' + data.version;
      if (!Array.isArray(data.notes) || data.notes.length !== 2) return 'notes=' + (data.notes && data.notes.length);
      const saved = data.notes.find(x => x.id === n.id);
      if (!saved) return 'active note missing from export';
      if (!saved.canvas || saved.canvas.items.length !== S.boardState().items.length) return 'export canvas=' + JSON.stringify(saved.canvas && saved.canvas.items && saved.canvas.items.length);
      if (!saved.canvas.items.some(i => i.type === 'slide') || !saved.canvas.items.some(i => i.type === 'image')) return 'canvas types missing';
      if (!Array.isArray(saved.canvas.strokes) || saved.canvas.strokes.length !== 1) return 'board ink missing from export=' + JSON.stringify(saved.canvas && saved.canvas.strokes);
      if (JSON.stringify(saved.canvas.links) !== JSON.stringify(S.boardState().links)) return 'connectors missing from export=' + JSON.stringify(saved.canvas && saved.canvas.links);
      if (!links.length || !/\.json$/.test(links[0].name)) return 'download=' + JSON.stringify(links);
      return true;
    } finally {
      HTMLAnchorElement.prototype.click = oldClick;
      URL.createObjectURL = oldCreate;
      URL.revokeObjectURL = oldRevoke;
    }
  });
  for (const c of checks) {
    try {
      const d = await c.fn();
      out.push({ name: c.name, pass: d === true, detail: d === true ? '' : String(d) });
    } catch (e) {
      out.push({ name: c.name, pass: false, detail: String(e && e.stack || e) });
    }
  }
  return out;
})()'''

# expose snapshot before running stage 2
js("window.__snap = " + json.dumps({
    "id": snap["id"], "title": snap["title"], "body": snap["body"],
    "canvas": snap["canvas"], "images": snap["images"]
}))
print("\n== reload & export ==")
batch = js(STAGE2)
report(batch)

# ---------------------------------------------------------------------------
# Stage 3: Open save remaps page links and sanitizes canvas data
# ---------------------------------------------------------------------------
goto_url(URL + "&opensave=1&t=%d" % int(time.time()))
wait_for_load()
time.sleep(0.2)

OPEN_SAVE = r'''(async () => {
  const S = window.__slate;
  const q = (s) => document.querySelector(s);
  const sleep = (ms) => new Promise(r => setTimeout(r, ms));
  const out = [];
  const fixture = {
    app: 'slate', version: 2, groups: [{ id: 'g-old', name: 'Imported folder', parent: null }],
    notes: [
      { id: 'old-a', title: 'Alpha import', body: 'alpha text', group: 'g-old', updated: 2000,
        images: [], strokes: [], pasted: [],
        canvas: { view: { x: 12, y: 34, z: 1.25 },
          strokes: [{ c: '#b3572f', w: 2.4, e: false, p: [[10, 20, 0.5], [100, 120, 0.5], [200, 60, 0.5]] }],
          links: [
            { id: 'lk1', from: 'p1', to: 't1', color: 'sky', kind: 'line' },
            { id: 'lk1', from: 't1', to: 'p1', color: 'neon', kind: 'curve' },
            { id: 'lk3', from: 'p1', to: 'p1' },
            { id: 'lk4', from: 'p1', to: 'missing' },
            { id: 'lk5', from: 'p1', to: 't1', color: 'rose' }
          ],
          items: [
          { id: 'p1', type: 'page', x: 10, y: 20, w: 300, h: 170, noteId: 'old-b' },
          { id: 't1', type: 'text', x: 50, y: 60, w: 320, h: 180, text: '# Imported canvas' },
          { id: 'bad', type: 'unknown' },
          { id: 'db1', type: 'database', x: 0, y: 0, w: 400, h: 260, title: 'Data', view: 'board', rows: [{ id: 'r1', name: 'One', status: 'doing' }] }
        ] }
      },
      { id: 'old-b', title: 'Beta import', body: 'beta text', group: null, updated: 1000,
        images: [], strokes: [], pasted: [],
        canvas: { view: { x: 0, y: 0, z: 1 }, items: [
          { id: 'p2', type: 'page', x: 5, y: 5, w: 280, h: 160, noteId: 'old-a' }
        ] }
      }
    ]
  };
  const oldConfirm = window.confirm;
  window.confirm = () => true;
  try {
    const input = q('#openSaveInput');
    const file = new File([JSON.stringify(fixture)], 'canvas-save.json', { type: 'application/json' });
    const dt = new DataTransfer(); dt.items.add(file);
    input.files = dt.files;
    input.dispatchEvent(new Event('change', { bubbles: true }));
    await sleep(450);
  } finally { window.confirm = oldConfirm; }
  let checkId;
  const check = (name, fn) => {
    try { const d = fn(); out.push({ name, pass: d === true, detail: d === true ? '' : String(d) }); }
    catch (e) { out.push({ name, pass: false, detail: String(e && e.stack || e) }); }
  };
  const state = () => S.groupsState();
  let alpha = null, beta = null, alphaCanvas = null, betaCanvas = null;
  check('opening an exported save imports the canvas and fresh note ids', () => {
    const notes = state().notes;
    if (notes.length !== 2) return 'notes=' + notes.length;
    alpha = notes.find(x => x.title === 'Alpha import');
    beta = notes.find(x => x.title === 'Beta import');
    if (!alpha || !beta) return 'titles missing: ' + JSON.stringify(notes);
    if (alpha.id === 'old-a' || beta.id === 'old-b' || alpha.id === beta.id) return 'ids not fresh: ' + JSON.stringify(notes);
    if (S.activeNote().id !== alpha.id) return 'active=' + S.activeNote().title;
    alphaCanvas = S.boardState();
    if (alphaCanvas.items.length !== 3) return 'items=' + alphaCanvas.items.length;
    if (alphaCanvas.view.x !== 12 || alphaCanvas.view.y !== 34 || Math.abs(alphaCanvas.view.z - 1.25) > 1e-6) return 'view=' + JSON.stringify(alphaCanvas.view);
    if (alphaCanvas.items.some(i => i.id === 'bad')) return 'invalid item kept';
    if (!alphaCanvas.items.some(i => i.type === 'text' && i.text === '# Imported canvas')) return 'text missing';
    if (!alphaCanvas.items.some(i => i.type === 'database' && i.view === 'board' && i.rows.length === 1)) return 'db missing';
    if (alphaCanvas.strokes.length !== 1 || alphaCanvas.strokes[0].p.length !== 3 || alphaCanvas.strokes[0].c !== '#b3572f') return 'ink import=' + JSON.stringify(alphaCanvas.strokes);
    const ink = document.querySelector('#boardInk');
    if (!ink || ink.dataset.ink !== '1' || !ink.width || !ink.height) return 'ink not rendered after open save: ' + (ink && ink.dataset.ink);
    const ipix = ink.getContext('2d').getImageData(0, 0, ink.width, ink.height).data;
    let painted = false;
    for (let i = 3; i < ipix.length; i += 4) if (ipix[i]) { painted = true; break; }
    if (!painted) return 'imported ink canvas blank';
    const page = alphaCanvas.items.find(i => i.type === 'page');
    if (!page) return 'page missing';
    if (page.noteId !== beta.id) return 'page link not remapped: ' + page.noteId + ' expected ' + beta.id;
    const card = document.querySelector('.board-item[data-id="' + page.id + '"]');
    if (!card || card.querySelector('.board-page-title').textContent !== 'Beta import') return 'remapped card wrong';
    if (!document.querySelector('.board-item[data-id="db1"] .db-col')) return 'db board not rendered';
    if (S.currentMode() !== 'canvas') return 'mode lost after open save';
    return true;
  });
  check('imported connectors are sanitized, deduped and drawn', () => {
    if (!alphaCanvas) return 'alpha not imported';
    const links = alphaCanvas.links;
    if (!Array.isArray(links) || links.length !== 2) return 'links=' + JSON.stringify(links);
    const lk = links.find(l => l.from === 'p1' && l.to === 't1');
    const rev = links.find(l => l.from === 't1' && l.to === 'p1');
    if (!lk || lk.color !== 'sky' || lk.kind !== 'line') return 'forward link=' + JSON.stringify(lk);
    if (!rev || rev.color !== 'accent' || rev.kind !== 'arrow') return 'reverse defaults=' + JSON.stringify(rev);
    if (rev.id === lk.id) return 'duplicate link id not regenerated';
    if (links.some(l => l.from === l.to || l.from === 'missing' || l.to === 'missing')) return 'bad link survived';
    if (document.querySelectorAll('#boardEdges .board-link').length !== 2) return 'imported links not rendered';
    const g = document.querySelector('#boardEdges .board-link[data-link="' + lk.id + '"]');
    if (!g || g.querySelector('.link-head')) return 'line link rendering wrong';
    if (g.style.getPropertyValue('--link-color') !== '#4a89a8') return 'colour style=' + g.style.getPropertyValue('--link-color');
    return true;
  });
  check('opening another note keeps its own remapped page link working', () => {
    S.selectNote(beta.id);
    betaCanvas = S.boardState();
    if (betaCanvas.items.length !== 1) return 'beta items=' + betaCanvas.items.length;
    if (betaCanvas.strokes.length !== 0) return 'beta ink leaked=' + JSON.stringify(betaCanvas.strokes);
    if (!Array.isArray(betaCanvas.links) || betaCanvas.links.length !== 0) return 'beta links leaked=' + JSON.stringify(betaCanvas.links);
    if (document.querySelector('#boardInk').dataset.ink !== '0') return 'beta ink canvas not cleared';
    const p = betaCanvas.items[0];
    if (p.noteId !== alpha.id) return 'beta page link=' + p.noteId + ' expected ' + alpha.id;
    const card = document.querySelector('.board-item[data-id="' + p.id + '"]');
    if (!card || card.querySelector('.board-page-title').textContent !== 'Alpha import') return 'beta card wrong';
    card.querySelector('[data-page-open]').click();
    if (S.activeNote().id !== alpha.id) return 'jump after import failed';
    if (document.querySelector('#boardInk').dataset.ink !== '1') return 'alpha ink not restored after jump';
    return true;
  });
  return out;
})()'''
print("\n== open save remapping ==")
report(js(OPEN_SAVE))

# ---------------------------------------------------------------------------
# Stage 4: legacy notes without a canvas field
# ---------------------------------------------------------------------------
js("""(() => {
  localStorage.clear();
  const legacy = {
    id: 'legacy1', title: 'Legacy note', body: '# Old note\\nBody before canvas existed',
    group: null, strokes: [], images: [], pasted: [], folds: [],
    created: 100, updated: 100
  };
  localStorage.setItem('slate.notes.v1', JSON.stringify([legacy]));
  localStorage.setItem('slate.open.v1', 'legacy1');
  localStorage.setItem('slate.mode', 'canvas');
})()""")
goto_url(URL + "&legacy=1&t=%d" % int(time.time()))
wait_for_load()

LEGACY = r'''(() => {
  const S = window.__slate, q = (s) => document.querySelector(s);
  const out = [];
  const check = (name, fn) => {
    try { const d = fn(); out.push({ name, pass: d === true, detail: d === true ? '' : String(d) }); }
    catch (e) { out.push({ name, pass: false, detail: String(e && e.stack || e) }); }
  };
  let legacy = null;
  check('legacy note without canvas opens in canvas mode with an empty board', () => {
    legacy = S.activeNote();
    if (legacy.id !== 'legacy1') return 'active=' + legacy.id;
    if (S.currentMode() !== 'canvas') return 'mode=' + S.currentMode();
    const cv = S.boardState();
    if (!cv || cv.items.length !== 0) return 'canvas=' + JSON.stringify(cv);
    if (!Array.isArray(cv.strokes) || cv.strokes.length !== 0) return 'legacy strokes=' + JSON.stringify(cv.strokes);
    if (!Array.isArray(cv.links) || cv.links.length !== 0) return 'legacy links=' + JSON.stringify(cv.links);
    if (cv.view.x !== 0 || cv.view.y !== 0 || cv.view.z !== 1) return 'view=' + JSON.stringify(cv.view);
    if (q('#boardEmpty').hidden) return 'empty hint hidden';
    if (legacy.body.indexOf('Body before canvas existed') < 0) return 'body lost: ' + legacy.body;
    return true;
  });
  check('legacy note can add blocks and Fit on an empty board resets the view', () => {
    const it = S.addBoardItem('sticky', { text: 'first block', x: 300, y: 200 });
    if (!it) return 'no item';
    if (q('#boardEmpty').hidden !== true) return 'empty hint still visible';
    S.selectNote(legacy.id);
    legacy.canvas.items = [];
    S.fitBoard();
    const v = S.boardState().view;
    if (v.x !== 0 || v.y !== 0 || v.z !== 1) return 'empty fit=' + JSON.stringify(v);
    if (q('#boardEmpty').hidden) return 'empty hint not restored';
    return true;
  });
  check('legacy body still shows in Write mode', () => {
    q('#modeSeg [data-mode="write"]').click();
    if (S.currentMode() !== 'write') return 'mode=' + S.currentMode();
    if (q('#body').innerText.indexOf('Old note') < 0) return 'body not rendered: ' + q('#body').innerText;
    if (q('#body').innerText.indexOf('first block') >= 0) return 'canvas content leaked into editor';
    return true;
  });
  return out;
})()'''
print("\n== legacy notes ==")
report(js(LEGACY))

# ---------------------------------------------------------------------------
# Stage 5: share link round trip carries the canvas and remaps a self page link
# ---------------------------------------------------------------------------
goto_url(URL + "&shareprep=1&t=%d" % int(time.time()))
wait_for_load()
time.sleep(0.2)

PREP_SHARE = r'''(async () => {
  const S = window.__slate, q = (s) => document.querySelector(s);
  const png = 'iVBORw0KGgoAAAANSUhEUgAAAAIAAAACCAYAAABytg0kAAAAFElEQVR42mP8z8Dwn4GBgYGJAQoAHgQCAZ7f2kQAAAAASUVORK5CYII=';
  const bin = atob(png), bytes = new Uint8Array(bin.length);
  for (let i = 0; i < bin.length; i++) bytes[i] = bin.charCodeAt(i);
  const n = S.activeNote();
  q('#modeSeg [data-mode="canvas"]').click();
  /* give the note something of every key kind */
  S.renderEditor('body text for share');
  S.commitEditor();
  const textBlock = S.addBoardItem('text', { text: '# Shared canvas', x: 10, y: 20 }, { noEdit: true });
  const slideBlock = S.addBoardItem('slide', { title: 'Share slide', body: '- shared point', x: 300, y: 40 }, { noEdit: true });
  S.activeNote().canvas.strokes = [{ c: '#2b5d8a', w: 2.4, e: false, p: [[40, 40, 0.5], [260, 180, 0.5], [420, 90, 0.5]] }];
  S.renderBoard();
  await S.attachBoardImage(new File([bytes], 'tiny.png', { type: 'image/png' }), { cx: 500, cy: 300 });
  /* a page block that links back to this very note */
  const page = S.addBoardItem('page', { x: 120, y: 300 }, { noEdit: true });
  const card = document.querySelector('.board-item[data-id="' + page.id + '"] .board-page-card');
  const r = card.getBoundingClientRect();
  card.dispatchEvent(new PointerEvent('pointerdown', { bubbles: true, clientX: r.left + 5, clientY: r.top + 5, pointerId: 5, button: 0 }));
  document.getElementById('board').dispatchEvent(new PointerEvent('pointerup', { bubbles: true, clientX: r.left + 5, clientY: r.top + 5, pointerId: 5, button: 0 }));
  document.querySelector('#boardSelbar [data-selact="link"]').click();
  const pop = q('#pagePop');
  const selfBtn = Array.from(pop.querySelectorAll('.pop-item')).find(b => b.textContent.indexOf(n.title || 'Untitled') >= 0);
  if (!selfBtn) return 'self option missing';
  selfBtn.click();
  const sharedLink = S.addBoardLink(textBlock.id, slideBlock.id, { color: 'violet', kind: 'line' });
  if (!sharedLink) return 'shared link not created';
  const token = await S.packNote(S.activeNote());
  const oldId = S.activeNote().id;
  const canvas = S.boardState();
  return { ok: true, token, oldId, title: S.activeNote().title, body: S.activeNote().body, canvasItems: canvas.items.length, pageId: page.id, linkId: sharedLink.id, textId: textBlock.id, slideId: slideBlock.id };
})()'''
prep = js(PREP_SHARE)
if not (prep and prep.get("ok")):
    print("FAIL share prep -> " + str(prep))
    results.append({"name": "share prep", "pass": False, "detail": str(prep)})
    prep = None
else:
    results.append({"name": "share prep", "pass": True, "detail": ""})

if prep:
    js("localStorage.clear()")
    goto_url(URL + "&shared=%d#n=%s" % (int(time.time()), prep["token"]))
    wait_for_load()
    time.sleep(0.4)
    js("window.__prep = " + json.dumps(prep))

    SHARE_CHECK = r'''(() => {
      const S = window.__slate, q = (s) => document.querySelector(s);
      const prep = window.__prep, out = [];
      const check = (name, fn) => {
        try { const d = fn(); out.push({ name, pass: d === true, detail: d === true ? '' : String(d) }); }
        catch (e) { out.push({ name, pass: false, detail: String(e && e.stack || e) }); }
      };
      const n = (() => { document.querySelector('#modeSeg [data-mode="canvas"]').click(); return S.activeNote(); })();
      check('share link carries canvas blocks, title and body into a fresh workspace', () => {
        if (!/^(z|raw)\./.test(prep.token)) return 'token format=' + prep.token.slice(0, 6);
        if (n.id === prep.oldId) return 'shared note reused old id';
        if (n.title !== prep.title) return 'title=' + n.title;
        if (n.body !== prep.body) return 'body=' + n.body;
        const cv = S.boardState();
        if (!cv || cv.items.length !== prep.canvasItems) return 'items=' + (cv && cv.items.length);
        for (const t of ['text', 'slide', 'image', 'page']) {
          if (!cv.items.some(i => i.type === t)) return 'missing ' + t;
        }
        if (!document.querySelector('.board-item[data-type="slide"] .board-slide-title')) return 'slide not rendered';
        if (!Array.isArray(cv.strokes) || cv.strokes.length !== 1 || cv.strokes[0].p.length !== 3 || cv.strokes[0].c !== '#2b5d8a') return 'shared board ink lost=' + JSON.stringify(cv.strokes);
        const ink = document.querySelector('#boardInk');
        if (!ink || ink.dataset.ink !== '1') return 'shared board ink not rendered=' + (ink && ink.dataset.ink);
        const spix = ink.getContext('2d').getImageData(0, 0, ink.width, ink.height).data;
        let sinked = false;
        for (let i = 3; i < spix.length; i += 4) if (spix[i]) { sinked = true; break; }
        if (!sinked) return 'shared board ink blank';
        const img = document.querySelector('.board-item[data-type="image"] img');
        if (!img || !/^data:image\//.test(img.src)) return 'shared image missing';
        if (!q('#modeSeg [data-mode="canvas"]').classList.contains('on')) return 'not in canvas mode?';
        return true;
      });
      check('self-linked page block is remapped to the imported note', () => {
        const page = S.boardState().items.find(i => i.type === 'page');
        if (!page) return 'no page item';
        if (page.noteId !== n.id) return 'page noteId=' + page.noteId + ' expected ' + n.id;
        const card = document.querySelector('.board-item[data-id="' + page.id + '"]');
        if (!card || !card.querySelector('[data-page-open]')) return 'page card has no working link';
        return true;
      });
      check('share link carries connectors with colour, kind and rendering', () => {
        const links = S.boardState().links || [];
        if (links.length !== 1) return 'shared links=' + JSON.stringify(links);
        const link = links.find(l => l.id === prep.linkId);
        if (!link) return 'link id changed: ' + JSON.stringify(links);
        if (link.from !== prep.textId || link.to !== prep.slideId) return 'endpoints=' + JSON.stringify(link);
        if (link.color !== 'violet' || link.kind !== 'line') return 'style=' + JSON.stringify(link);
        const g = document.querySelector('#boardEdges .board-link[data-link="' + link.id + '"]');
        if (!g || !g.querySelector('.link-line')) return 'shared link not rendered';
        if (g.querySelector('.link-head')) return 'shared line drew an arrowhead';
        if (g.style.getPropertyValue('--link-color') !== '#8b70b5') return 'shared colour=' + g.style.getPropertyValue('--link-color');
        return true;
      });
      return out;
    })()'''
    print("\n== share link ==")
    report(js(SHARE_CHECK))

# ---------------------------------------------------------------------------
# Stage 6: split canvas mode survives a reload with both panes plus board
# ---------------------------------------------------------------------------
js("localStorage.setItem('slate.mode', 'split-canvas')")
goto_url(URL + "&splitreload=1&t=%d" % int(time.time()))
wait_for_load()
time.sleep(0.2)

SPLIT_RELOAD = r'''(() => {
  const S = window.__slate, q = (s) => document.querySelector(s);
  const out = [];
  const check = (name, fn) => {
    try { const d = fn(); out.push({ name, pass: d === true, detail: d === true ? '' : String(d) }); }
    catch (e) { out.push({ name, pass: false, detail: String(e && e.stack || e) }); }
  };
  check('split canvas mode restores both panes and renders the board after reload', () => {
    if (S.currentMode() !== 'split-canvas') return 'mode=' + S.currentMode();
    if (q('#app').getAttribute('data-mode') !== 'split-canvas') return 'app mode=' + q('#app').getAttribute('data-mode');
    if (!q('#modeSeg [data-mode="split-canvas"]').classList.contains('on')) return 'split canvas button not active';
    if (getComputedStyle(q('.board-pane')).display !== 'flex') return 'board hidden';
    if (getComputedStyle(q('.editor-pane')).display !== 'flex') return 'editor hidden';
    if (getComputedStyle(q('.canvas-pane')).display !== 'none') return 'draw pane visible';
    if (!q('#boardWorld .board-item')) return 'board not rendered after reload';
    if (!q('#body').innerText.trim()) return 'editor body not rendered after reload';
    const er = q('.editor-pane').getBoundingClientRect(), br = q('.board-pane').getBoundingClientRect();
    if (er.width < 100 || br.width < 100) return 'panes not sized: ' + er.width + '/' + br.width;
    if (er.right > br.left + 2) return 'panes not side by side: ' + er.right + ' vs ' + br.left;
    return true;
  });
  return out;
})()'''
print("\n== split canvas reload ==")
report(js(SPLIT_RELOAD))

passed = sum(1 for r in results if r["pass"])
total = len(results)
print("CANVAS %d/%d passed" % (passed, total))
