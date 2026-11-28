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
  flushEditorHistory, resetEditorHistory, selectNote,
  getEditorHistory: () => ({ undo: editorUndo.length, redo: editorRedo.length, pasting })
};
"""

def build_harness():
    src = SRC.read_text()
    marker = "\n})();\n"
    if src.count(marker) != 1:
        raise SystemExit("expected exactly one IIFE close in index.html")
    out = src.replace(marker, HOOK + marker)
    HARNESS_DIR.mkdir(parents=True, exist_ok=True)
    (HARNESS_DIR / "index.html").write_text(out)
    return out

if __name__ == "__main__":
    build_harness()
    print("harness written:", HARNESS_DIR / "index.html")
