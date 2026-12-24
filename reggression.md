# Slate regression tests

This file is the regression inventory for Slate. It lists every automated test in
`tests/`, how to run the suites, and the latest recorded result.

Last full run: **2026-12-25**

Result: **all 21 suites green, 0 failures** (20 browser suites + launcher).

## At a glance

| Suite | Area | Checks | Latest result |
| --- | --- | ---: | --- |
| `tests/launcher_suite.py` | launcher, local server and GUI metadata | 49 | **49 / 49 passed** |
| `tests/smoke_suite.py` | core editor smoke checks and persistence | 8 + persistence | **8 / 8 + PASS** |
| `tests/notes_suite.py` | opening, switching and reopening notes | 5 + reopen | **5 / 5 + PASS** |
| `tests/workspace_suite.py` | new slate, open save and import safety | 5 | **5 / 5 passed** |
| `tests/paste_suite.py` | paste, undo and code-block folding | 12 | **12 / 12 passed** |
| `tests/paste_undo_suite.py` | paste-then-undo regressions: snippet blank lines, tails, folded runs, slash after undo/redo | 22 | **22 / 22 passed** |
| `tests/code_select_suite.py` | partial-selection code formatting | 8 | **8 / 8 passed** |
| `tests/undo_suite.py` | editor undo / redo | 7 | **7 / 7 passed** |
| `tests/blocks_suite.py` | quote, hint, embed, table, emoji, image, block drag/undo and exports | 20 + 10 async/export | **20 / 20 + async passed** |
| `tests/divider_suite.py` | divider block | 10 | **10 / 10 passed** |
| `tests/inline_suite.py` | bold, italic and strikethrough | 12 | **12 / 12 passed** |
| `tests/slash_suite.py` | slash command menu | 25 | **25 / 25 passed** |
| `tests/groups_suite.py` | groups, subgroups and drag/drop | 13 + export + persistence | **all passed** |
| `tests/export_suite.py` | markdown, text, PDF, DOCX and HTML export | 58 | **58 / 58 passed** |
| `tests/perf_suite.py` | large-paste performance | 7 | **7 / 7 passed** |
| `tests/mem_suite.py` | large-note undo memory budget and undo depth | 5 | **5 / 5 passed** |
| `tests/code_reload_suite.py` | code blocks with fence-like lines survive reload; pasting or typing a fence keeps the block intact, including language-tagged snippets pasted after existing text, and fenced markdown documents render as markdown | 15 | **15 / 15 passed** |
| `tests/canvas_suite.py` | edgeless canvas: every block type, 28 sticky tones, freehand board ink and block-to-block connectors, split writing/canvas layout, drag/resize/pan/zoom, selection, slideshow, persistence, exports/imports and sharing | 41 | **41 / 41 passed** |
| `tests/import_settings_suite.py` | batch file import (Markdown, HTML, CSV, unsupported skip), import into the current note, favorites and settings persistence | 4 | **4 / 4 passed** |
| `tests/journal_metadata_suite.py` | journals: one entry per local date, week navigation and Today, note icons, emoji in titles and headings, reusable tags, metadata in backups and reload | 5 | **5 / 5 passed** |
| `tests/media_palette_suite.py` | slash commands (alignment, to-do, New Doc, Linked Doc), YouTube previews, PDF in notes and canvas, duplicate/delete/backup/reload | 7 | **7 / 7 passed** |

## How to run

The browser suites expect the Slate test harness and a local HTTP server.

```bash
# 1. regenerate tests/harness/index.html from the shipped index.html
python3 tests/slate_test.py

# 2. serve the repo root (all ports used by the suites)
for port in 18768 18769 18774 18776; do
  python3 -m http.server "$port" --bind 127.0.0.1 &
done
```

Then run each suite from the browser test tool:

```python
exec(open('/home/lukas/Desktop/apps/slate/tests/smoke_suite.py').read())
exec(open('/home/lukas/Desktop/apps/slate/tests/notes_suite.py').read())
exec(open('/home/lukas/Desktop/apps/slate/tests/workspace_suite.py').read())
exec(open('/home/lukas/Desktop/apps/slate/tests/paste_suite.py').read())
exec(open('/home/lukas/Desktop/apps/slate/tests/paste_undo_suite.py').read())
exec(open('/home/lukas/Desktop/apps/slate/tests/code_select_suite.py').read())
exec(open('/home/lukas/Desktop/apps/slate/tests/undo_suite.py').read())
exec(open('/home/lukas/Desktop/apps/slate/tests/blocks_suite.py').read())
exec(open('/home/lukas/Desktop/apps/slate/tests/divider_suite.py').read())
exec(open('/home/lukas/Desktop/apps/slate/tests/inline_suite.py').read())
exec(open('/home/lukas/Desktop/apps/slate/tests/slash_suite.py').read())
exec(open('/home/lukas/Desktop/apps/slate/tests/groups_suite.py').read())
exec(open('/home/lukas/Desktop/apps/slate/tests/export_suite.py').read())
exec(open('/home/lukas/Desktop/apps/slate/tests/perf_suite.py').read())
exec(open('/home/lukas/Desktop/apps/slate/tests/mem_suite.py').read())
exec(open('/home/lukas/Desktop/apps/slate/tests/code_reload_suite.py').read())
exec(open('/home/lukas/Desktop/apps/slate/tests/canvas_suite.py').read())
```

The launcher suite is pure Python and needs no browser:

```bash
python3 tests/launcher_suite.py
```

Ports used by the suites:

| Port | Suites |
| ---: | --- |
| `18768` | `smoke_suite.py`, `notes_suite.py`, `workspace_suite.py`, `paste_suite.py`, `paste_undo_suite.py`, `code_reload_suite.py`, `canvas_suite.py`, `import_settings_suite.py`, `journal_metadata_suite.py`, `media_palette_suite.py` |
| `18769` | `code_select_suite.py`, `undo_suite.py`, `blocks_suite.py`, `divider_suite.py`, `inline_suite.py`, `slash_suite.py`, `export_suite.py` |
| `18774` | `groups_suite.py` |
| `18776` | `perf_suite.py`, `mem_suite.py` |

## Manual code-folding checks

Run these when touching the code block, paste or editor rendering paths. The two
core paste/expand cases are also covered automatically by `paste_suite.py`.

- [ ] Paste a fenced code block longer than 12 lines. It folds to an eight-line preview.
- [ ] The folded preview shows a button with the number of hidden lines, e.g. `12 lines`.
- [ ] After the automatic fold, the caret sits below the code block, not inside a hidden line.
- [ ] Click the folded badge. Every line becomes visible again.
- [ ] Hover a short multi-line code block and use `Collapse`; then use `Expand`.
- [ ] On a touch/coarse-pointer device, the fold control is visible without hover.
- [ ] The Copy button still copies every line, including hidden ones.
- [ ] The saved note body still contains every code line after folding.
- [ ] Markdown, text, PDF, DOCX and HTML exports contain the complete code block.
- [ ] Undo/redo after a folded paste restores the code content correctly.
- [ ] Fold controls do not leak into the note text, word count or serialized body.
- [ ] Fold a code block, close the app, reopen it: the block is still folded to the same preview.
- [ ] Collapse the notes pane with the top-bar button; the editor takes the full width.
- [ ] Reload the app: the notes pane stays collapsed until the toggle is pressed again.
- [ ] Open the appearance picker (◐) and try Cappuccino, Matcha, Ocean, Lavender, Rose and Minimal in both light and dark.
- [ ] Each mood tints both panes: the notes list (background, search field, hover rows, active note) and the writing surface, toolbar and status bar.
- [ ] Reload the app after choosing an accent: the same accent comes back.
- [ ] Minimal keeps links, bullets, selection and the active-note marker neutral instead of orange.

## Manual editor drag and slash checks

Run these when touching block ordering, the editor toolbar or the slash palette.

- [ ] Hover a paragraph, heading, list item, table, divider or embed: the **⠿** grip appears in the left margin and does not overlap the text.
- [ ] Drag a block down past another: the drop line follows the pointer, the block lands at the marked line, and the grip/drop line disappear after release.
- [ ] One Undo restores the previous order; Redo applies it again as a single step.
- [ ] Move a block to the very top when the first block is a heading, table or embed: a paragraph stays above it so typing still works.
- [ ] With the caret in a block, **Alt+↑/↓** swaps it with its neighbour and keeps the caret in the moved block.
- [ ] Drag does not leak a grip glyph into the note text, exports, word count or saved body.
- [ ] On a touch/coarse-pointer device, tap a block and drag its grip; the page scrolls normally when not dragging.
- [ ] At the end of a paragraph type `/` with no space before it: the menu opens and the paragraph text stays; `Esc` returns the caret to the same spot.
- [ ] Type `https://example.com/` or `/usr/local`: slashes stay literal and do not open the palette.

## Automated test inventory

### `tests/launcher_suite.py` — 49 / 49 passed

- [x] free_port returns a usable port
- [x] server url points at index.html
- [x] server answers
- [x] index is 200 html
- [x] index is the real app
- [x] no-store header is set
- [x] service worker is served
- [x] missing file is 404
- [x] resolve_port returns a real port
- [x] resolve_port writes its state
- [x] state file records the port
- [x] resolve_port is stable across calls
- [x] explicit port is remembered
- [x] saved port is reused
- [x] port_available rejects a bound port
- [x] server binds the remembered port
- [x] remembered-port server answers
- [x] slate.py --help exits 0
- [x] slate.py --selftest exits 0
- [x] selftest reports ok
- [x] selftest found the shell
- [x] desktop entry names the app
- [x] desktop entry runs the gui script
- [x] desktop entry avoids an ephemeral interpreter
- [x] desktop entry has an icon
- [x] desktop entry is a valid desktop file
- [x] open_url uses a detached opener
- [x] open_url actually invoked the opener
- [x] gui picks a backend
- [x] gui about carries the credit
- [x] gui has two palettes
- [x] palettes share their keys
- [x] palette values are hex colours
- [x] palette falls back to light
- [x] panel exposes its actions
- [x] gui menu has open actions
- [x] gui menu has the port action
- [x] gui menu has an about/quit
- [x] gui selftest exits 0
- [x] gui selftest reports ok
- [x] app browser detection is sane
- [x] app window launcher returns a trackable process
- [x] tracked app process exits cleanly
- [x] a closed app window is detected
- [x] close detection is one-shot
- [x] a fresh app window is not closed yet
- [x] a fresh app window stays tracked
- [x] an early exit is treated as a browser handoff
- [x] a handoff clears tracking

### `tests/smoke_suite.py` — 8 / 8 passed

- [x] typed marker becomes a block, inline markers render on leaving the line
- [x] Enter after bold text starts a clean paragraph
- [x] Backspace at offset 0 turns a heading back into a paragraph
- [x] URLs still become links when the caret leaves the line
- [x] code run keeps its copyable text through a paste
- [x] delete uses a bin icon, not an X
- [x] the notes pane toggles and remembers its state
- [x] accent moods change, tint both panes and persist
- [x] Persistence: bold, highlight, folded code, the notes-pane state and the accent mood survive a reload

### `tests/notes_suite.py` — 5 / 5 + PASS

- [x] a new note starts on a clean slate and is the open note
- [x] two notes keep their own title and body
- [x] selecting a saved note opens it from the list
- [x] switching notes keeps text typed just before the click
- [x] notes live in local storage as JSON
- [x] Reopen: the older note that was left open comes back after a reload

### `tests/workspace_suite.py` — 5 / 5 passed

- [x] new slate asks first and cancel keeps the current slate
- [x] new slate clears notes, groups and the open note
- [x] open save replaces the slate from an exported JSON file
- [x] open save keeps the current slate when cancelled
- [x] an invalid save is rejected without touching the slate

### `tests/paste_suite.py` — 12 / 12 passed

- [x] code paste keeps every line inside the code block
- [x] one undo restores the empty code block after a paste
- [x] markdown paste renders and round-trips inline bold / mark / code
- [x] one undo restores the paragraph after a markdown paste, redo brings it back
- [x] HTML paste preserves bold / highlight / italic / code
- [x] stored markdown renders and serializes back unchanged
- [x] pasting a fence into a code block stays literal
- [x] long pasted code folds to a short preview
- [x] the fold state is stored on the note
- [x] stored folds come back when the note is rendered again
- [x] the folded code opens again from its button
- [x] a manual collapse is stored too

### `tests/paste_undo_suite.py` — 22 / 22 passed

Regression suite for the snippet/undo breakage: pasting a fenced snippet must
leave the surrounding text intact, undo must restore the exact block structure
(with no duplicates), and code folds must survive undo/redo instead of being
lost or left stale. It also covers the slash palette after undo/redo, in
non-last empty paragraphs, and reopening after Escape or an outside click.

- [x] paste fenced code into a paragraph, undo restores the single paragraph, no duplicates
- [x] paste fenced code before text at caret start, undo restores the text paragraph
- [x] paste fenced code into an existing code block, undo restores it exactly
- [x] long code paste auto-folds, undo clears the fold, redo re-folds it
- [x] paste after a folded code run, undo keeps the old run folded and drops the new one
- [x] slash opens after undo and picks a block
- [x] undo then redo chain keeps exactly one copy of each block
- [x] paste in the middle of a paragraph, undo restores everything around it
- [x] paste in the middle of a note, undo keeps neighbours and restores the empty block
- [x] paste fenced code into a non-first empty paragraph, undo restores exact blocks
- [x] literal multi-line paste inside a code block, undo restores exactly
- [x] two fenced snippets separated by a blank line, undo restores and folds clear
- [x] manual fold then undo an unrelated edit keeps the fold
- [x] fenced snippet with a trailing newline, undo restores and redo matches exactly
- [x] blank line inside a fenced snippet stays one code run and undo restores
- [x] slash does not hijack a code block: / types as code text
- [x] slash works after redo and picks a block after the folded code
- [x] slash opens in a non-last empty paragraph
- [x] slash reopens immediately after Escape
- [x] slash reopens after an outside click
- [x] paste undo paste the same snippet again, second undo restores the original with no duplicates
- [x] undo of typing inside a snippet keeps blank lines in one code run

### `tests/code_select_suite.py` — 8 / 8 passed

- [x] a selected word becomes code, neighbours stay text
- [x] a word at the start of a line leaves only the tail
- [x] selecting part of two lines splits both ends
- [x] inline formatting in the untouched part survives
- [x] selecting the whole line still converts it whole
- [x] a collapsed caret still converts the block (old behaviour)
- [x] undo restores the single paragraph after a partial code wrap
- [x] pressed via Ctrl+Backquote, only the selection changes

### `tests/undo_suite.py` — 7 / 7 passed

- [x] undo of typed text removes the code block it emptied
- [x] redo restores the code block and its text
- [x] undo of a formatting change removes the block
- [x] multi-step typing undo and redo in order
- [x] new edits clear the redo stack
- [x] loading another note starts a fresh undo stream
- [x] undo of a paste still restores the exact block structure

### `tests/blocks_suite.py` — 20 block checks + 10 async/export checks passed

- [x] stored quote renders and round-trips
- [x] typing > then space turns a line into a quote
- [x] hint renders as a callout and round-trips
- [x] typing !!! then space turns a line into a hint
- [x] a normal URL embeds as a link card
- [x] a YouTube URL embeds as a player
- [x] table round-trips with its rows and columns
- [x] table cells escape a pipe so the grid survives
- [x] + Row / + Col buttons grow the table
- [x] typing in a cell reaches the saved body
- [x] Tab moves to the next cell and adds a row at the end
- [x] the insert menu adds a quote block with a paragraph after it
- [x] inserting a table can be undone in one step
- [x] an emoji lands inside the heading, not next to it
- [x] emoji picker inserts into a plain paragraph too
- [x] exports keep quote, hint, table and embed
- [x] dragging a block grip rearranges blocks and undo/redo in one step
- [x] dragging moves rich and structured blocks and keeps a paragraph on top
- [x] Alt+Arrow reorders the caret block and keeps the caret offset
- [x] block grip is not part of the serialized note or exports
- [x] chosen image file inserts into the note
- [x] pdf carries stay kind
- [x] pdf carries drink water
- [x] pdf carries Mira
- [x] pdf carries vimeo.com/12345
- [x] docx zip is valid
- [x] docx has a real table
- [x] docx hint carries shading
- [x] docx carries cell text
- [x] docx carries the embed link

### `tests/divider_suite.py` — 10 / 10 passed

- [x] typing --- turns the line into a divider
- [x] stored --- renders as a divider and round-trips
- [x] the toolbar divider lands between paragraphs
- [x] an empty paragraph becomes the divider in place
- [x] Enter on a divider opens a paragraph after it
- [x] Backspace removes a divider whole
- [x] typing on a divider turns it back into a paragraph
- [x] undo removes an inserted divider
- [x] a divider at the top still gets a paragraph above it
- [x] pasting --- creates a divider

### `tests/inline_suite.py` — 12 / 12 passed

- [x] bold wraps the selection and serializes as `**`
- [x] bold toggles off again
- [x] italic wraps the selection and serializes as `*`
- [x] strikethrough wraps the selection and serializes as `~~`
- [x] a stored `~~strike~~` renders back as a struck element
- [x] the toolbar B button applies bold and keeps the selection
- [x] Ctrl+B applies bold from the keyboard
- [x] Ctrl+Shift+X strikes the selection
- [x] pasted HTML strikethrough becomes `~~text~~`
- [x] inline buttons report their pressed state
- [x] bold then italic combines as `***text***` and renders nested
- [x] strike and bold nest and round-trip

### `tests/slash_suite.py` — 25 / 25 passed

- [x] opens the menu and swallows the slash
- [x] search filters the list
- [x] no results shows an empty state and inserts nothing
- [x] arrow keys move and Enter picks Heading 2
- [x] typing a query does not move into the note
- [x] table inserts a real editable 2x2 table and parks the caret in the header
- [x] clicking a row inserts the block
- [x] embed inserts the URL prompt result as a card
- [x] embed cancel leaves the block alone
- [x] Escape closes and leaves the line empty
- [x] Escape gives typing back to the note
- [x] slash inside a heading does not open
- [x] slash mid-paragraph does not open
- [x] slash after a space and text opens at the end
- [x] slash after a trailing space but not at the end does not open
- [x] slash at the end after text opens without needing a space
- [x] slash at the start of a non-empty paragraph keeps the text and Esc restores the caret
- [x] slash inside URL schemes and paths stays literal
- [x] heading after text keeps the text
- [x] divider after text keeps the text before it
- [x] table after text keeps the text and parks the caret in the header
- [x] embed after text keeps the text before it
- [x] search wraps at the end of the list
- [x] menu closes on outside click
- [x] closing the menu keeps the editor scrolled where it was

### `tests/groups_suite.py` — 13 / 13 passed

- [x] New group button asks for a name and creates a top-level group
- [x] Escape in the name field cancels without creating anything
- [x] Group menu creates a subgroup one level down
- [x] The + on a group puts the new note inside it
- [x] Dragging a note onto a group files it there
- [x] Dragging one group onto another nests it
- [x] A group cannot be dragged inside its own child
- [x] Dropping a note on the loose area takes it out of its group
- [x] The move menu files a note without dragging (touch path)
- [x] Search flattens the tree and names the group on each hit
- [x] Clicking a group collapses it and hides what is inside
- [x] Deleting a group keeps its notes and moves them up a level
- [x] New group while searching clears the search and shows the tree
- [x] Groups export payload contains the group tree
- [x] Groups and note assignments survive a reload

### `tests/export_suite.py` — 58 / 58 passed

- [x] markdown keeps headings, bold, highlight, code and lists
- [x] markdown escapes nothing but keeps the raw body
- [x] markdown keeps the divider
- [x] plain text drops the markers
- [x] export parser keeps a fence-like line inside one code block
- [x] markdown export uses a longer fence for fence-like code
- [x] pdf is produced
- [x] pdfinfo reads the file
- [x] pdf has one page
- [x] pdf text carries the title and body
- [x] pdf text carries the code block
- [x] pdf text carries the list items
- [x] docx zip is valid
- [x] docx has the parts Word needs
- [x] all docx xml parts parse
- [x] docx keeps the title as a Title paragraph
- [x] docx uses heading styles
- [x] docx keeps bold, highlight and inline code
- [x] docx keeps strikethrough
- [x] docx keeps the code block in its own style
- [x] docx keeps the divider as a paragraph border
- [x] docx keeps list numbering
- [x] docx keeps the raw code text
- [x] docx escapes xml metacharacters
- [x] html parses with balanced tags
- [x] html has `<html>`
- [x] html has `<head>`
- [x] html has `<style>`
- [x] html has `<body>`
- [x] html has `<main>`
- [x] html has `<h1>`
- [x] html has `<h2>`
- [x] html has `<ul>`
- [x] html has `<li>`
- [x] html has `<pre>`
- [x] html has `<code>`
- [x] html has `<strong>`
- [x] html has `<mark>`
- [x] html has `<del>`
- [x] html has `<hr>`
- [x] html has `<a>`
- [x] html keeps strikethrough as `<del>`
- [x] html title is set
- [x] html escapes metacharacters
- [x] html keeps the divider as `<hr>`
- [x] html link points at the url
- [x] an image token becomes its own block
- [x] pdf with an image is produced
- [x] pdf embeds the jpeg stream
- [x] pdf with an image still parses
- [x] docx carries the image as a media part
- [x] docx keeps its image zip valid
- [x] docx relates the image to the document
- [x] docx body draws the image
- [x] every note row has an export button
- [x] the export menu opens with the five formats plus copy
- [x] choosing a format downloads a file with the right extension
- [x] the menu closes after a choice

### `tests/perf_suite.py` — 7 / 7 passed

- [x] one big paste is not a multi-second freeze
- [x] the paste produced every line
- [x] the paste is one undo step, not hundreds
- [x] typing right after a big paste stays responsive
- [x] repeated big pastes keep history and heap bounded
- [x] pasting into a code block keeps one fence and one undo step
- [x] typing inside the big code block stays responsive

### `tests/mem_suite.py` — 5 / 5 passed

Memory regression for long notes. The old editor kept a full before/after copy
of the whole note for every edit, so typing in a long note grew memory without
limit. Snapshots are now shared between steps, plain-text snapshots store text
only instead of text plus HTML, and the undo history is capped at 32 MB with
the oldest steps dropped. The checks prove the cap holds, the newest edit stays
undoable, and small notes still get the full 100 steps.

- [x] large paste is one undo step and every line lands
- [x] large-note undo history respects the byte budget
- [x] large-note history stays under the entry limit and prunes old steps
- [x] the newest edit is still undoable after pruning
- [x] a small note keeps the full 100-step undo limit

Diagnostics (measurements, not pass/fail suites): `tests/mem_probe.py` prints
heap before/after a paste and after edits for any size
(`SLATE_LINES=... SLATE_EDITS=... python3 tests/run_suite.py tests/mem_probe.py`),
and `tests/mem_repeat.py` pastes the same block 20 times to check for
repeat-paste growth.

### `tests/code_reload_suite.py` — 15 / 15 passed

Reload regression for code blocks whose text contains fence-like lines. The
note body used a three-backtick fence for every code block, so a code line
that started with three backticks closed the block early on reload and the
snippet shattered into paragraphs and fragments. The serializer now picks a
fence longer than any backtick run in the code (for example five backticks
when the code contains four), and the parser only closes on a fence at least
as long as the opener and made of backticks alone. The test also caught a
second bug: the closing fence was dropped for the last block of a run.

Pasting now treats one outer fence pair (with or without a language tag such
as a `js` tag) as a single code block wherever the caret is, so a snippet pasted
after existing text no longer splits at its own inner fence line. The same
fence-aware parse is used by the exporters.

A second corruption path came from copying a whole chat answer: the outer
fence around a markdown document was stored as one code block, so reloading
showed the entire document as monospaced text (or, with the older per-line
toggle, inverted prose and code). A bare fence whose content has a markdown
heading and its own complete fence pair is now treated as document packaging:
the outer pair is dropped, the content parses as markdown, and the next save
stores the unwrapped document. Existing notes with the wrapped shape are
repaired when opened.

- [x] code with 3/4-backtick fence lines survives reload as one run
- [x] ordinary code block still survives reload
- [x] pasted block with an inner fence stays one block
- [x] pasted inner-fence block survives reload
- [x] typed closing fence closes the block
- [x] closed block survives reload
- [x] language-tagged block keeps an inner fence line
- [x] language-tagged block survives reload
- [x] fenced block pasted after text stays one run
- [x] fenced block after text survives reload
- [x] fenced markdown document pastes as markdown
- [x] fenced markdown document survives reload
- [x] stored document wrapper renders as markdown
- [x] repaired note saves without the wrapper
- [x] repaired note survives another reload

### `tests/canvas_suite.py` — 41 / 41 passed

Edgeless canvas regression suite. A note's canvas is stored separately from its text
in `note.canvas = { items, view, strokes, links }` and loaded through `cleanCanvas()`,
which drops unknown blocks, rejects non-http(s) embed URLs, deduplicates ids, defaults
bad tones, validates and clamps board-level ink strokes and points, validates and
clamps connectors (dropping orphan endpoints, self-links and duplicate pairs, defaulting
bad colours/kinds, deduping link ids), and clamps sizes and zoom. The suite drives every
block type, the board ink layer and connectors through real DOM events: adding, editing,
markdown rendering, the sticky palette (28 tones across pastel, bright basic, deep contrast
and monochrome groups with dividers and labels, computed backgrounds, WCAG contrast checks
and light-ink styling for dark notes), shape cycling,
freehand drawing directly on the board (pen,
eraser, ink colour, brush size, stroke undo and clear with painted canvas pixels, and
verifying drawing does not pan the board), embeds, database views and row edits, linked
page cards (including title refresh, relinking, unlinking and jumping), slide editing
and keyboard navigation, pointer dragging/resizing with the 3 px drag threshold and
minimum sizes, board panning, wheel pan/zoom around the pointer, zoom buttons, Fit,
selection-bar duplicate/reorder/delete and Ctrl+D / Delete / Esc shortcuts, mode-toggle
cycling, the **Split Canvas** layout (writing editor beside the edgeless board, independent
editor/board actions and shortcuts, both sides refreshing on note switch), image insertion
surviving `pruneImages()`, and the guard that keeps Ctrl+Z in canvas mode from undoing ink
or editor history. A real mouse double-click sent through the browser input protocol
confirms text cards open for editing directly, without pointer capture retargeting the
click away from the block.

Linking coverage: the **↗ Link** toolbar pick/connect flow and Esc cancellation, dragging
a block's **↗** handle with curved preview and target snapping (empty release and
pointercancel cancel cleanly), connector SVG rendering and hit paths, selecting a
connector by its hit path, colour swatches, arrow/line switching, reverse, Unlink button
and Delete key, link selection cleared when selecting a block, edges following blocks as
they move, connectors removed when an endpoint block is deleted, and `cleanCanvas()` link
sanitization/deduping.

It then reloads the page and compares the saved canvas, view, ink strokes, connectors
and note content, checks every block, the ink layer and connector paths render again with
the strokes repainted and arrow/line styles intact, confirms note exports remain
body-only, captures Export all to verify the canvas (including board ink and connectors)
is in the JSON, opens a save via the real file input to verify fresh note ids, remapped
page links (both directions), imported board ink and sanitized/rendered connectors, loads
a legacy note with no canvas field, and round-trips a share link carrying the canvas, ink
and connectors with a self-linked page block remapped to the imported note. It also
reloads in Split Canvas mode and confirms both panes, the remembered mode button and the
rendered board return.

- [x] canvas mode shows the board and hides the editor
- [x] text block is added, edited as rich text, and leaves the note body alone
- [x] sticky notes render markdown, switch tones, and reopen on double-click / Esc
- [x] sticky palette adds pastels, bright basics, contrast shades and monochrome tones with readable styles
- [x] real mouse double-click opens a text block for editing
- [x] shapes cycle geometry, take tones, and edit labels
- [x] freehand drawing works directly on the board with pen, eraser, colour, size, undo and clear
- [x] embed card takes a URL, normalizes it, and shows an inline frame
- [x] database supports table, board and list views plus row edits
- [x] linked page cards show the page, refresh with its title, relink and jump
- [x] slides edit their title/body and present with buttons and keyboard
- [x] dragging moves blocks past a threshold and resizing respects minimums
- [x] panning, wheel zoom around the pointer, zoom buttons and Fit work
- [x] selection bar duplicates, reorders, deletes, and keyboard shortcuts work
- [x] Link tool connects two blocks with a curved arrow and Esc cancels linking
- [x] dragging a block handle previews and creates a link, empty release cancels
- [x] selected links take colour, line/arrow, reverse and delete
- [x] links follow moved blocks and are removed with their endpoints
- [x] canvas editing keeps the note editor and ink undo stacks untouched
- [x] mode toggle cycles write -> draw -> canvas -> write
- [x] split canvas shows the writing editor beside the edgeless board
- [x] split canvas keeps board and editor actions independent
- [x] an image can be added to the canvas and stays out of the note body
- [x] cleanCanvas drops broken blocks and clamps hostile values
- [x] cleanCanvas validates connectors, drops orphans, self-links and duplicates
- [x] canvas mode, active note, blocks and view survive reload
- [x] connectors reload as curved SVG links with styles, direction and hit targets
- [x] all block types and board ink render after reload, including linked page and image
- [x] note exports stay based on the note body, not canvas blocks
- [x] Export all writes the whole canvas inside the save file
- [x] opening an exported save imports the canvas and fresh note ids
- [x] imported connectors are sanitized, deduped and drawn
- [x] opening another note keeps its own remapped page link working
- [x] legacy note without canvas opens in canvas mode with an empty board
- [x] legacy note can add blocks and Fit on an empty board resets the view
- [x] legacy body still shows in Write mode
- [x] share prep builds a canvas note with text, slide, board ink, image, connector and a self-linked page
- [x] share link carries canvas blocks, title and body into a fresh workspace
- [x] self-linked page block is remapped to the imported note
- [x] share link carries connectors with colour, kind and rendering
- [x] split canvas mode restores both panes and renders the board after reload
