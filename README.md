# Slate

**Notes and sketches, in one tab. No account, no server, no build step.**

A clean, quiet place to write. If a note needs a diagram, the canvas is right there
beside it — pen, pressure, eraser, undo. Everything lives in your browser's local
storage, so it works offline and nothing leaves the device.

![Slate — a coffee note beside a sketched mug](preview/coffee.png)

## What it does

- **Notes** — sidebar list, favorites, search, autosave, word count. Click any saved note to open it,
  or **New note** for a clean slate; the note you had open reopens when you launch the app.
  Star a note from the top bar to keep it under **Favorites**.
- **Journals** — open today’s entry from the sidebar. Pick any day in the week,
  browse adjacent weeks, or return to **Today**. Each local calendar date has one
  journal entry, with all the same editing and sketch tools as a regular note.
- **Tags and emoji** — add or remove tags below the note title and filter notes from
  the sidebar’s **Tags** section. Use the smile button beside the title to set a note
  icon or insert emoji into the title; the editor’s smile button inserts at the caret,
  including in headings. Type a name or paste an emoji to find it.
- **Import files** — pick multiple files from the sidebar, or drop them on the sidebar
  (drop onto a group to file them there). Markdown, plain text, HTML, CSV/TSV, common
  source files, PDFs and raster images become notes. To import into the current note, use
  **＋ → Import file into note** in the writing toolbar. HTML imports use the editor’s
  supported text formatting.
- **PDFs and attachments** — use **/ PDF** or **/ Attachment** while writing, or
  **PDF** in the edgeless canvas toolbar. Open a PDF card to read it in Slate using
  your browser’s PDF viewer. Card actions include download, duplicate, copy a link to
  the block, and delete. Files up to 25 MB stay local; **Export all** includes them
  in the workspace backup. A block link opens the attachment in the same workspace.
- **Groups and subgroups** — file notes into folders that nest: *Tech*, *Everyday tasks*,
  *Journal*, with **Linux** and **Web** inside *Tech*. Drag a note onto a group to file it,
  drag it back to the loose area to take it out, or drag one group onto another to nest them.
  Groups collapse, show how many notes are inside (counting their subgroups), and deleting one
  keeps every note — they just move up a level. On a phone, the ⇥ button on a note opens the
  same move menu without dragging.
- **Formatting that gets out of the way** — headings, bullet and numbered lists, code
  blocks with a copy button, and links that light up on their own. Type the markdown
  (`# `, `- `, `1. `, `` ``` ``) or use the little row above the page; the syntax
  never shows.
- **Sketch pane** — draw beside the note, or switch to a full canvas when you need room.
  Six inks, adjustable brush, pressure-sensitive with a pen or tablet, eraser, undo/redo.
- **Paste a screenshot, anywhere** — `⌘V` with an image on the clipboard. In the note it
  drops **right where the caret is**, in the flow of the text: click it to zoom, Backspace
  next to it to remove it. In the canvas it lands under your ink, sized to fit, ready to trace
  over — hide or remove it from the chip in the corner. Images are re-encoded smaller, they
  persist with the note, and they never leave the device.
- **Five layouts** — Write (text only), Split (writing and sketch side by side),
  Split Canvas (writing and edgeless canvas side by side), Draw (sketch canvas only) and
  Canvas (edgeless blocks). Remembered.
- **Edgeless canvas** — **Canvas** (or **Split Canvas** beside the writing editor) puts
  blocks anywhere on a pannable, zoomable board instead of in a vertical document: rich
  text, sticky notes in pastels, bright basics, deep contrast shades and monochrome tones,
  shapes, embedded web pages,
  multi-view databases (table, board and list), linked pages, slides and images — plus
  freehand ink directly on the board itself. Press **✎ Draw** in the canvas toolbar to
  sketch with a mouse, finger or pen right over the blocks: six inks, pen/eraser, brush
  size, undo and clear. Link any two blocks with curved arrow or line connectors — use
  **↗ Link** or drag a block's ↗ handle — and style them with seven colours, arrow/line,
  reverse and delete. Drag blocks anywhere, resize from the corner, pan by dragging the
  empty board, `Ctrl`+wheel zooms around the pointer, and **Fit** brings everything back
  in view. Select a block for its action bar (tone,
  shape, link page, edit, duplicate, bring to front/back, delete), double-click to edit,
  and press **▶ Slides** to present every slide block full screen. The canvas, its ink
  and connectors are saved per note beside the text, carried by Export all, Open save and
  Share links, and never change the note's own body or exports.
- **Focus mode** — collapse the notes pane with the ◧ button in the top bar; the editor
  takes the whole width. The pane stays collapsed after a reload until you bring it back.
- **Export any note** — the ⇩ button on a note (or in the top bar) saves it as
  **Markdown**, **plain text**, **PDF** or **Word (.docx)**, with its images embedded.
  No dialog, no server: the files are built in the page. There is also *Copy as markdown*
  and the drawing's own PNG export.
- **Share by link** — the whole note — text, drawing and edgeless canvas — is
  deflate-compressed into the URL hash. Send it; it opens as a note on the other side.
  No server involved. Big images won't fit in a URL — use Export all for those.
- **Backup and workspaces** — **Export all** writes the whole slate as JSON, including each
  note's canvas; **Open save** replaces the current slate from an exported JSON file (note
  and canvas page links get fresh ids), while **Import** adds those notes to what is
  already here. **New slate** starts over with one clean note. Also export a drawing as PNG.
- **Settings** — choose System, Light or Dark and an accent palette. Adjust the
  workspace border, sidebar texture, note previews and image smoothing under
  **Appearance**. The **Editor** section controls typeface, page width, spacing,
  spellcheck and code line numbers. Preferences are remembered on this device.
- **Password protection** — in **Settings → Privacy**, set a workspace password
  and use **Lock Slate** when you step away. Slate encrypts saved notes, groups,
  canvases and attachments on this device. Closing or reloading Slate also locks
  it. The note export and **Export all** produce encrypted `.slate` files;
  **Import files** and **Open save** ask for the export password. Importing one
  into an unprotected workspace turns on protection there. The launcher at
  localhost or an HTTPS install supports this feature in modern browsers.
  Turn the Privacy switch off with your current password to store notes and
  attachments without encryption and restore the regular export formats.
  Previously exported `.slate` files still require their original password.
  There’s no password recovery, and exports you made before enabling protection
  remain readable. Notes are visible while the workspace is unlocked.
- **Works offline** — the service worker keeps the app cached, so it opens with no network
  at all. The notes never needed one.
- **Installs like an app** — on a phone (or Chrome on the desktop) it gets a home-screen
  icon, opens full screen with no browser chrome, and offers *New note / Draw / Search* as
  long-press shortcuts.

## Formatting

Type it, the way you would in any markdown file — the marker disappears and the line
becomes that thing. The row above the page does the same job for a line you already
wrote:

| Type this | You get |
|---|---|
| `# ` | Heading |
| `## ` | Subheading |
| `### ` | Smaller heading again |
| `- ` or `* ` | Bulleted list |
| `1. ` | Numbered list |
| `` ``` `` | Code block (ends with `` ``` `` on its own line) |
| `---` | Divider — a subtle rule between sections |
| `https://…` or `www.…` | A link — highlighted when you leave the line, click to open |
| `**bold**` | **Bold** — renders as you leave the line |
| `*italic*` | *Italic* |
| `~~struck~~` | ~~Struck through~~ |
| `==highlight==` | Highlighted text |
| `` `code` `` | Inline code |
| `> ` | Quote — a quiet line with a rule beside it |
| `!!! ` | Hint — a callout with a 💡 |
| `@[embed](https://…)` | Embedded link; YouTube and Vimeo become players |
| `:::table` … `:::` | Table — one `\|` row per line, first row is the header |

Select text and use the **B**, *I* or ~~S~~ buttons in the toolbar to wrap it without
typing markers; press again to remove the formatting.

The **☺** button opens an emoji picker — drop one into a heading, a paragraph or a table
cell. The **＋** button opens the insert menu:

- **Image** — pick a file from disk; it is re-encoded and stored with the note, then placed
  at the caret.
- **Hint** — a tinted callout for the thing you must not forget.
- **Quote** — an indented, quieter block for someone else's words.
- **Embed URL** — paste any link; YouTube and Vimeo play inline, everything else becomes a
  small link card.
- **Table** — starts with a header and one row. Click a cell and type; **Tab** moves right
  (adding a row at the end), **Enter** moves down. Hover the table for **+ Row**, **+ Col**,
  **− Row** and **− Col**.

**Type `/` for the command menu.** At the start of a line (empty or not), or at the end
of a paragraph — with or without a space before it — `/` opens a searchable palette
with text blocks, to-do lists, linked notes, media, alignment, and inline formatting.
Choose **YouTube**, or paste a YouTube URL on its own to get a thumbnail, a play button,
and a link to the original video. Keep typing to filter (try `ta`, `he`, `cod`, `emb`); **↑/↓** moves,
**Enter** inserts, **Esc** closes. The `/` is a shortcut, not text in the note. Slash in
the middle of a paragraph stays literal, as does `/` inside URL schemes and absolute
paths (`https://…`, `/usr/local`).

When you trigger it after text, the text stays. Headings, lists, quotes, hints and code
convert the paragraph in place. Tables, dividers, embeds and images keep the text in a
paragraph before the new block, so typing `notes/` or `notes /` and choosing Table gives
a paragraph with `notes` and then the table.

- **Rearrange blocks** — hover or click a block to see the **⠿** grip in the left
  margin, then drag it up or down; a line marks the drop point.
  Blocks, tables, embeds, dividers and code lines all move, **Alt+↑/↓** moves the block
  at the caret from the keyboard, and each move is one undo step. On a touch screen, tap
  the block to show the grip and drag it.
- **Enter** in a list or a code block continues it; **Enter** on an empty list item drops
  back to a paragraph.
- **Backspace** at the start of a formatted line turns it back into a paragraph first, so
  you never eat the line above by accident.
- **Hover a code block** for a Copy button — it copies the block without the fence.
- **Long code blocks fold automatically** after a paste, keeping an eight-line preview and
  a `N lines` button; hover any code run for a Collapse/Expand control. Folding only hides
  the lines on screen — the note, exports and copy button still carry the whole block, and
  a folded block stays folded when you reopen the note.
- **A divider** — type `---` on its own line or press the `—` button in the toolbar. Enter
  on a divider opens a paragraph below it; Backspace removes the divider whole; typing on
  it turns it back into a paragraph. Exports keep it as a rule (`---`, `<hr>`, a PDF line,
  a Word bottom border).
- **Paste** a markdown snippet and it lands formatted: headings, lists, fences and inline
  markers are read as you paste. Copying rendered text with bold/highlight from another app
  keeps that formatting too — the HTML is converted to Slate's markdown-ish body.
- **Fenced blocks stay whole** — a pasted code block keeps its own fence lines and language
  tag (a `js` tag after the opening fence) as content, whether it lands on an empty line or
  after existing text.
- **A fenced document is unwrapped** — when a copied chat answer is one outer fence around a
  whole markdown document (headings, prose and its own code fences), the outer pair is
  treated as packaging: the document renders as markdown and its snippets become real code
  blocks. Notes already saved in the wrapped shape are repaired the same way when opened,
  and the next save stores the unwrapped document.
- **Paste inside a code block** stays literal: no markers are read, no fences are eaten,
  and all lines remain in the code block. One `⌘Z` / `Ctrl+Z` undoes the whole paste and
  restores the block you were in; `⌘Shift+Z` / `Ctrl+Y` redoes it.
- **Undo/redo in the editor is per action** — typing, formatting, creating a block and
  pasting each undo in order. Undo typed text that leaves a code block empty and the block
  goes too; redo brings both back. Blank lines inside a multi-line code snippet stay part
  of the code block across undo/redo. Switching notes starts a fresh undo stream.

## Edgeless canvas

Switch to **Canvas** — or **Split Canvas** to write beside the board — in the layout
buttons (on a phone the mode button cycles Write → Draw → Canvas). Add blocks from the
toolbar: **＋ Text**, **Sticky**, **Shape**, **Embed**, **Database**, **Page**, **Slide**
and **Image**; press **✎ Draw** to sketch directly on the board or **↗ Link** to connect
blocks. Each block lands in the middle of the current view, cascading slightly, and text,
sticky and slide blocks open for editing straight away.

| To | Do |
|---|---|
| Move a block | Drag it anywhere (small jitters under 3 px don't count as a drag). |
| Resize a block | Drag the ◢ handle in its bottom-right corner; each type has a minimum size. |
| Edit a block | Double-click it, or select it and press **Edit** in the action bar. `Esc` ends editing. |
| Change a sticky or shape | Sticky notes offer 28 tones in four groups: eight pastels (yellow, rose, sage, sky, lilac, peach, mint, sand), nine bright basics (red, orange, gold, green, teal, blue, violet, pink, brown), six deep contrast shades (crimson, ember, forest, navy, plum, berry) and five monochrome shades (white, stone, ash, slate, charcoal); dark notes switch to light ink automatically for readable contrast. Shapes use accent/ink/soft/line, and **Shape** cycles rect → ellipse → diamond → arrow → line. |
| Draw a sketch | Press **✎ Draw** in the canvas toolbar and sketch freehand directly on the board with a mouse, finger, or pen. Its controls appear beside it: six ink colours, **Pen / Eraser**, brush size, **↶ Undo** the last stroke, and **Clear**. Press **✎ Draw** again or `Esc` to go back to moving blocks. Ink pans and zooms with the board and sits over the blocks; the eraser cuts only ink. |
| Link blocks | Press **↗ Link** in the toolbar, click one block, then another to connect them (press `Esc` to stop). Or drag a block's small **↗** handle straight onto another block; a dashed curved preview snaps to the target. Links auto-attach to the edges facing each other and stay attached as blocks move or resize. |
| Style or remove a link | Click a connector (or release a new one) to select it: the action bar switches arrow ↔ line, offers seven colours, reverses direction, and **✕ Unlink** removes it (also `Delete`/`Backspace`). `Esc` deselects; deleting a block removes its links too. |
| Link a page | Select a **Page** card and use **Link page…** (or **Choose page** on an unlinked card) to point it at any note in the slate. Its title and snippet update as that note changes, and **Open ↗** jumps to it. |
| Write a database | Rename rows inline, click a status pill to cycle To do → Doing → Done, add or delete rows, and switch between **Table**, **Board** and **List** views. |
| Work with embeds | Double-click to enter a URL; YouTube and Vimeo become inline players, other pages get a live frame and an **Open ↗** link. |
| Present slides | Add one or more **Slide** blocks, then press **▶ Slides**. `←`/`→`, `↑`/`↓`, `PageUp`/`PageDown`, `Space` and the on-screen buttons move between slides; `Esc` closes the show. |
| Roam the board | Drag empty space to pan, use the wheel to pan, `Ctrl`+wheel to zoom around the pointer (25%–250%), the −/100%/+ buttons to zoom, and **Fit** to frame every block. |
| Select / rearrange | Click a block for the action bar: duplicate (also `Ctrl+D`), bring to front, send to back or delete (also `Delete`/`Backspace`). `Esc` deselects; the canvas background stays focused so editor/ink undo shortcuts never fire there. |

### Drawing on the canvas

Ink lives on the board itself, not inside a separate block. Toggle **✎ Draw** in the canvas
toolbar and draw straight over the edgeless canvas.

- Draw with a mouse, finger or pen; strokes carry per-point pressure, so a pen or tablet tapers the line. While **✎ Draw** is on, the ink layer captures pointer events so you paint instead of dragging blocks; toggle it off (or press `Esc`) to pan, drag, resize and edit blocks again.
- Controls sit beside **✎ Draw** while it is active: six inks (ink, terracotta, green, blue, brown, sand), **Pen / Eraser**, brush size, **↶ Undo** the last stroke, and **Clear** to wipe all board ink.
- Ink is stored as vectors in board-world coordinates, not pixels. It pans and zooms with the view, stays sharp at any zoom, and repaints cleanly as blocks move or the window resizes.
- On load, import and share, board ink is sanitized: colours must be `#` hex (falling back to ink), world coordinates are clamped to ±100000, pressure into 0–1, widths into 0.5–40, and malformed or oversized strokes are dropped (caps: 400 strokes, 3000 points per stroke, 60000 points total).
- Board ink lives in `note.canvas.strokes` beside `items` and `view`, so it survives reload, **Export all**, **Open save**/**Import**, and **Share links**.

### Linking blocks

Connectors are links between two canvas blocks, drawn beneath the cards as smooth cubic
curves with optional arrowheads.

- Create one with **↗ Link**: click a block to mark it as the source, then click another block to connect them. Clicking the source again cancels the pick; `Esc` leaves link mode. Or drag the **↗** handle on any block (shown on hover or when selected) and release over another block; a curved preview follows the pointer and the target block is outlined before you drop. Releasing on empty space or pressing `Esc` cancels.
- Both ends attach automatically to the edges facing one another (with a small gap) and recalculate live while blocks are moved or resized. Direction runs from the source block to the target block; reverse it from the action bar.
- Select a connector by clicking its line. The action bar switches between **Arrow** and **Line**, sets one of seven colours (accent, ink, sky, rose, sage, violet, amber), swaps direction with **Reverse**, and removes it with **Unlink** (also `Delete`/`Backspace`). Deleting a block removes any connectors attached to it.
- Connectors live in `note.canvas.links` as `{ id, from, to, color, kind }` (with `kind` one of `arrow` or `line`), so they pan and zoom with the view and survive reload, **Export all**, **Open save**/**Import**, and **Share links**. On load and import, connectors with missing endpoints, self-links, duplicate ordered pairs, duplicate ids or unknown colours/kinds are repaired or dropped, and at most 800 links are kept.

Canvas items live in `note.canvas = { items, view, strokes, links }` and are repaired on load:
unknown blocks, bad URLs and duplicate ids are dropped, ink strokes and points are
validated and clamped, connector endpoints are checked and deduped, and sizes and zoom are
clamped. Images placed on the canvas are stored with the note's other images and stay
alive when the note is saved. Canvas content is independent of the note's text:
Markdown/text/PDF/Word/HTML exports keep using the note body, while Export all, Open save,
Import and Share links carry the canvas too (page links are remapped to the fresh note ids
on import, including self-links in a shared note).

## Groups

![Groups in the note pane — Tech with Linux and Web inside it, Everyday tasks, Journal](preview/groups.png)

The note pane is a small tree. **New group** under the New note button makes a top-level
folder; the group's `⋯` menu makes a **subgroup** inside it, renames it, moves it back to the
top level, or deletes it.

| To | Do |
|---|---|
| File a note | Drag the note onto a group (the group highlights while you hold it there). |
| Take a note out | Drag it onto the empty space below the list — or use its ⇥ menu. |
| Nest two groups | Drag one group header onto another. A group can't be dropped inside itself. |
| Write into a group | Click `＋` on the group header; the new note belongs to that group. |
| Rename / delete | The `⋯` menu. Deleting keeps every note and every subgroup — they move up a level. |
| Collapse | Click the group name (or its arrow). The state is remembered. |
| Find a grouped note | Search flattens the tree; each hit shows its group path (`Tech / Linux · 3h ago`). |

`＋` on a group is the reliable path on a phone, where dragging is a finger gesture browsers
don't all give you. Group and note counts include everything nested underneath.

Groups live in their own key (`slate.groups.v1`) beside the notes, so a broken or looping
group tree is repaired on load instead of hiding notes. **Export all** writes both —
`{app, version: 2, notes, groups}` — and an import rebuilds the tree with fresh ids, so two
exports from different machines can be merged without colliding.

## Export

Every note has its own export button (the ⇩ that appears when you hover a note in the
sidebar); the top bar has one for the open note. Pick a format and the file lands in your
downloads — no print dialog, no server, no dependency:

| Format | What you get |
|---|---|
| `.md` | The note as markdown: title, headings, lists, fences, quotes, hints, embeds, pipe tables and inline markers. Images are inlined as data URLs so the file is self-contained. |
| `.txt` | Plain text: markers stripped, code kept as-is, table rows as `a \| b`, `[image]` where a picture was. |
| `.html` | A single self-contained page: styled with the app's palette, responsive, dark-mode aware, images inlined as data URLs, dividers as `<hr>`, tables, callouts and embedded players. |
| `.pdf` | A real A4 PDF written by the page itself: title, headings, bold/italic/strikethrough/highlight/inline code, code blocks on a soft band, lists, links, quotes, tinted hints, tables drawn as a grid and images embedded as JPEGs. Emoji are dropped in PDF (the built-in fonts have no glyphs for them). |
| `.docx` | A real Word document (OOXML in a zip): Title/Heading 1–3 styles, bullet and numbered lists, a Code Block style, bold/italic/strikethrough/highlight/inline-code runs, quote borders, shaded hints, real Word tables, divider borders, and images in `word/media`. |

Notes:

- PDF uses the standard Helvetica/Courier fonts, so it needs no font embedding and opens
  anywhere. Characters outside WinAnsi are dropped (typographic quotes, dashes and bullets
  are mapped).
- DOCX images are rasterised to PNG up to 1400 px wide; PDF images to JPEG at the same size.
- Sketches (the pen canvas) are not part of these exports. Use the sketch pane's **⤓ PNG** button to save that drawing as an image. Edgeless canvas board ink and block connectors live outside the note body too, so they do not appear in Markdown, text, PDF or Word output; they travel with **Export all** as JSON.
- Everything is generated on your device. Nothing about an export goes to a server.

## Shortcuts

Slate listens for **Ctrl** on every platform (⌘ also works on a Mac). The hints in the app
use Ctrl so they read the same everywhere.

| Key | Action |
|---|---|
| `Ctrl+N` | New note |
| `Ctrl+K` | Search |
| `Ctrl+S` | Save now (it autosaves anyway) |
| `Ctrl+Z` | Undo the last editor action, or a stroke when not typing |
| `Ctrl+Shift+Z` / `Ctrl+Y` | Redo |
| `Ctrl+B` / `Ctrl+I` | Bold / italic over the selection |
| `Ctrl+Shift+X` | Strikethrough over the selection |
| `Ctrl+1` / `Ctrl+2` / `Ctrl+3` | Heading 1 / 2 / 3 |
| `Ctrl+`` | Code block |
| `Ctrl+Shift+8` | Bulleted list |
| `Ctrl+Shift+7` | Numbered list |
| `Delete` / `Backspace` | Delete the selected canvas block (when not typing in a field) |
| `Ctrl+D` | Duplicate the selected canvas block |
| `Esc` | Close the export menu or notes drawer; close a slideshow; stop canvas drawing; clear a canvas selection or edit |

## Run it

### Desktop launcher — no manual server

```bash
python3 slate.py            # starts a local server and opens Slate
python3 slate.py --app      # chrome-less app window (Chrome/Brave/Edge/Chromium)
python3 slate.py --no-open  # just serve; prints the URL
```

The launcher picks a free port, serves only this folder on `127.0.0.1`, and stops with
`Ctrl+C`. Keep it running while you write; the browser tab talks to it.

It remembers the port it used (`~/.config/slate/state.json`, or `SLATE_STATE_DIR`), because
the browser stores notes **per origin**. A different port would look like a brand-new app
with an empty note list; the remembered port keeps your notes where they are.

### Where notes live (and why file:// looks empty)

Notes are in the browser's local storage for the address you opened:

- `http://127.0.0.1:8787` (the launcher) is one storage bucket.
- `file:///…/index.html` (xdg-open) is a different one.

So a note written via `xdg-open index.html` will not appear in the launcher, and vice
versa. Pick one way to open Slate and stick to it — the launcher is the recommended one.
To move existing notes across: open the old way, **Export all**, then open the launcher and
**Import** that JSON.

### The zygote “Broken pipe” lines

Starting Slate with `xdg-open index.html` can print:

```
zygote_linux.cc … write: Broken pipe (32)
zygote_main_linux.cc … Failed sending zygote boot message: Broken pipe (32)
```

That is Chromium handing the URL to an already-running browser session — harmless, and not
from Slate. It shows up because `xdg-open` inherits your terminal's stderr.

- Use `python3 slate.py` or `slate-gui.py`: they start the browser with its output
  detached, so those lines never reach your terminal.
- If you keep using `xdg-open`, silence it with `xdg-open index.html 2>/dev/null`.
- Or run `python3 slate.py --install-desktop`, then launch Slate from the application menu
  like any other app — no terminal at all.

### GUI panel — a styled desktop panel

```bash
python3 slate-gui.py        # the Slate panel (tkinter)
```

A small window in the app's own paper palette: brand mark, live server status with a
copy-address button, **Open Slate** / **Open as an app window**, a remembered port, the app
folder, an application-menu shortcut, About, and a light/dark toggle that sticks. **Close**
(or the window X, or `Esc`) closes the panel.

When you open **Open as an app window**, the panel watches that window and closes itself
when the app window closes, stopping the local server with it. On macOS the launcher
starts the app through the system launcher and cannot watch the window, so it stays open;
use Close.
If a browser hands the window to an existing session, it cannot tell that apart from a
quick exit and will not close itself, so use Close.

![The Slate panel](preview/launcher.png)

- **tkinter** (Python standard library) is the panel, so it looks the same on Linux, macOS
  and Windows.
- **zenity** remains available for GTK-native dialogs: `python3 slate-gui.py --backend zenity`.
- A plain terminal menu is the last resort; `--backend zenity|tkinter|terminal` forces one,
  and `--selftest` prints the chosen backend and palette as JSON without opening a window.

### Desktop shortcut — launch without a terminal

**Linux** — one command writes the menu entry:

```bash
python3 slate.py --install-desktop
```

That creates `~/.local/share/applications/slate.desktop` with the name, comment, icon and
an `Exec` pointing at `slate-gui.py`. Slate then shows up in your application menu / app
grid; drag it to the desktop or taskbar if your desktop supports that. Remove it with:

```bash
rm ~/.local/share/applications/slate.desktop
```

The GUI panel has the same action as **Install app-menu shortcut**.

**macOS** — make a double-clickable launcher on the Desktop:

```bash
printf '#!/bin/sh\nexec /usr/bin/python3 "%s/slate-gui.py"\n' "$PWD" > ~/Desktop/Slate.command
chmod +x ~/Desktop/Slate.command
```

Double-click `Slate.command` (first time: right-click → *Open*). For a real app icon, wrap
it in Automator: *New Application → Run Shell Script* → the same command → save as
`Slate.app`.

**Windows** — create `Slate.bat` next to the app:

```bat
@echo off
start "" pythonw "%~dp0slate-gui.py"
```

Right-click `Slate.bat` → *Send to → Desktop (create shortcut)*, then rename the shortcut to
Slate. `pythonw` keeps the console hidden; the tkinter panel is used there because zenity is
Linux-only.

Keep using the same shortcut: the launcher remembers its port, so every launch opens the
same note store.

### In a browser

Serve the folder with any static server — for example `python3 -m http.server 8089` → http://127.0.0.1:8089 — or use the launcher's URL in any tab. It is the same app either way; notes live in the browser profile you open it with.

### Hosting it

It's a folder of static files, so anywhere that serves HTML works — no build, no runtime:

- **Locally** — keep the file on your machine and open it. Works offline forever.
- **Vercel / Netlify / Cloudflare Pages** — drag the folder in, or connect the repo.
  Framework preset: *Other*, build command: none, output directory: `.`
- **Your own VPS** — drop it in `/var/www/slate/` and point nginx at it:

  ```nginx
  server {
    listen 80;
    server_name notes.example.com;
    root /var/www/slate;
    index index.html;
  }
  ```

Because notes live in `localStorage`, the *same* note list is only visible on the
browser and origin where it was written. Moving from `file://` to `https://…` is a new
storage area — export your notes as JSON first, then import them on the new origin.

## On your phone

![Slate on a phone, drawing pane](preview/coffee-mobile.png)

The same page is one screen on a phone: the notes move into a drawer, the top bar carries a
single draw/write switch, and the drawing tools fold into two rows instead of running off the
edge. *Split* and *Split Canvas* are not offered below 940 px — they need the width.

Installing needs the page served over `https://` (or `localhost`); browsers refuse to install
from a `file://` page, and the offline cache needs a secure origin too.

- **Android / Chrome** — open the site, ⋮ menu → *Install app*, or tap the **Install Slate**
  card at the bottom of the notes drawer.
- **iPhone / Safari** — open the site, tap Share, then *Add to Home Screen*. iOS never shows
  an install prompt, so the drawer shows that instruction instead.

Installed, it opens full screen, works with no signal, and its launcher shortcuts open a
blank note, the canvas or search directly.

Two things worth knowing: the on-screen keyboard no longer covers the line you are typing
(the app follows the visible area rather than the layout viewport), and notes stay
per-device — the phone starts with its own list, so export from the laptop and import on the
phone to move work across.

## How it's built

`index.html` holds the whole app — HTML, CSS, vanilla JavaScript. No framework, no bundler,
no dependencies, no fonts to install (Google Fonts, with system fallbacks). Around it sit the
pieces a browser needs to install it: `manifest.webmanifest`, `sw.js` (the offline cache) and
`icons/`. One file of ~326 KB, about 85 KB over the wire after gzip, plus the icons.

**The service worker is versioned.** `sw.js` caches the shell under a name (`slate-v16`); bump it when the app ships so the next load picks up the new files instead of the old ones.

**Strokes are stored as vectors, not pixels** — arrays of normalised points with pressure.
That means a drawing stays sharp at any window size and re-renders perfectly after a
resize, instead of blurring like a saved bitmap.

**Pasted images are re-encoded before they're stored** — scaled down to at most 1600 px on
the long edge and compressed to WebP in the browser, so a 4 MB screenshot lands at a
fraction of that. They live in the note's own record as data URLs, which is why they survive
a reload and travel with export/import. Canvas images keep normalised placement, so they
stay put when the pane resizes.

**The note pane is a light rich editor, not a `<textarea>`.** That is the price of an image
sitting in the text instead of in a corner: a plain textarea can only hold characters. The
document is one block per line (with a `data-t` telling it heading, list, code or paragraph),
and every change is serialized straight back to the same markdown-ish body — `# ` for a
heading, `- ` for a bullet, fences around code, `![image](slateimg:<id>)` at its exact
position. Nothing in the format moved, so search, share links, export and older notes all
still read it, and the file you export is still readable as plain text.

**Sharing uses the browser's own compression.** `CompressionStream('deflate-raw')` packs
the note into base64url; the receiver's browser decompresses it. No library, no server,
no database — a link *is* the note.

**Groups are a separate, tiny record.** A note stores one `group` id; the group stores
`{id, name, parent, collapsed}`. Rendering walks the tree in one pass — children are looked
up by parent, so nesting costs nothing extra — and the drag-and-drop is the platform's own
HTML5 `dragstart`/`dragover`/`drop` on a delegated listener, not a pointer-tracking
reimplementation. A note filed into a folder does not change its `updated` time, so filing
never reorders your notes behind your back.

## Privacy

Notes never leave the browser. No analytics, no requests except the font files — a pasted
screenshot is read and compressed in the page, never uploaded. Export regularly: local
storage is cleared when you clear site data, and it is per-browser and per-device. Images
share the same ~5 MB storage budget as your text, so a lot of screenshots will fill it
faster than words do.

---

**Created with love by Lukas.**
