"""File import, compact document rendering, favorites and settings round trips."""
import time

from slate_test import build_harness

build_harness()
url = "http://127.0.0.1:18768/tests/harness/index.html?import=%d" % time.time()
new_tab(url)
wait_for_load()

cases = js(r"""(async () => {
  const $ = id => document.getElementById(id);
  const S = window.__slate, body = $('body'), results = [];
  const expect = (condition, message) => { if (!condition) throw new Error(message); };
  const waitFor = async (condition) => {
    const deadline = performance.now() + 3000;
    while (!condition() && performance.now() < deadline) {
      await new Promise(resolve => setTimeout(resolve, 25));
    }
    expect(condition(), 'Timed out waiting for the app');
  };
  const choose = (id, files) => {
    const transfer = new DataTransfer();
    files.forEach(file => transfer.items.add(file));
    $(id).files = transfer.files;
    $(id).dispatchEvent(new Event('change', { bubbles: true }));
  };
  const check = async (name, fn) => {
    try { await fn(); results.push({ name, error: '' }); }
    catch (e) { results.push({ name, error: e.message }); }
  };

  await check('batch import creates formatted notes and leaves existing notes intact', async () => {
    $('search').value = 'no match';
    $('search').dispatchEvent(new Event('input'));
    choose('fileInput', [
      new File(['## Setup\r\n\r\nRun this:\r\n\r\n```sh\r\necho hi\r\n\r\npwd\r\n```\r\n- Done'], 'Guide.md'),
      new File(['<h2>Reference</h2>\n<p><strong>Bold</strong></p><script>ignored</script>' +
                '<pre>  indented  \n\n\nlast</pre>'], 'Reference.html', { type: 'text/html' }),
      new File(['a,b\n1,2'], 'Data.csv'),
      new File(['unsupported'], 'Manual.pdf', { type: 'application/pdf' })
    ]);
    await waitFor(() => $('title').value === 'Guide');
    expect($('search').value === '', 'Search still hides imported notes');
    expect(document.querySelectorAll('.note-item').length === 4, 'Unexpected note count');
    expect(body.querySelector('[data-t="h2"]').textContent === 'Setup', 'Heading was not rendered');
    expect(body.querySelectorAll('[data-t="code"]').length === 3, 'Code lost its blank line');
    expect(body.querySelector('[data-code-line="3"]').textContent === 'pwd', 'Code numbers are incorrect');
    const heading = body.querySelector('[data-t="h2"]');
    expect(heading.nextElementSibling.offsetHeight < 16, 'Markdown separator renders as a full blank line');
    expect($('toast').textContent.includes('1 skipped'), 'Unsupported file was not reported');
    document.querySelector('[aria-label="Open Reference"]').click();
    expect(body.querySelector('strong').textContent === 'Bold', 'HTML formatting was lost');
    expect(!body.textContent.includes('ignored'), 'Script content was imported');
    expect(Array.from(body.querySelectorAll('[data-t="code"]'), line => line.textContent)
      .join('\n') === '  indented  \n\n\nlast', 'HTML import changed whitespace in a code block');
    document.querySelector('[aria-label="Open Data"]').click();
    expect(body.querySelector('[data-t="code"]').textContent === 'a,b', 'CSV should remain editable text');
  });

  await check('file inserted into the current note is one undo step', async () => {
    $('newBtn').click();
    const originalId = S.activeNote().id;
    body.focus();
    S.setCaretOffset(body.firstElementChild, 0);
    document.execCommand('insertText', false, 'Existing paragraph');
    S.flushEditorHistory('type');
    choose('bodyFileInput', [new File(['## Inline\n- One'], 'insert.md')]);
    await waitFor(() => body.textContent.includes('Inline'));
    expect(S.activeNote().id === originalId, 'Import opened a different note');
    expect(body.querySelectorAll('[data-t="h2"], [data-t="ul"]').length === 2, 'Insert lost Markdown structure');
    expect(S.undoEditorPaste() && S.serializeEditor() === 'Existing paragraph', 'Undo did not remove the whole insert');
  });

  await check('favorites and settings persist with the note and device', () => {
    document.querySelector('[aria-label="Open Guide"]').click();
    $('favoriteBtn').click();
    expect(document.querySelector('.favorite-link').textContent.includes('Guide'), 'Favorite did not appear');
    $('themeBtn').click();
    expect($('themePop').open, 'Settings did not open');
    document.querySelector('[data-theme-set="system"]').click();
    document.querySelector('[data-setting="sidebarTexture"]').click();
    document.querySelector('[data-settings-section="editor"]').click();
    const font = document.querySelector('[data-setting="font"]');
    font.value = 'serif';
    font.dispatchEvent(new Event('change', { bubbles: true }));
    document.querySelector('[data-setting="spellcheck"]').click();
    expect(!body.spellcheck, 'Spellcheck control did not apply');
    $('settingsClose').click();
    expect(!$('themePop').open, 'Settings did not close');
    document.dispatchEvent(new KeyboardEvent('keydown', { key: 's', ctrlKey: true }));
  });
  return results;
})()""")

goto_url(url + "&reload=1")
wait_for_load()
reloaded = js("""(() => {
  const root = document.documentElement;
  return localStorage.getItem('slate.theme') === 'system' &&
    root.dataset.editorFont === 'serif' && root.dataset.sidebarTexture === 'on' &&
    !document.getElementById('body').spellcheck &&
    document.querySelector('.favorite-link')?.textContent.includes('Guide') &&
    document.getElementById('title').value === 'Guide';
})()""")
cases.append({"name": "preferences and favorites survive reload", "error": "" if reloaded else "State missing after reload"})
for case in cases:
    error = case["error"]
    print(f"FAIL {case['name']}: {error}" if error else f"PASS {case['name']}")
passed = sum(not case["error"] for case in cases)
print(f"IMPORT & SETTINGS {passed}/{len(cases)} passed")
raise SystemExit(passed != len(cases))
