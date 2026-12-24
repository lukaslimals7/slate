"""Structured blocks suite: emoji in headings, image insert, hint, quote,
embed URL and editable tables.

Run with:
    exec(open('/home/lukas/Desktop/apps/slate/tests/blocks_suite.py').read())
"""
import base64
import json
import sys
import time
import zipfile
from pathlib import Path

sys.path.insert(0, "/home/lukas/Desktop/apps/slate/tests")
from slate_test import build_harness

OUT = Path("/home/lukas/.hermes/cache/scratch/slate-blocks")
OUT.mkdir(parents=True, exist_ok=True)

build_harness()
cdp("Network.setCacheDisabled", cacheDisabled=True)
new_tab("http://127.0.0.1:18769/tests/harness/index.html?v=blk%d" % int(time.time()))
wait_for_load()
js("localStorage.clear()")
goto_url("http://127.0.0.1:18769/tests/harness/index.html?v=blkf%d" % int(time.time()))
wait_for_load()

SUITE = r'''(() => {
  const S = window.__slate, be = document.getElementById('body'), out = [];
  const check = (name, fn) => { try { const d = fn(); out.push({name, pass: d === true, detail: d === true ? '' : String(d)}); }
    catch (e) { out.push({name, pass:false, detail:String(e)}); } };
  const blocks = () => Array.from(be.children).map(e => ({t: e.dataset.t || 'p', text: e.textContent, html: e.innerHTML}));
  const put = (src) => { S.renderEditor(src); S.commitEditor(); };
  const caretAt = (el) => {
    be.focus();
    const r = document.createRange(); r.selectNodeContents(el); r.collapse(false);
    const s = getSelection(); s.removeAllRanges(); s.addRange(r);
  };
  const key = (k, mods) => be.dispatchEvent(new KeyboardEvent('keydown', Object.assign({key:k, bubbles:true, cancelable:true}, mods||{})));
  const pe = (type, target, x, y, id) => target.dispatchEvent(new PointerEvent(type, Object.assign({
    bubbles:true, cancelable:true, clientX:x, clientY:y, pointerId:id || 9, button:0, pointerType:'mouse'
  })));
  const hoverBlock = (el) => {
    const r = el.getBoundingClientRect();
    pe('pointermove', el, r.left + 12, r.top + Math.min(10, r.height / 2));
    return document.getElementById('blockGrip');
  };

  check('stored quote renders and round-trips', () => {
    put('intro\n> be kind\noutro');
    const b = blocks();
    if (b[1].t !== 'quote') return JSON.stringify(b);
    if (S.serializeEditor() !== 'intro\n> be kind\noutro') return S.serializeEditor();
    return true;
  });

  check('typing > then space turns a line into a quote', () => {
    put(''); const b = be.firstElementChild;
    b.textContent = '> quoted as I type'; caretAt(b);
    be.dispatchEvent(new InputEvent('input', {bubbles:true, inputType:'insertText'}));
    if (b.dataset.t !== 'quote') return 'type=' + b.dataset.t;
    if (b.textContent !== 'quoted as I type') return 'text=' + b.textContent;
    return true;
  });

  check('hint renders as a callout and round-trips', () => {
    put('intro\n!!! drink water\noutro');
    const b = blocks();
    if (b[1].t !== 'hint') return JSON.stringify(b);
    if (S.serializeEditor() !== 'intro\n!!! drink water\noutro') return S.serializeEditor();
    return true;
  });

  check('typing !!! then space turns a line into a hint', () => {
    put(''); const b = be.firstElementChild;
    b.textContent = '!!! stay hydrated'; caretAt(b);
    be.dispatchEvent(new InputEvent('input', {bubbles:true, inputType:'insertText'}));
    if (b.dataset.t !== 'hint') return 'type=' + b.dataset.t;
    return true;
  });

  check('a normal URL embeds as a link card', () => {
    put('intro\n@[embed](https://example.com/path)\noutro');
    const card = be.querySelector('[data-t="embed"] .embed-card');
    if (!card) return 'no card';
    if (!card.textContent.includes('example.com')) return card.textContent;
    if (S.serializeEditor() !== 'intro\n@[embed](https://example.com/path)\noutro') return S.serializeEditor();
    return true;
  });

  check('a YouTube URL shows a thumbnail and a player control', () => {
    put('intro\n@[embed](https://www.youtube.com/watch?t=12&v=SlateTest01)');
    const preview = be.querySelector('[data-t="embed"] .video-preview');
    if (!preview) return 'missing preview';
    if (!preview.querySelector('img').src.endsWith('/SlateTest01/hqdefault.jpg')) return 'wrong thumbnail';
    if (!be.querySelector('.youtube-icon') || !be.querySelector('.embed-go')) return 'missing branded card or source link';
    return true;
  });

  check('table round-trips with its rows and columns', () => {
    put('intro\n:::table\n| Name | Age |\n| Mira | 1 |\n:::\noutro');
    const cells = Array.from(be.querySelectorAll('table th, table td')).map(c => c.textContent);
    if (cells.join('|') !== 'Name|Age|Mira|1') return cells.join('|');
    if (S.serializeEditor() !== 'intro\n:::table\n| Name | Age |\n| Mira | 1 |\n:::\noutro') return S.serializeEditor();
    return true;
  });

  check('table cells escape a pipe so the grid survives', () => {
    put('intro\n:::table\n| a | b |\n| c \\| d | e |\n:::');
    const cells = Array.from(be.querySelectorAll('table td')).map(c => c.textContent);
    if (cells[0] !== 'c | d') return cells.join('|');
    if (!S.serializeEditor().includes('c \\| d')) return S.serializeEditor();
    return true;
  });

  check('+ Row / + Col buttons grow the table', () => {
    put('intro\n:::table\n| H1 | H2 |\n| a | b |\n:::');
    const table = be.querySelector('table');
    table.rows[1].cells[0].focus();
    const click = (act) => be.querySelector('[data-tbl="' + act + '"]').click();
    click('row');
    click('col');
    if (table.rows.length !== 3) return 'rows=' + table.rows.length;
    if (table.rows[0].children.length !== 3) return 'cols=' + table.rows[0].children.length;
    return true;
  });

  check('typing in a cell reaches the saved body', () => {
    put('intro\n:::table\n| H1 | H2 |\n| a | b |\n:::');
    const cell = be.querySelector('table td');
    cell.focus();
    cell.textContent = 'edited';
    be.dispatchEvent(new InputEvent('input', {bubbles:true, inputType:'insertText'}));
    S.commitEditor();
    if (!S.serializeEditor().includes('| edited | b |')) return S.serializeEditor();
    return true;
  });

  check('Tab moves to the next cell and adds a row at the end', () => {
    put('intro\n:::table\n| H1 | H2 |\n| a | b |\n:::');
    const cells = Array.from(be.querySelectorAll('table th, table td'));
    const last = cells[cells.length - 1];
    last.focus();
    const r = document.createRange(); r.selectNodeContents(last); r.collapse(false);
    getSelection().removeAllRanges(); getSelection().addRange(r);
    last.dispatchEvent(new KeyboardEvent('keydown', {key:'Tab', bubbles:true, cancelable:true}));
    const table = be.querySelector('table');
    if (table.rows.length !== 3) return 'rows=' + table.rows.length;
    const sel = getSelection();
    let n = sel.anchorNode; if (n && n.nodeType === 3) n = n.parentNode;
    const now = n && n.closest ? n.closest('td,th') : null;
    if (now !== table.rows[2].cells[0]) return 'selection=' + (now && now.tagName);
    return true;
  });

  check('the insert menu adds a quote block with a paragraph after it', () => {
    put('start'); S.flushEditorHistory();
    caretAt(be.lastElementChild);
    S.insertStructured('quote');
    const b = blocks();
    if (b[b.length - 2].t !== 'quote' || b[b.length - 1].t !== 'p') return JSON.stringify(b.map(x => x.t));
    S.getEditorHistory();
    return true;
  });

  check('inserting a table can be undone in one step', () => {
    put('start'); S.flushEditorHistory();
    caretAt(be.lastElementChild);
    S.insertStructured('table');
    if (!be.querySelector('table')) return 'no table after insert';
    S.flushEditorHistory();
    const before = S.getEditorHistory().undo;
    if (!before) return 'no history entry';
    S.undoEditorPaste();
    if (be.querySelector('table')) return 'table still there after undo';
    return true;
  });

  check('an emoji lands inside the heading, not next to it', () => {
    put('# Weekly plan');
    const h = Array.from(be.children).find(e => e.dataset.t === 'h1');
    caretAt(h);
    S.insertEmoji('🚀');
    if (h.textContent !== 'Weekly plan🚀') return 'heading=' + h.textContent;
    if (S.serializeEditor().indexOf('# Weekly plan🚀') < 0) return S.serializeEditor();
    return true;
  });

  check('emoji picker inserts into a plain paragraph too', () => {
    put('status');
    caretAt(be.firstElementChild);
    S.insertEmoji('✅');
    if (be.firstElementChild.textContent !== 'status✅') return be.firstElementChild.textContent;
    return true;
  });

  check('exports keep quote, hint, table and embed', () => {
    const src = 'Intro\n# Plan 🚀\n> stay kind\n!!! drink water\n@[embed](https://vimeo.com/12345)\n:::table\n| Name | Age |\n| Mira | 1 |\n:::\nOutro';
    const note = {id:'n1', title:'Doc', body:src};
    const doc = S.noteDoc(note);
    const types = doc.blocks.map(b => b.type);
    for (const t of ['quote','hint','embed','table']) if (types.indexOf(t) < 0) return 'types=' + types;
    const md = S.docMarkdown(doc, note);
    for (const bit of ['> stay kind', '!!! drink water', '@[embed](https://vimeo.com/12345)', '| Name | Age |', '| Mira | 1 |'])
      if (!md.includes(bit)) return 'md=' + md;
    const html = S.buildHtml(doc, note);
    for (const bit of ['<blockquote>', 'class="hint"', 'player.vimeo.com', '<table class="nt">', '<th>Name</th>'])
      if (!html.includes(bit)) return 'html missing ' + bit;
    const plain = S.docPlain(doc);
    if (!plain.includes('💡 drink water') || !plain.includes('Mira | 1')) return 'txt=' + plain;
    return true;
  });

  check('dragging a block grip rearranges blocks and undo/redo in one step', () => {
    put('Alpha\nBeta\nGamma'); S.flushEditorHistory();
    const first = be.firstElementChild, last = be.lastElementChild;
    const grip = hoverBlock(first);
    if (!grip || !grip.classList.contains('show') || grip.hidden) return 'grip not shown';
    if (!/^Move block: Alpha/.test(grip.getAttribute('aria-label') || '')) return 'grip label=' + grip.getAttribute('aria-label');
    if (be.querySelector('.block-grip')) return 'grip must live outside the editable body';
    const gr = grip.getBoundingClientRect(), lr = last.getBoundingClientRect();
    pe('pointerdown', grip, gr.left + 5, gr.top + 5);
    if (!first.classList.contains('block-drag-source')) return 'drag did not start';
    const line = document.getElementById('blockDropLine');
    if (!line || !line.classList.contains('show')) return 'drop indicator missing';
    const afterY = lr.bottom + 8;
    window.dispatchEvent(new PointerEvent('pointermove', {bubbles:true, cancelable:true, clientX:lr.left + 20, clientY:afterY, pointerId:9, button:0}));
    window.dispatchEvent(new PointerEvent('pointerup', {bubbles:true, cancelable:true, clientX:lr.left + 20, clientY:afterY, pointerId:9, button:0}));
    if (first.classList.contains('block-drag-source')) return 'drag class stuck';
    if (line.classList.contains('show')) return 'drop indicator stuck';
    if (grip.classList.contains('show')) return 'grip stuck after drop';
    if (S.serializeEditor() !== 'Beta\nGamma\nAlpha') return 'order=' + S.serializeEditor();
    if (S.activeNote().body !== 'Beta\nGamma\nAlpha') return 'saved body=' + S.activeNote().body;
    if (!S.undoEditorPaste()) return 'move did not create an undo step';
    if (S.serializeEditor() !== 'Alpha\nBeta\nGamma') return 'undo order=' + S.serializeEditor();
    if (S.undoEditorPaste()) return 'one drag produced multiple undo steps';
    S.redoEditorPaste();
    if (S.serializeEditor() !== 'Beta\nGamma\nAlpha') return 'redo order=' + S.serializeEditor();
    S.undoEditorPaste();
    return true;
  });

  check('dragging moves rich and structured blocks and keeps a paragraph on top', () => {
    put('Intro\n# Heading\n:::table\n| H |\n| v |\n:::\nOutro'); S.flushEditorHistory();
    const heading = be.querySelector('[data-t="h1"]');
    const last = be.lastElementChild;
    let grip = hoverBlock(heading);
    const gr = grip.getBoundingClientRect(), lr = last.getBoundingClientRect();
    pe('pointerdown', grip, gr.left + 5, gr.top + 5);
    const dropY = lr.bottom + 8;
    window.dispatchEvent(new PointerEvent('pointermove', {bubbles:true, cancelable:true, clientX:lr.left + 20, clientY:dropY, pointerId:9, button:0}));
    window.dispatchEvent(new PointerEvent('pointerup', {bubbles:true, cancelable:true, clientX:lr.left + 20, clientY:dropY, pointerId:9, button:0}));
    const want = 'Intro\n:::table\n| H |\n| v |\n:::\nOutro\n# Heading';
    if (S.serializeEditor() !== want) return 'rich move=' + S.serializeEditor();
    const table = be.querySelector('[data-t="table"]');
    if (!table || !table.querySelector('table') || table.querySelectorAll('th,td').length !== 2) return 'table broken after move';
    /* keyboard reorder keeps the caret in the moved block */
    if (!S.moveEditorBlock(table, 1)) return 'keyboard table move failed';
    const want2 = 'Intro\nOutro\n:::table\n| H |\n| v |\n:::\n# Heading';
    if (S.serializeEditor() !== want2) return 'table move=' + S.serializeEditor();
    if (S.activeNote().body !== want2) return 'saved table move=' + S.activeNote().body;
    /* moving a rich block to the very top inserts the leading paragraph */
    put('Intro\n# Heading'); S.flushEditorHistory();
    const title = be.querySelector('[data-t="h1"]'), intro = be.firstElementChild;
    grip = hoverBlock(title);
    const gr2 = grip.getBoundingClientRect(), ir = intro.getBoundingClientRect();
    pe('pointerdown', grip, gr2.left + 5, gr2.top + 5);
    const topY = ir.top + 2;
    window.dispatchEvent(new PointerEvent('pointermove', {bubbles:true, cancelable:true, clientX:ir.left + 20, clientY:topY, pointerId:9, button:0}));
    window.dispatchEvent(new PointerEvent('pointerup', {bubbles:true, cancelable:true, clientX:ir.left + 20, clientY:topY, pointerId:9, button:0}));
    if (S.serializeEditor() !== '\n# Heading\nIntro') return 'leading paragraph=' + JSON.stringify(S.serializeEditor());
    if (be.firstElementChild.textContent !== '' || be.firstElementChild.dataset.t) return 'leading block not an empty paragraph';
    if (be.children[1] !== title) return 'heading not after leading paragraph';
    return true;
  });

  check('Alt+Arrow reorders the caret block and keeps the caret offset', () => {
    put('One\n## Two\nThree'); S.flushEditorHistory();
    const h2 = be.querySelector('[data-t="h2"]');
    be.focus(); S.setCaretOffset(h2, 3);
    const ev = new KeyboardEvent('keydown', {key:'ArrowDown', altKey:true, bubbles:true, cancelable:true});
    h2.dispatchEvent(ev);
    if (!ev.defaultPrevented) return 'Alt+ArrowDown not handled';
    if (S.serializeEditor() !== 'One\nThree\n## Two') return 'order=' + S.serializeEditor();
    if (S.blockOfCaret() !== h2) return 'caret left moved block';
    if (S.caretOffset(h2) !== 3) return 'caret offset=' + S.caretOffset(h2);
    const up = new KeyboardEvent('keydown', {key:'ArrowUp', altKey:true, bubbles:true, cancelable:true});
    h2.dispatchEvent(up);
    if (!up.defaultPrevented) return 'Alt+ArrowUp not handled';
    if (S.serializeEditor() !== 'One\n## Two\nThree') return 'up order=' + S.serializeEditor();
    /* at the edge the block stays put */
    const top = be.firstElementChild;
    be.focus(); S.setCaretOffset(top, 1);
    top.dispatchEvent(new KeyboardEvent('keydown', {key:'ArrowUp', altKey:true, bubbles:true, cancelable:true}));
    if (S.serializeEditor() !== 'One\n## Two\nThree') return 'edge move changed order';
    if (S.caretOffset(top) !== 1) return 'edge move moved caret';
    return true;
  });

  check('block grip is not part of the serialized note or exports', () => {
    put('Plain\nBody'); S.flushEditorHistory();
    const grip = hoverBlock(be.firstElementChild);
    if (!grip || be.contains(grip)) return 'grip inside body';
    if (be.textContent.indexOf('⠿') !== -1) return 'grip glyph leaked into text';
    const plain = S.docPlain(S.noteDoc({id:'n1', title:'T', body:S.activeNote().body}));
    if (!plain.includes('Plain\nBody')) return 'plain text missing body: ' + JSON.stringify(plain);
    if (plain.includes('⠿')) return 'grip glyph leaked into plain text';
    if (S.serializeEditor() !== 'Plain\nBody') return 'serialized=' + S.serializeEditor();
    return true;
  });

  return out;
})()'''
results = js(SUITE)
for r in results:
    print(("PASS " if r["pass"] else "FAIL ") + r["name"] + (("  -> " + r["detail"][:420]) if not r["pass"] else ""))
print("BLOCKS %d/%d passed" % (sum(1 for r in results if r["pass"]), len(results)))

# --- image insert (async) ---
js(r'''window.__imgDone = false; window.__imgErr = null; (async () => {
  try {
    const S = window.__slate, be = document.getElementById('body');
    S.renderEditor('before image'); S.commitEditor();
    const h = be.firstElementChild;
    const r = document.createRange(); r.selectNodeContents(h); r.collapse(false);
    getSelection().removeAllRanges(); getSelection().addRange(r);
    const c = document.createElement('canvas'); c.width = 60; c.height = 40;
    const x = c.getContext('2d'); x.fillStyle = '#b3572f'; x.fillRect(0, 0, 60, 40);
    const blob = await new Promise(res => c.toBlob(res, 'image/png'));
    const file = new File([blob], 'dot.png', {type: 'image/png'});
    await S.attachToNote(file);
    window.__imgDone = true;
  } catch (e) { window.__imgErr = String(e); }
})()''')
for _ in range(40):
    if js("window.__imgDone || window.__imgErr"):
        break
    time.sleep(0.25)
img = js(r'''(() => {
  const S = window.__slate, be = document.getElementById('body');
  const im = be.querySelector('img[data-img]');
  const n = S.activeNote();
  return { done: window.__imgDone, err: window.__imgErr,
           hasImg: !!im, token: n.body.indexOf('slateimg:') >= 0,
           stored: (n.images || []).length };
})()''')
ok = img["done"] and img["hasImg"] and img["token"] and img["stored"] >= 1
print(("PASS " if ok else "FAIL ") + "chosen image file inserts into the note" + ("" if ok else "  -> " + json.dumps(img)))

# --- PDF and DOCX bytes ---
NOTE = {"id": "n1", "title": "Structured", "body":
        "Intro\n# Plan 🚀\n> stay kind\n!!! drink water\n@[embed](https://vimeo.com/12345)\n"
        ":::table\n| Name | Age |\n| Mira | 1 |\n:::\nOutro"}
pdf_b64 = js("""(() => {
  const S = window.__slate; const note = %s; const doc = S.noteDoc(note);
  const bytes = S.buildPdf(doc, []);
  let bin = ''; for (let i = 0; i < bytes.length; i++) bin += String.fromCharCode(bytes[i]);
  return btoa(bin);
})()""" % json.dumps(NOTE))
pdf_path = OUT / "structured.pdf"
pdf_path.write_bytes(base64.b64decode(pdf_b64))
docx_b64 = js("""(() => {
  const S = window.__slate; const note = %s; const doc = S.noteDoc(note);
  const bytes = S.buildDocx(doc, []);
  let bin = ''; for (let i = 0; i < bytes.length; i++) bin += String.fromCharCode(bytes[i]);
  return btoa(bin);
})()""" % json.dumps(NOTE))
docx_path = OUT / "structured.docx"
docx_path.write_bytes(base64.b64decode(docx_b64))

try:
    import subprocess
    txt = subprocess.run(["pdftotext", str(pdf_path), "-"], capture_output=True, text=True, timeout=30).stdout
    for bit in ["stay kind", "drink water", "Mira", "vimeo.com/12345"]:
        print(("PASS " if bit in txt else "FAIL ") + "pdf carries " + bit)
    print("PDF-TEXT %d chars" % len(txt))
except Exception as e:
    print("FAIL pdf text -> %s" % e)

try:
    with zipfile.ZipFile(docx_path) as zf:
        bad = zf.testzip()
        xml = zf.read("word/document.xml").decode("utf-8")
    print(("PASS " if bad is None else "FAIL ") + "docx zip is valid")
    print(("PASS " if "<w:tbl>" in xml else "FAIL ") + "docx has a real table")
    print(("PASS " if "F7EFE6" in xml else "FAIL ") + "docx hint carries shading")
    print(("PASS " if "Mira" in xml else "FAIL ") + "docx carries cell text")
    print(("PASS " if "vimeo.com/12345" in xml else "FAIL ") + "docx carries the embed link")
except Exception as e:
    print("FAIL docx -> %s" % e)

print("PDF", pdf_path, pdf_path.stat().st_size, "bytes")
print("DOCX", docx_path, docx_path.stat().st_size, "bytes")
