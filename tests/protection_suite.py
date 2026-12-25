"""Browser regression checks for workspace encryption and encrypted imports."""
import json
import time

from slate_test import build_harness

build_harness()
path = f"/tests/harness/index.html?protection={time.time_ns()}"
url = "http://127.0.0.1:18768" + path
password = "a throwaway test passphrase"

helpers = r"""
const $ = id => document.getElementById(id), S = window.__slate;
const expect = (value, message) => { if (!value) throw new Error(message); };
const wait = async (fn) => {
  const end = performance.now() + 6000;
  while (!fn() && performance.now() < end) await new Promise(r => setTimeout(r, 20));
  expect(fn(), 'Timed out waiting for Slate');
};
const choose = (id, file) => {
  const data = new DataTransfer();
  data.items.add(file);
  $(id).files = data.files;
  $(id).dispatchEvent(new Event('change', { bubbles: true }));
};
const submit = (value, repeat = '') => {
  $('vaultPassword').value = value;
  $('vaultPasswordRepeat').value = repeat;
  $('passwordForm').requestSubmit();
};
const save = () => document.dispatchEvent(new KeyboardEvent('keydown', { key: 's', ctrlKey: true }));
const readDb = (store) => new Promise((resolve, reject) => {
  const request = indexedDB.open('slate-attachments');
  request.onerror = () => reject(request.error);
  request.onsuccess = () => {
    const db = request.result;
    const query = db.transaction(store).objectStore(store).getAll();
    query.onsuccess = () => { db.close(); resolve(query.result); };
    query.onerror = () => { db.close(); reject(query.error); };
  };
});
"""


def check(script, **values):
    declarations = "\n".join(f"const {name} = {json.dumps(value)};" for name, value in values.items())
    return js("(async () => {\n" + declarations + helpers + script + "\n})()")


new_tab(url)
wait_for_load()
archive = check(r"""
  const title = $('title');
  title.value = 'Private meeting title';
  title.dispatchEvent(new Event('input', { bubbles: true }));
  const group = S.addGroup('Confidential folder', null);
  S.moveNoteToGroup(S.activeNote().id, group.id);
  S.renderEditor('Private meeting text');
  S.commitEditor();
  const bytes = S.buildPdf({ title: 'private attachment PDF', blocks: [] }, []);
  choose('bodyFileInput', new File([bytes], 'private.pdf', { type: 'application/pdf' }));
  await wait(() => $('body').querySelector('.file-name')?.textContent === 'private.pdf');
  expect(localStorage.getItem('slate.notes.v1').includes('Private meeting text'), 'Plain save did not seed correctly');
  expect((await readDb('files'))[0].name === 'private.pdf', 'Plain attachment was not seeded');

  $('themeBtn').click();
  document.querySelector('[data-settings-section="privacy"]').click();
  $('privacyEnable').click();
  submit(password, password);
  await wait(() => ! $('passwordDialog').open);
  $('settingsClose').click();
  expect(localStorage.getItem('slate.protection.v1') === 'on', 'Protection was not enabled');
  for (const key of ['slate.notes.v1', 'slate.groups.v1', 'slate.open.v1']) {
    expect(localStorage.getItem(key) === null, `Plaintext remains under ${key}`);
  }
  const [file] = await readDb('files');
  expect(!file.name && !file.blob && file.data.cipher instanceof ArrayBuffer, 'Plain attachment survived migration');
  const [before] = await readDb('vault');
  expect(before.cipher instanceof ArrayBuffer && !before.notes, 'Workspace was not stored as ciphertext');

  S.renderEditor(S.activeNote().body + '\nSaved after encryption');
  S.commitEditor();
  save();
  await wait(() => $('saved').textContent === 'Saved · encrypted');
  const [after] = await readDb('vault');
  expect(after.revision > before.revision && String(after.iv) !== String(before.iv), 'Save reused the original encrypted state');
  expect($('shareBtn').hidden, 'Plain share link is available');
  $('exportBtn').click();
  expect($('xmenu').textContent.includes('Encrypted note') && !$('xmenu').textContent.includes('Copy as markdown'),
    'Note export still offers plaintext');
  let blob, name;
  const create = URL.createObjectURL, click = HTMLAnchorElement.prototype.click;
  URL.createObjectURL = function (value) { blob = value; return create.call(this, value); };
  HTMLAnchorElement.prototype.click = function () { name = this.download; };
  try {
    $('exportAllBtn').click();
    await wait(() => blob && name);
  } finally {
    URL.createObjectURL = create;
    HTMLAnchorElement.prototype.click = click;
  }
  const text = await blob.text();
  expect(name.endsWith('.slate') && JSON.parse(text).app === 'slate-encrypted', 'Export was not encrypted');
  expect(!/Private meeting|private\.pdf|Saved after encryption/.test(text), 'Export leaked plaintext');
  return text;
""", password=password)
print("PASS enabling protection migrates notes and PDF; later saves and exports are encrypted")

goto_url(url + "&reload=1")
wait_for_load()
check(r"""
  await wait(() => $('passwordDialog').open);
  expect($('app').hidden && $('title').value === '', 'The locked app displayed the note');
  submit('incorrect test password');
  await wait(() => $('passwordError').textContent.includes('Wrong password'));
  expect($('app').hidden && !S.activeNote(), 'The wrong password opened notes');
  submit(password);
  await wait(() => !$('app').hidden && $('title').value === 'Private meeting title');
  expect(S.activeNote().body.includes('Saved after encryption'), 'The newest encrypted edit was lost');
  await wait(() => $('body').querySelector('.file-name')?.textContent === 'private.pdf');
  $('body').querySelector('[data-file-open]').click();
  await wait(() => $('fileViewer').open);
  const pdf = await (await fetch($('fileViewerFrame').src)).blob();
  expect(pdf.type === 'application/pdf' && (await pdf.slice(0, 5).text()) === '%PDF-', 'Attachment did not decrypt');
  return true;
""", password=password)
print("PASS reload requires the correct password and decrypts the latest notes and PDF")

check(r"""
  $('fileViewerClose').click();
  $('themeBtn').click();
  document.querySelector('[data-settings-section="privacy"]').click();
  const toggle = $('privacyEnable');
  expect(toggle.getAttribute('aria-checked') === 'true', 'The switch does not show protection is on');
  toggle.click();
  submit('incorrect test password');
  await wait(() => $('passwordError').textContent.includes('Wrong password'));
  expect(toggle.getAttribute('aria-checked') === 'true' && localStorage.getItem('slate.protection.v1') === 'on',
    'Wrong password disabled protection');

  const setItem = Storage.prototype.setItem;
  Storage.prototype.setItem = function (key, value) {
    if (key === 'slate.groups.v1') throw new DOMException('Test quota', 'QuotaExceededError');
    setItem.call(this, key, value);
  };
  try {
    submit(password);
    await wait(() => $('passwordError').textContent.includes('Protection is still on'));
  } finally { Storage.prototype.setItem = setItem; }
  expect(localStorage.getItem('slate.protection.v1') === 'on' && !localStorage.getItem('slate.notes.v1'),
    'Failed conversion left plaintext or changed protection');
  expect((await readDb('vault')).length === 1 && (await readDb('files'))[0].data.cipher,
    'Failed conversion discarded encrypted data');
  $('passwordCancel').click();
  expect(toggle.getAttribute('aria-checked') === 'true', 'Cancelling changed the switch');

  toggle.click();
  submit(password);
  await wait(() => !$('passwordDialog').open && toggle.getAttribute('aria-checked') === 'false');
  expect(!localStorage.getItem('slate.protection.v1') && $('lockBtn').hidden && !$('shareBtn').hidden,
    'Turning off protection did not restore the normal workspace controls');
  expect(localStorage.getItem('slate.notes.v1').includes('Saved after encryption'), 'The latest notes were not saved in plain storage');
  expect(localStorage.getItem('slate.groups.v1').includes('Confidential folder'), 'The group was lost');
  expect((await readDb('vault')).length === 0, 'The retired encrypted workspace still exists');
  const [file] = await readDb('files');
  expect(file.name === 'private.pdf' && file.blob.type === 'application/pdf' && !file.data, 'The attachment was not decrypted');

  $('settingsClose').click();
  $('exportBtn').click();
  expect($('xmenu').textContent.includes('Copy as markdown') && !$('xmenu').textContent.includes('Encrypted note'),
    'Regular export formats did not return');
  return true;
""", password=password)
print("PASS disabling requires the password, rolls back failed conversion, and restores regular exports")

goto_url(url + "&unprotected=1")
wait_for_load()
check(r"""
  expect(!$('passwordDialog').open && !$('app').hidden && $('title').value === 'Private meeting title',
    'Slate did not reopen without a password');
  await wait(() => $('body').querySelector('.file-name')?.textContent === 'private.pdf');
  $('body').querySelector('[data-file-open]').click();
  await wait(() => $('fileViewer').open);
  return true;
""")
print("PASS disabling protection survives reload with notes and attachments intact")

goto_url("http://127.0.0.1:18769" + path)
wait_for_load()
check(r"""
  const original = S.groupsState().notes.length;
  choose('fileInput', new File([archive], 'test.slate', { type: 'application/json' }));
  await wait(() => $('passwordDialog').open);
  submit('incorrect test password');
  await wait(() => $('passwordError').textContent.includes('Wrong password'));
  expect(S.groupsState().notes.length === original && !localStorage.getItem('slate.protection.v1'), 'Wrong password changed the workspace');
  submit(password);
  await wait(() => $('title').value === 'Private meeting title' && $('saved').textContent === 'Saved · encrypted');
  expect(S.groupsState().notes.length === original + 1, 'Imported note was not added');
  expect(localStorage.getItem('slate.protection.v1') === 'on' && !localStorage.getItem('slate.notes.v1'), 'Import saved decrypted notes as plaintext');
  await wait(() => $('body').querySelector('.file-name')?.textContent === 'private.pdf');
  return true;
""", password=password, archive=archive)
print("PASS an encrypted import requires its password and protects a fresh workspace")
print("PROTECTION 5/5 passed")
