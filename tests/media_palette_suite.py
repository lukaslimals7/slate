"""Slash commands, YouTube cards, and the note/canvas PDF workflow."""
import time

from slate_test import build_harness

build_harness()
url = f"http://127.0.0.1:18768/tests/harness/index.html?media={time.time_ns()}"
cdp("Network.enable")
cdp("Network.setBlockedURLs", urls=["*youtube.com/*", "*ytimg.com/*"])
new_tab(url)
wait_for_load()

results = js(r"""(async () => {
  const $ = id => document.getElementById(id);
  const S = window.__slate, body = $('body'), results = [];
  const expect = (ok, message) => { if (!ok) throw new Error(message); };
  const waitFor = async (condition) => {
    const deadline = performance.now() + 4000;
    while (!condition() && performance.now() < deadline) await new Promise(r => setTimeout(r, 20));
    expect(condition(), 'Timed out waiting for the app');
  };
  const check = async (name, fn) => {
    try { await fn(); results.push({ name, error: '' }); }
    catch (err) { results.push({ name, error: err.message }); }
  };
  const choose = (input, file) => {
    const data = new DataTransfer();
    data.items.add(file);
    $(input).files = data.files;
    $(input).dispatchEvent(new Event('change', { bubbles: true }));
  };
  const slash = (name, line = body.lastElementChild) => {
    body.focus();
    S.setCaretOffset(line, line.textContent.length);
    line.dispatchEvent(new KeyboardEvent('keydown', { key: '/', bubbles: true, cancelable: true }));
    const option = [...$('slashList').querySelectorAll('button')].find(el => el.querySelector('.lbl').textContent === name);
    expect(option && $('slashMenu').classList.contains('show'), 'Missing command: ' + name);
    option.click();
  };
  const action = (menu, name) => {
    const button = [...$(menu).querySelectorAll('button')].find(el => el.lastElementChild.textContent === name);
    expect(button, 'Missing attachment action: ' + name);
    button.click();
  };
  const pdfBytes = S.buildPdf({ title: 'Slate attachment test', blocks: [] }, []);
  const pdf = new File([pdfBytes], 'Receipt.pdf', { type: 'application/pdf' });
  let documentId, canvasFileId;

  await check('alignment, underline and to-do commands round-trip through the editor', () => {
    S.renderEditor('Working text\n\n');
    slash('Align center', body.firstElementChild);
    expect(body.firstElementChild.dataset.align === 'center', 'Alignment was not applied');
    slash('Underline', body.firstElementChild);
    expect(body.firstElementChild.querySelector('u')?.textContent === 'Working text', 'Text was not underlined');
    slash('To-do list');
    body.querySelector('.task-check').click();
    const saved = S.serializeEditor();
    expect(saved.includes('@[align:center] ++Working text++') && saved.includes('- [x]'), 'Formatting did not serialize');
    S.renderEditor(saved);
    expect(body.firstElementChild.querySelector('u') && body.querySelector('.task-check').getAttribute('aria-checked') === 'true',
      'Formatting did not survive reopening');
  });

  await check('New Doc and Linked Doc insert navigable references', () => {
    $('newBtn').click();
    const original = S.activeNote();
    slash('New Doc');
    const created = S.activeNote();
    expect(created.id !== original.id && original.body.includes(`@[note](${created.id})`), 'New Doc was not linked');
    slash('Linked Doc');
    const option = $('pagePop').querySelector('button');
    expect(option, 'The document picker is empty');
    option.click();
    body.querySelector('[data-open-note]').click();
    expect(S.activeNote().id === original.id, 'Linked Doc did not open the target note');
  });

  await check('YouTube paste builds a branded preview and keeps the original URL', () => {
    $('newBtn').click();
    const video = 'https://m.youtube.com/watch?t=4&v=SlateTest01';
    body.focus();
    S.setCaretOffset(body.firstElementChild, 0);
    const dt = new DataTransfer();
    dt.setData('text/plain', video);
    body.dispatchEvent(new ClipboardEvent('paste', { clipboardData: dt, bubbles: true, cancelable: true }));
    const card = body.querySelector('.video-card');
    expect(card?.querySelector('.youtube-icon'), 'Missing YouTube icon');
    expect(card.querySelector('img').src.includes('/SlateTest01/'), 'Wrong thumbnail URL');
    expect(card.querySelector('.embed-go').href === video && !card.querySelector('iframe'), 'Preview lost the URL or loaded a player immediately');
  });

  await check('note PDF opens original bytes, can be duplicated, and can be deleted with undo', async () => {
    $('newBtn').click();
    documentId = S.activeNote().id;
    slash('PDF');
    choose('attachmentInput', pdf);
    await waitFor(() => body.querySelector('.file-name')?.textContent === 'Receipt.pdf');
    body.querySelector('[data-file-open]').click();
    await waitFor(() => $('fileViewer').open);
    const blob = await (await fetch($('fileViewerFrame').src)).blob();
    expect(blob.type === 'application/pdf' && blob.size === pdf.size, 'The original PDF was not loaded');
    action('fileViewerActions', 'Duplicate');
    expect(body.querySelectorAll('.file-card').length === 2, 'PDF did not duplicate');
    action('fileViewerActions', 'Delete');
    expect(!$('fileViewer').open && body.querySelectorAll('.file-card').length === 1, 'PDF did not delete from the preview');
    expect(S.undoEditorPaste() && body.querySelectorAll('.file-card').length === 2, 'PDF deletion was not undoable');
  });

  await check('canvas PDF opens from its card and remains available in a portable backup', async () => {
    S.applyMode('canvas');
    document.querySelector('#boardTools [data-add="file"]').click();
    choose('attachmentInput', pdf);
    await waitFor(() => $('boardWorld').querySelector('.file-name')?.textContent === 'Receipt.pdf');
    canvasFileId = S.boardState().items.find(item => item.type === 'file').fileId;
    $('boardWorld').querySelector('[data-file-open]').click();
    await waitFor(() => $('fileViewer').open);
    expect($('fileViewerName').textContent === 'Receipt.pdf', 'Wrong canvas PDF opened');
    $('fileViewerClose').click();
    let exportBlob;
    const createObjectUrl = URL.createObjectURL;
    URL.createObjectURL = function (blob) {
      if (blob.type === 'application/json') exportBlob = blob;
      return createObjectUrl.call(this, blob);
    };
    try {
      $('exportAllBtn').click();
      await waitFor(() => exportBlob);
    } finally { URL.createObjectURL = createObjectUrl; }
    const backup = JSON.parse(await exportBlob.text());
    expect(backup.files?.length === 2 && backup.files.every(file => file.bytes && file.name === 'Receipt.pdf'),
      'Backup is missing attached bytes or duplicated the same blob');
    const confirm = window.confirm;
    window.confirm = () => true;
    try {
      choose('openSaveInput', new File([exportBlob], 'backup.json', { type: 'application/json' }));
      await waitFor(() => S.activeNote().id !== documentId);
    } finally { window.confirm = confirm; }
    S.applyMode('canvas');
    await waitFor(() => $('boardWorld').querySelector('.file-name')?.textContent === 'Receipt.pdf');
    expect(S.boardState().items.find(item => item.type === 'file').fileId !== canvasFileId, 'Restore reused the original attachment ID');
  });
  return results;
})()""")

goto_url(url + "&reload=1")
wait_for_load()
reloaded = js(r"""(async () => {
  const world = document.getElementById('boardWorld');
  const deadline = performance.now() + 3000;
  while (world.querySelector('.file-name')?.textContent !== 'Receipt.pdf' && performance.now() < deadline) {
    await new Promise(resolve => setTimeout(resolve, 20));
  }
  const button = world.querySelector('[data-file-open]');
  if (!button || button.disabled) return false;
  button.click();
  const viewer = document.getElementById('fileViewer');
  while (!viewer.open && performance.now() < deadline) await new Promise(resolve => setTimeout(resolve, 20));
  return viewer.open && document.getElementById('fileViewerName').textContent === 'Receipt.pdf';
})()""")
results.append({"name": "canvas PDF reopens after reload", "error": "" if reloaded else "Restored PDF could not be opened"})
removed = reloaded and js(r"""(() => {
  const viewer = document.getElementById('fileViewer');
  const remove = [...document.getElementById('fileViewerActions').querySelectorAll('button')]
    .find(button => button.lastElementChild.textContent === 'Delete');
  remove?.click();
  return !viewer.open && !window.__slate.boardState().items.some(item => item.type === 'file');
})()""")
results.append({"name": "deleting a PDF from the viewer removes its canvas block", "error": "" if removed else "Canvas PDF was not removed"})
for result in results:
    error = result["error"]
    print(f"FAIL {result['name']}: {error}" if error else f"PASS {result['name']}")
passed = sum(not result["error"] for result in results)
print(f"MEDIA & PALETTE {passed}/{len(results)} passed")
raise SystemExit(passed != len(results))
