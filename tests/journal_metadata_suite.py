"""Journal navigation, emoji placement, tag filtering and metadata persistence."""
import time

from slate_test import build_harness

build_harness()
url = f"http://127.0.0.1:18768/tests/harness/index.html?journal={time.time_ns()}"
new_tab(url)
wait_for_load()

results = js(r"""(async () => {
  const $ = id => document.getElementById(id);
  const S = window.__slate, results = [];
  const expect = (condition, message) => { if (!condition) throw new Error(message); };
  const check = async (name, fn) => {
    try { await fn(); results.push({ name, error: '' }); }
    catch (e) { results.push({ name, error: e.message }); }
  };
  const setInput = (input, value) => {
    input.value = value;
    input.dispatchEvent(new Event('input', { bubbles: true }));
  };
  const tag = (name) => {
    $('addTagBtn').click();
    setInput($('tagInput'), name);
    $('tagForm').dispatchEvent(new Event('submit', { cancelable: true }));
  };
  const emoji = (name) => {
    setInput($('emojiSearch'), name);
    const choice = $('emojiGrid').querySelector('button');
    expect(choice, 'Emoji filter produced no results');
    choice.click();
  };
  const noteRows = () => Array.from(document.querySelectorAll('.note-item'));
  let journalId, journalDate;

  await check('week navigation opens one durable entry per local date', () => {
    $('journalsBtn').click();
    journalId = S.activeNote().id;
    journalDate = S.activeNote().journalDate;
    expect(journalDate === $('journalDays').querySelector('[aria-current="date"]').dataset.date,
      'Today did not use the local calendar date');
    expect($('journalDays').children.length === 7 && !$('journalBar').hidden, 'Journal week is missing');
    S.renderEditor('Journal draft');
    S.commitEditor();
    const count = noteRows().length;
    $('journalPrev').click();
    expect(noteRows().length === count, 'Browsing a week created empty notes');
    const previous = $('journalDays').lastElementChild;
    const priorDate = previous.dataset.date;
    previous.click();
    expect(journalDate !== priorDate && S.activeNote().journalDate === priorDate, 'Selected day did not open');
    $('journalToday').click();
    expect(S.activeNote().id === journalId && S.serializeEditor() === 'Journal draft', 'Today duplicated or lost its entry');
    expect(noteRows().length === count + 1, 'Opening two dates created an unexpected number of entries');
  });

  await check('picker sets an icon and inserts emoji in both titles and headings', () => {
    setInput($('title'), 'Daily idea');
    $('title').setSelectionRange(0, 0);
    $('noteIconBtn').click();
    emoji('notebook');
    expect(S.activeNote().icon === '📓' && document.querySelector('.note-item.active .t').dataset.icon === '📓',
      'Icon did not appear in the title bar and note list');
    $('noteIconBtn').click();
    document.querySelector('[data-emoji-mode="title"]').click();
    emoji('rocket');
    expect(S.activeNote().title === '🚀Daily idea', 'Title did not receive emoji at its caret');
    S.renderEditor('## Journal draft');
    const heading = $('body').querySelector('[data-t="h2"]');
    $('body').focus();
    S.setCaretOffset(heading, 'Journal draft'.length);
    $('emojiBtn').click();
    emoji('sparkles');
    expect(S.serializeEditor().includes('## Journal draft✨'), 'Heading lost the caret or formatting');
  });

  await check('tags are reusable, case insensitive, removable and searchable', () => {
    tag('Project Log');
    tag('project log');
    expect(S.activeNote().tags.join(',') === 'Project Log', 'Duplicate case variant was added');
    tag('Temporary');
    $('noteTags').querySelector('[aria-label="Remove tag Temporary"]').click();
    expect(S.activeNote().tags.length === 1, 'Removing a tag did not update the note');
    $('newBtn').click();
    expect($('journalBar').hidden && !S.activeNote().journalDate, 'Regular notes inherited the journal');
    setInput($('title'), 'Planning');
    $('addTagBtn').click();
    setInput($('tagInput'), 'project');
    $('tagResults').querySelector('button').click();
    expect(S.activeNote().tags[0] === 'Project Log', 'Existing tag could not be reused');
    document.querySelector('.tag-nav button').click();
    expect(noteRows().length === 2, 'Tag filtering included unrelated notes');
    setInput($('search'), 'Planning');
    expect(noteRows().length === 1, 'Tag and text search did not combine');
    $('allNotesBtn').click();
    expect(noteRows().length === 4, 'All notes did not clear the filters');
  });

  await check('links and backup imports retain metadata without duplicating a diary date', async () => {
    $('journalsBtn').click();
    const note = S.activeNote();
    const copied = await S.unpackNote(await S.packNote(note));
    expect(copied.icon === '📓' && copied.tags[0] === 'Project Log' && copied.journalDate === journalDate,
      'Share link lost metadata');
    const transfer = new DataTransfer();
    const file = new File([JSON.stringify({ app: 'slate', notes: [
      { ...note, title: 'Imported copy of the day' }
    ] })], 'backup.json', { type: 'application/json' });
    transfer.items.add(file);
    $('fileInput').files = transfer.files;
    $('fileInput').dispatchEvent(new Event('change', { bubbles: true }));
    const deadline = performance.now() + 3000;
    while ($('title').value !== 'Imported copy of the day' && performance.now() < deadline) {
      await new Promise(resolve => setTimeout(resolve, 25));
    }
    expect(S.activeNote().title === 'Imported copy of the day', 'Backup note did not import');
    expect(S.activeNote().icon === note.icon && S.activeNote().tags[0] === 'Project Log' &&
      S.activeNote().body === note.body && !S.activeNote().journalDate,
      'Duplicate-date backup lost content or claimed an occupied date');
    $('journalsBtn').click();
    expect(S.activeNote().id === journalId, 'Backup displaced the original journal');
    document.dispatchEvent(new KeyboardEvent('keydown', { key: 's', ctrlKey: true }));
  });
  return results;
})()""")

goto_url(url + "&reload=1")
wait_for_load()
reloaded = js("""(() => {
  const note = window.__slate.activeNote();
  return note.title === '🚀Daily idea' && note.icon === '📓' && note.tags[0] === 'Project Log' &&
    !!note.journalDate && note.body.includes('## Journal draft✨') &&
    !document.getElementById('journalBar').hidden;
})()""")
results.append({"name": "journal, title, heading, icon and tags survive reload", "error": "" if reloaded else "State missing after reload"})
for result in results:
    error = result["error"]
    print(f"FAIL {result['name']}: {error}" if error else f"PASS {result['name']}")
passed = sum(not result["error"] for result in results)
print(f"JOURNAL & METADATA {passed}/{len(results)} passed")
raise SystemExit(passed != len(results))
