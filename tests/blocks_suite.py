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

  check('a YouTube URL embeds as a player', () => {
    put('intro\n@[embed](https://www.youtube.com/watch?v=dQw4w9WgXcQ)');
    const iframe = be.querySelector('[data-t="embed"] iframe');
    if (!iframe) return 'no iframe';
    if (iframe.getAttribute('src') !== 'https://www.youtube.com/embed/dQw4w9WgXcQ') return iframe.getAttribute('src');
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
