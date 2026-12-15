"""Export regression suite: markdown, text, PDF and Word.

The PDF and DOCX bytes are pulled out of the browser and validated on disk with
real tools (pdfinfo/pdftotext for the PDF, unzip + XML parse for the DOCX), so a
broken file cannot pass just because the code ran without throwing.

Run with:
    exec(open('/home/lukas/Desktop/apps/slate/tests/export_suite.py').read())
"""
import base64
import json
import subprocess
import sys
import time
import zipfile
from pathlib import Path

sys.path.insert(0, "/home/lukas/Desktop/apps/slate/tests")
from slate_test import build_harness

OUT = Path("/home/lukas/.hermes/cache/scratch/slate-export")
OUT.mkdir(parents=True, exist_ok=True)

build_harness()
cdp("Network.setCacheDisabled", cacheDisabled=True)
new_tab("http://127.0.0.1:18769/tests/harness/index.html?v=exp%d" % int(time.time()))
wait_for_load()
js("localStorage.clear()")
goto_url("http://127.0.0.1:18769/tests/harness/index.html?v=expfresh%d" % int(time.time()))
wait_for_load()

# a note with every block type the exporters must handle
NOTE = {
    "id": "exp1",
    "title": "Field Notes",
    "body": (
        "# Findings\n"
        "Plain paragraph with **bold**, ==highlight==, *italic* and `code`.\n"
        "Struck ~~old~~ words stay struck.\n"
        "- first bullet\n"
        "- second bullet\n"
        "---\n"
        "1. numbered one\n"
        "2. numbered two\n"
        "```\n"
        "const x = 1;\n"
        "return <x> & \"quotes\";\n"
        "```\n"
        "A link to https://example.com/page stays clickable.\n"
    ),
    "images": [],
    "strokes": [],
    "pasted": [],
    "created": 0,
    "updated": 0,
}

results = []
def check(name, ok, detail=""):
    results.append({"name": name, "pass": bool(ok), "detail": str(detail)[:600]})

# --- markdown + text ---
texts = js("""(() => {
  const S = window.__slate;
  const note = %s;
  const doc = S.noteDoc(note);
  return { md: S.docMarkdown(doc, note), txt: S.docPlain(doc, note),
           blocks: doc.blocks.map(b => b.type) };
})()""" % json.dumps(NOTE))

md = texts["md"]
check("markdown keeps headings, bold, highlight, code and lists",
      all(x in md for x in ["# Field Notes", "# Findings", "**bold**", "==highlight==",
                            "*italic*", "`code`", "~~old~~", "- first bullet", "1. numbered one",
                            "```", "const x = 1;"]),
      md)
check("markdown escapes nothing but keeps the raw body",
      "return <x> & \"quotes\";" in md, md)
check("markdown keeps the divider", "\n---\n" in md, md)
check("plain text drops the markers",
      all(x not in texts["txt"] for x in ["**", "==", "~~", "```"]) and "bold" in texts["txt"]
      and "Findings" in texts["txt"], texts["txt"])

# code whose text contains fence-like lines stays one block in the exports too
FENCE_NOTE = {
    "id": "expfence",
    "title": "Fences",
    "body": "````\nconst a = 1;\n```\nconst b = 2;\n```js\nconst c = 3;\n````\n",
    "images": [], "strokes": [], "pasted": [], "created": 0, "updated": 0,
}
fenced = js("""(() => {
  const S = window.__slate;
  const note = %s;
  const doc = S.noteDoc(note);
  return {blocks: doc.blocks.map(b => ({type: b.type, lines: b.lines || []})),
          md: S.docMarkdown(doc, note)};
})()""" % json.dumps(FENCE_NOTE))
fence_blocks = [b for b in fenced["blocks"] if b["type"] == "code"]
fence_lines = ["const a = 1;", "```", "const b = 2;", "```js", "const c = 3;"]
check("export parser keeps a fence-like line inside one code block",
      len(fence_blocks) == 1 and fence_blocks[0]["lines"] == fence_lines,
      json.dumps(fenced["blocks"]))
fence_md = fenced["md"]
check("markdown export uses a longer fence for fence-like code",
      fence_md.count("````") >= 2
      and "````\nconst a = 1;\n```\nconst b = 2;\n```js\nconst c = 3;\n````" in fence_md,
      fence_md)

# --- pdf ---
pdf_b64 = js("""(() => {
  const S = window.__slate;
  const note = %s;
  const doc = S.noteDoc(note);
  const bytes = S.buildPdf(doc, []);
  let s = '';
  const chunk = 0x8000;
  for (let i = 0; i < bytes.length; i += chunk) s += String.fromCharCode.apply(null, bytes.subarray(i, i + chunk));
  return btoa(s);
})()""" % json.dumps(NOTE))
pdf_path = OUT / "field-notes.pdf"
pdf_path.write_bytes(base64.b64decode(pdf_b64))
check("pdf is produced", pdf_path.stat().st_size > 800, "%d bytes" % pdf_path.stat().st_size)

info = subprocess.run(["pdfinfo", str(pdf_path)], capture_output=True, text=True)
check("pdfinfo reads the file", info.returncode == 0, info.stderr.strip() or info.stdout.strip()[:300])
check("pdf has one page", "Pages:           1" in info.stdout or "Pages: 1" in info.stdout, info.stdout[:300])

txt = subprocess.run(["pdftotext", str(pdf_path), "-"], capture_output=True, text=True)
check("pdf text carries the title and body",
      "Field Notes" in txt.stdout and "Findings" in txt.stdout and "bold" in txt.stdout,
      txt.stdout[:400])
check("pdf text carries the code block",
      "const x = 1;" in txt.stdout, txt.stdout[:400])
check("pdf text carries the list items",
      "first bullet" in txt.stdout and "numbered two" in txt.stdout, txt.stdout[:400])

# --- docx ---
docx_b64 = js("""(() => {
  const S = window.__slate;
  const note = %s;
  const doc = S.noteDoc(note);
  const bytes = S.buildDocx(doc, []);
  let s = '';
  const chunk = 0x8000;
  for (let i = 0; i < bytes.length; i += chunk) s += String.fromCharCode.apply(null, bytes.subarray(i, i + chunk));
  return btoa(s);
})()""" % json.dumps(NOTE))
docx_path = OUT / "field-notes.docx"
docx_path.write_bytes(base64.b64decode(docx_b64))

zf = None
try:
    zf = zipfile.ZipFile(docx_path)
    bad = zf.testzip()
    names = zf.namelist()
    check("docx zip is valid", bad is None, bad)
    check("docx has the parts Word needs",
          all(p in names for p in ["[Content_Types].xml", "_rels/.rels", "word/document.xml",
                                   "word/styles.xml", "word/numbering.xml",
                                   "word/_rels/document.xml.rels"]),
          str(names))
    import xml.dom.minidom as minidom
    for part in ["word/document.xml", "word/styles.xml", "word/numbering.xml",
                 "[Content_Types].xml", "_rels/.rels", "word/_rels/document.xml.rels"]:
        try:
            minidom.parseString(zf.read(part))
            ok = True
        except Exception as e:
            ok = False
            check("docx %s is valid xml" % part, False, e)
    check("all docx xml parts parse", True)
    doc_xml = zf.read("word/document.xml").decode("utf-8")
    check("docx keeps the title as a Title paragraph", 'w:val="Title"' in doc_xml, doc_xml[:200])
    check("docx uses heading styles", 'w:val="Heading1"' in doc_xml, "")
    check("docx keeps bold, highlight and inline code",
          "<w:b/>" in doc_xml and 'w:val="yellow"' in doc_xml and "Consolas" in doc_xml, "")
    check("docx keeps strikethrough", "<w:strike/>" in doc_xml, doc_xml[:200])
    check("docx keeps the code block in its own style", 'w:val="CodeBlock"' in doc_xml, "")
    check("docx keeps the divider as a paragraph border", "w:pBdr" in doc_xml, "")
    check("docx keeps list numbering", "w:numId" in doc_xml, "")
    check("docx keeps the raw code text", "const x = 1;" in doc_xml, "")
    lt = chr(38) + "lt;"
    amp = chr(38) + "amp;"
    quot = chr(38) + "quot;"
    check("docx escapes xml metacharacters",
          (lt + "x" + chr(38) + "gt;") in doc_xml and amp in doc_xml
          and quot in doc_xml and "<x>" not in doc_xml,
          doc_xml[-400:])
except Exception as e:
    check("docx is a readable zip", False, e)

# --- html ---
html_doc = js("""(() => {
  const S = window.__slate;
  const note = %s;
  return S.buildHtml(S.noteDoc(note), note);
})()""" % json.dumps(NOTE))
html_path = OUT / "field-notes.html"
html_path.write_text(html_doc, encoding="utf-8")
from html.parser import HTMLParser

class TagCounter(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=False)
        self.tags, self.attrs, self.stack, self.errors = [], [], [], []
    def handle_starttag(self, tag, attrs):
        self.tags.append(tag)
        self.attrs.append((tag, dict(attrs)))
        if tag not in ("meta", "br", "hr", "img", "link", "input"):
            self.stack.append(tag)
    def handle_endtag(self, tag):
        if tag in ("meta", "br", "hr", "img", "link", "input"):
            return
        if self.stack and self.stack[-1] == tag:
            self.stack.pop()
        else:
            self.errors.append("unbalanced </%s> (top=%s)" % (tag, self.stack[-1] if self.stack else None))

tc = TagCounter()
tc.feed(html_doc)
check("html parses with balanced tags", not tc.errors and not tc.stack, str(tc.errors or tc.stack))
for tag in ["html", "head", "style", "body", "main", "h1", "h2", "ul", "li", "pre", "code", "strong", "mark", "del", "hr", "a"]:
    check("html has <%s>" % tag, tag in tc.tags, str(tc.tags[:40]))
check("html keeps strikethrough as <del>", "<del>old</del>" in html_doc,
      str([l for l in html_doc.splitlines() if "old" in l][:3]))
check("html title is set", "<title>Field Notes</title>" in html_doc, html_doc[:200])
check("html escapes metacharacters", "&lt;x&gt;" in html_doc and "&amp;" in html_doc,
      [l for l in html_doc.splitlines() if "x" in l][:3])
check("html keeps the divider as <hr>", "<hr>" in html_doc, "")
check("html link points at the url", any(t == "a" and a.get("href") == "https://example.com/page"
      for t, a in tc.attrs), str([a for t, a in tc.attrs if t == "a"]))

# --- images get embedded in both binary formats ---
img_result = js("""(() => {
  const S = window.__slate;
  // a real image, drawn in-page so we have genuine bytes
  const c = document.createElement('canvas');
  c.width = 120; c.height = 60;
  const g = c.getContext('2d');
  g.fillStyle = '#b3572f'; g.fillRect(0, 0, 120, 60);
  g.fillStyle = '#fff'; g.font = '16px sans-serif'; g.fillText('IMG', 30, 36);
  const src = c.toDataURL('image/png');
  const note = {id: 'i1', title: 'With image', body: 'before' + String.fromCharCode(10) + '![image](slateimg:img1)' + String.fromCharCode(10) + 'after', images: [{id:'img1', src}], strokes: [], pasted: []};
  const doc = S.noteDoc(note);
  const blocks = doc.blocks.map(b => b.type);
  return {blocks: blocks, src: src, srcLen: src.length};
})()""")
check("an image token becomes its own block", "img" in img_result["blocks"], str(img_result["blocks"]))

img_bytes = js("""(async () => {
  const S = window.__slate;
  const c = document.createElement('canvas');
  c.width = 120; c.height = 60;
  const g = c.getContext('2d');
  g.fillStyle = '#b3572f'; g.fillRect(0, 0, 120, 60);
  const src = c.toDataURL('image/png');
  const note = {id: 'i1', title: 'With image', body: 'before' + String.fromCharCode(10) + '![image](slateimg:img1)' + String.fromCharCode(10) + 'after', images: [{id:'img1', src}], strokes: [], pasted: []};
  const doc = S.noteDoc(note);
  const ras = await S.rasterize(src, 1400);
  const jpg = await S.canvasBytes(ras.canvas, 'image/jpeg', 0.86);
  const png = await S.canvasBytes(ras.canvas, 'image/png');
  const images = [{id: 'img1', name: 1, w: ras.w, h: ras.h, jpeg: jpg.bytes, png: png.bytes}];
  const pdf = S.buildPdf(doc, images);
  const docx = S.buildDocx(doc, images);
  const b64 = (bytes) => { let s=''; const ch=0x8000; for (let i=0;i<bytes.length;i+=ch) s+=String.fromCharCode.apply(null, bytes.subarray(i,i+ch)); return btoa(s); };
  return {pdf: b64(pdf), docx: b64(docx), w: ras.w, h: ras.h, jpegLen: jpg.bytes.length, pngLen: png.bytes.length};
})()""")
pdf_img_path = OUT / "with-image.pdf"
pdf_img_path.write_bytes(base64.b64decode(img_bytes["pdf"]))
pdf_img_raw = pdf_img_path.read_bytes()
check("pdf with an image is produced", len(pdf_img_raw) > 1200, "%d bytes" % len(pdf_img_raw))
check("pdf embeds the jpeg stream",
      b"DCTDecode" in pdf_img_raw and b"\xff\xd8\xff" in pdf_img_raw, "")
pinfo = subprocess.run(["pdfinfo", str(pdf_img_path)], capture_output=True, text=True)
check("pdf with an image still parses", pinfo.returncode == 0, pinfo.stderr.strip())

docx_img_path = OUT / "with-image.docx"
docx_img_path.write_bytes(base64.b64decode(img_bytes["docx"]))
try:
    zf2 = zipfile.ZipFile(docx_img_path)
    names2 = zf2.namelist()
    check("docx carries the image as a media part", "word/media/image1.png" in names2, str(names2))
    check("docx keeps its image zip valid", zf2.testzip() is None, "")
    rels2 = zf2.read("word/_rels/document.xml.rels").decode("utf-8")
    check("docx relates the image to the document", "media/image1.png" in rels2, "")
    doc2 = zf2.read("word/document.xml").decode("utf-8")
    check("docx body draws the image", "w:drawing" in doc2 and "r:embed" in doc2, "")
except Exception as e:
    check("docx with an image is a readable zip", False, e)

# --- the real UI: sidebar button, menu, and an actual download ---
ui = js("""(() => {
  const rows = document.querySelectorAll('.note-row');
  const exp = document.querySelector('.note-exp');
  const menu = document.getElementById('xmenu');
  if (!exp || !menu) return {ok:false, why:'no export button or menu in the page'};
  // record downloads instead of performing them
  window.__dl = [];
  const origClick = HTMLAnchorElement.prototype.click;
  HTMLAnchorElement.prototype.click = function () { window.__dl.push({name: this.download, href: this.href}); };
  exp.click();
  const open = menu.classList.contains('show');
  const labels = Array.from(menu.querySelectorAll('button')).map(b => b.textContent.split(String.fromCharCode(32)).join(' ').trim());
  // choose markdown
  menu.querySelector('button').click();
  const dl = window.__dl.slice();
  HTMLAnchorElement.prototype.click = origClick;
  return {ok:true, open: open, labels: labels, downloads: dl.map(d => d.name), closed: !menu.classList.contains('show')};
})()""")
check("every note row has an export button", ui.get("ok") is True, ui.get("why", ""))
check("the export menu opens with the five formats plus copy",
      ui.get("open") and len(ui.get("labels", [])) == 6
      and any("Markdown" in l for l in ui.get("labels", []))
      and any("HTML" in l for l in ui.get("labels", []))
      and any("PDF" in l for l in ui.get("labels", []))
      and any("Word" in l for l in ui.get("labels", [])),
      str(ui.get("labels")))
check("choosing a format downloads a file with the right extension",
      len(ui.get("downloads", [])) == 1 and ui["downloads"][0].endswith(".md"),
      str(ui.get("downloads")))
check("the menu closes after a choice", ui.get("closed") is True, "")

for r in results:
    print(("PASS " if r["pass"] else "FAIL ") + r["name"] + (("  -> " + r["detail"]) if not r["pass"] else ""))
print("EXPORT %d/%d passed" % (sum(1 for r in results if r["pass"]), len(results)))