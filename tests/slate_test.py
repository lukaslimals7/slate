"""Regenerate a browser-testable copy of Slate and run the paste regression suite.

Run from Hermes with:
    exec(open('/home/lukas/Desktop/apps/slate/tests/browser_harness.py').read())

The copy adds one hook inside the app's IIFE so the suite can read the same
serialize/render functions the app uses. The shipped index.html stays untouched.
"""
from pathlib import Path

ROOT = Path("/home/lukas/Desktop/apps/slate")
SRC = ROOT / "index.html"
HARNESS_DIR = ROOT / "tests" / "harness"

HOOK = """
/* TEST HOOK (injected by tests/slate_test.py, never shipped) */
window.__slate = {
  renderEditor, serializeEditor, setBlockType, activeNote, blocksOf,
  blockType, commitEditor, pastePlain, blockOfCaret, caretOffset, setCaretOffset,
  editorSnapshot, editorSignature, undoEditorPaste, redoEditorPaste,
  flushEditorHistory, resetEditorHistory, selectNote, moveEditorBlock,
  noteDoc, docMarkdown, docPlain, parseInline, buildPdf, buildDocx, rasterize, canvasBytes,
  buildHtml, htmlRuns, formatSelection, insertDivider, applyInline, syncInline,
  insertStructured, insertEmoji, tableText, parseTableRows, addTableRow, addTableCol,
  embedSrc, plainBody, makeBlock, attachToNote, insertImageAtCaret,
  /* groups: folders in the note pane */
  groupsState: () => ({
    groups: groups.map(g => ({ id: g.id, name: g.name, parent: g.parent || null, collapsed: !!g.collapsed })),
    notes: notes.map(n => ({ id: n.id, title: n.title, group: n.group || null }))
  }),
  addGroup, renameGroup, deleteGroup, moveNoteToGroup, moveGroupTo, groupPath, groupNoteCount,
  applyDrop, startGroupEdit, commitGroupEdit, renderList,
  /* edgeless canvas */
  cleanCanvas, renderBoard, addBoardItem, editBoardItem, selectedBoardItem,
  deleteSelectedBoardItem, duplicateSelectedBoardItem, moveBoardItem, fitBoard,
  zoomBoardBy, openSlides, closeSlides, stepSlides, slideItems, attachBoardImage,
  addBoardLink, selectBoardLink, selectedBoardLink, deleteSelectedBoardLink,
  setBoardLinkMode, boardItemAtWorld, cleanBoardLinks,
  applyMode, currentMode,
  packNote, unpackNote,
  boardState: () => { const n = activeNote(); return n && n.canvas ? JSON.parse(JSON.stringify(n.canvas)) : null; },
  boardUi: () => ({ selectedId, editingId, selectedLinkId, boardLinkMode, boardLinkPick, boardLinkDragging: !!boardLinkDrag, slidePos, slideshowOpen: !$("slideshow").hidden }),
  __testReset: () => { if (typeof blockDrag !== "undefined" && blockDrag) endBlockDrag(); boardInk = null; boardPen = false; boardLinkDrag = null; boardLinkMode = false; boardLinkPick = null; selectedLinkId = null; boardLinkClickBlocked = false; boardDraw.color = COLORS[0]; boardDraw.size = 2.4; boardDraw.erase = false; if (boardEl) boardEl.classList.remove("ink-on", "link-on", "link-dragging"); const lbtn = $("boardLink"); if (lbtn) { lbtn.classList.remove("on"); lbtn.setAttribute("aria-pressed", "false"); } const bhint = $("boardHint"); if (bhint) bhint.textContent = BOARD_HINT_DEFAULT; document.querySelectorAll(".board-item.link-source, .board-item.link-target").forEach(el => el.classList.remove("link-source", "link-target")); renderInkTools(); groups = []; notes = notes.slice(0, 1).map(n => { Object.assign(n, { group: null }); n.canvas = cleanCanvas(); return n; }); activeId = notes[0].id; selectedId = null; editingId = null; renderList(); if (currentMode() === "canvas") renderBoard(); },
  getEditorHistory: () => ({ undo: editorUndo.length, redo: editorRedo.length, pasting, undoBytes: Math.round(editorUndoBytes() / 1048576), undoLimit: UNDO_LIMIT, undoBudget: UNDO_BYTE_BUDGET }),
  /* the real paste path, with the same batching flags, so measurements reflect it */
  pasteTest: (text, literal) => { pasting = true; try {
    pastePlain(text, literal);
    flushEditorHistory("paste");
    editorWatcherLast = editorSnapshot();
  } finally { pasting = false; } }
};
"""

def build_harness():
    src = SRC.read_text()
    marker = "\n})();\n"
    # the app IIFE closes last; other IIFEs (e.g. lookup tables) may close earlier
    at = src.rfind(marker)
    if at == -1:
        raise SystemExit("no IIFE close found in index.html")
    out = src[:at] + HOOK + src[at:]
    HARNESS_DIR.mkdir(parents=True, exist_ok=True)
    (HARNESS_DIR / "index.html").write_text(out)
    return out

if __name__ == "__main__":
    build_harness()
    print("harness written:", HARNESS_DIR / "index.html")
