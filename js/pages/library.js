// The learner's own books and subtitles. Files stay in IndexedDB on this device. Only a random id and the reading
// position go into the shared state (which the learner may sync), never a title or a line of the text.
import { S, h, fill, icon, btn, chip, toast, emptyCard, sheet, track, accentChip, addMine, showWord, srs, wordKey, go, onLeave, pageState, savePage } from '../core.js';
import * as data from '../data.js';
import { prose, shadowLine } from './listening.js';
import { BASIC } from '../basic-words.js';

/* -------------------------------------------------------------- IndexedDB */

let opening;
const database = () => (opening ||= new Promise((ok, fail) => {
  const r = indexedDB.open('f180-library', 1);
  r.onupgradeneeded = () => { r.result.createObjectStore('files', { keyPath: 'id' }); r.result.createObjectStore('info', { keyPath: 'id' }); };
  r.onsuccess = () => ok(r.result);
  r.onerror = () => { opening = null; fail(r.error); };
}));
async function run(mode, work) {
  const db = await database();
  return new Promise((ok, fail) => {
    const tx = db.transaction(['files', 'info'], mode);
    const r = work(tx.objectStore('files'), tx.objectStore('info'));
    tx.oncomplete = () => ok(r?.result);
    tx.onerror = tx.onabort = () => fail(tx.error);
  });
}
const allInfo = () => run('readonly', (_, info) => info.getAll());
const getFile = id => run('readonly', files => files.get(id));
const remove = id => run('readwrite', (files, info) => { files.delete(id); info.delete(id); });
/** `info` is a light copy without the text, so that the list opens fast. */
const put = file => run('readwrite', (files, info) => {
  const { chapters, lines, ...light } = file;
  files.put(file);
  info.put({ ...light, count: (chapters || lines).length });
});

const size = n => (n < 1e6 ? `${Math.max(1, Math.round(n / 1000))} KB` : `${(n / 1e6).toFixed(1)} MB`);
const position = id => ((pageState('library').at ||= {})[id] ||= {});

/* ---------------------------------------------------------------- Parsers */

const LIMIT = 60e6, PART = 3000; // bytes in a file, words in one part of a chapter
const countWords = t => (t.match(/\S+/g) || []).length;

function decode(buffer) {
  const b = new Uint8Array(buffer);
  if (b[0] === 0xff && b[1] === 0xfe) return new TextDecoder('utf-16le').decode(b);
  if (b[0] === 0xfe && b[1] === 0xff) return new TextDecoder('utf-16be').decode(b);
  try { return new TextDecoder('utf-8', { fatal: true }).decode(b); } catch { return new TextDecoder('windows-1252').decode(b); }
}

/** Cut long chapters into parts at paragraph ends. */
function parts(chapters) {
  return chapters.flatMap(({ title, text }) => {
    const out = [];
    let now = [], n = 0;
    for (const p of text.split(/\n\s*\n/).filter(s => s.trim())) {
      now.push(p.trim());
      n += countWords(p);
      if (n >= PART) { out.push(now.join('\n\n')); now = []; n = 0; }
    }
    if (now.length) { if (out.length && n < 300) out[out.length - 1] += `\n\n${now.join('\n\n')}`; else out.push(now.join('\n\n')); }
    return out.map((t, i) => ({ title: out.length > 1 ? `${title} (${i + 1} of ${out.length})` : title, text: t }));
  });
}

const HEADING = /^[ \t]*((?:chapter|part|book|letter|stave|act)[ \t]+(?:[ivxlcdm]+|\d+|one|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve|the [a-z]+)\b[^\n]{0,70}|prologue|epilogue|introduction|preface)[ \t]*$/gim;

export function parseText(raw) {
  let text = raw.replace(/^\ufeff/, '').replace(/\r\n?/g, '\n');
  // Project Gutenberg files: leave out the licence around the book.
  text = text.replace(/^[\s\S]*?\*\*\* ?START OF [^\n]*\*\*\*/i, '').replace(/\*\*\* ?END OF [\s\S]*$/i, '').trim();
  // Files with one paragraph on each line and no empty lines between them.
  if (!/\n\s*\n/.test(text)) text = text.replace(/\n+/g, '\n\n');
  const marks = [...text.matchAll(HEADING)], chapters = [];
  if (marks.length && marks[0].index > 0) chapters.push({ title: 'Beginning', text: text.slice(0, marks[0].index) });
  marks.forEach((m, i) => chapters.push({ title: m[1].trim(), text: text.slice(m.index + m[0].length, marks[i + 1]?.index) }));
  // A table of contents gives "chapters" with almost nothing in them.
  const real = chapters.filter(c => countWords(c.text) >= 25);
  return parts(marks.length > 1 && real.length ? real : [{ title: 'Text', text }]);
}

const seconds = t => t.replace(',', '.').split(':').reduce((sum, x) => sum * 60 + Number(x), 0);
const cleanCue = t => t.replace(/\{\\[^}]*\}|<[^>]*>/g, '').replace(/\[[^\]]*\]|\([^)]*\)|[♪♫#]/g, ' ')
  .replace(/&(amp|lt|gt|quot|nbsp|lrm|rlm|#39);/g, (_, e) => ({ amp: '&', lt: '<', gt: '>', quot: '"', '#39': '\'', nbsp: ' ' })[e] || '')
  .replace(/^\s*(?:>>|[-–])\s*/gm, '').replace(/^\s*[A-Z][A-Z .'’]{1,24}:\s*/gm, '').replace(/\s+/g, ' ').trim();

/** Subtitles → lines. Cues that stop in the middle of a sentence are joined, so that each line makes sense. */
export function parseSubtitles(raw) {
  const cues = [];
  for (const block of raw.replace(/^\ufeff/, '').replace(/\r\n?/g, '\n').split(/\n\s*\n/)) {
    const m = block.match(/((?:\d+:)?\d+:\d+[.,]\d+)\s*-->\s*((?:\d+:)?\d+:\d+[.,]\d+)[^\n]*\n([\s\S]*)/);
    const text = m && cleanCue(m[3]);
    if (text && /\p{L}/u.test(text)) cues.push({ t: seconds(m[1]), end: seconds(m[2]), text });
  }
  const lines = [];
  for (const c of cues) {
    const last = lines[lines.length - 1];
    if (last && last.text === c.text) { last.end = c.end; continue; }
    if (last && !/[.!?…"”'’]$/.test(last.text) && c.t - last.end < 1.5 && last.text.length + c.text.length < 140) { last.text += ` ${c.text}`; last.end = c.end; } else lines.push({ ...c });
  }
  return lines;
}

async function zip() {
  if (!window.JSZip) await import('../../vendor/jszip.min.js');
  return window.JSZip;
}
const named = (doc, name) => [...doc.getElementsByTagNameNS('*', name)];
function markup(text, type = 'application/xhtml+xml') {
  const doc = new DOMParser().parseFromString(text, type);
  return type !== 'text/html' && named(doc, 'parsererror').length ? new DOMParser().parseFromString(text, 'text/html') : doc;
}
const BLOCK = new Set('p div section article blockquote li ul ol h1 h2 h3 h4 h5 h6 tr table dd dt dl pre figure figcaption header footer aside body hr'.split(' '));
const SKIP = new Set('script style head nav svg img math audio video iframe object rt'.split(' '));

/** The text of a page, one paragraph per block, headings included. */
function pageText(body) {
  const out = [''];
  const walk = node => {
    for (const c of node.childNodes) {
      if (c.nodeType === 3 || c.nodeType === 4) out[out.length - 1] += c.data.replace(/\s+/g, ' ');
      else if (c.nodeType === 1) {
        const name = c.localName.toLowerCase();
        if (SKIP.has(name)) continue;
        if (name === 'br') { out[out.length - 1] += ' '; continue; }
        const block = BLOCK.has(name);
        if (block) out.push('');
        walk(c);
        if (block) out.push('');
      }
    }
  };
  walk(body);
  return out.map(s => s.replace(/\s+/g, ' ').trim()).filter(Boolean).join('\n\n');
}

export async function parseEpub(buffer) {
  const JSZip = await zip();
  let book;
  try { book = await JSZip.loadAsync(buffer); } catch { throw new Error('This EPUB file is damaged and cannot be opened.'); }
  const read = path => { const f = book.file(path); return f ? f.async('string') : null; };
  const container = await read('META-INF/container.xml');
  const opfPath = container && named(markup(container, 'application/xml'), 'rootfile')[0]?.getAttribute('full-path');
  const opfText = opfPath && await read(opfPath);
  if (!opfText) throw new Error('This file is not a complete EPUB book.');
  const lock = await read('META-INF/encryption.xml');
  if (lock && named(markup(lock, 'application/xml'), 'EncryptionMethod').some(e => !/font|obfuscation/i.test(e.getAttribute('Algorithm') || ''))) {
    throw new Error('This book is copy-protected (DRM), so this app cannot read it. Use a file without protection.');
  }
  const path = (href, from) => decodeURIComponent(new URL(href, `http://x/${from.split('/').map(encodeURIComponent).join('/')}`).pathname.slice(1));
  const opf = markup(opfText, 'application/xml');
  const items = new Map(named(opf, 'item').map(i => [i.getAttribute('id'), { path: path(i.getAttribute('href') || '', opfPath), type: i.getAttribute('media-type') || '', props: i.getAttribute('properties') || '' }]));
  const titles = new Map();
  const learn = (href, from, text) => { const at = path(href, from), t = text.replace(/\s+/g, ' ').trim(); if (t && !titles.has(at)) titles.set(at, t); };
  const nav = [...items.values()].find(i => /\bnav\b/.test(i.props)), ncx = [...items.values()].find(i => i.type.includes('ncx'));
  const navText = nav && await read(nav.path), ncxText = ncx && await read(ncx.path);
  if (navText) for (const a of named(markup(navText), 'a')) if (a.getAttribute('href')) learn(a.getAttribute('href'), nav.path, a.textContent);
  if (ncxText) for (const p of named(markup(ncxText, 'application/xml'), 'navPoint')) {
    const src = named(p, 'content')[0]?.getAttribute('src');
    if (src) learn(src, ncx.path, named(p, 'text')[0]?.textContent || '');
  }
  const chapters = [];
  let total = 0;
  for (const ref of named(opf, 'itemref')) {
    const item = items.get(ref.getAttribute('idref'));
    if (!item || item === nav || !/html/.test(item.type)) continue;
    const source = await read(item.path);
    if (!source) continue;
    const doc = markup(source), body = named(doc, 'body')[0];
    const text = body ? pageText(body) : '';
    if (countWords(text) < 5) continue;
    total += text.length;
    if (total > LIMIT) throw new Error('This book is too large for this app.');
    const heading = ['h1', 'h2', 'h3'].map(t => named(body, t)[0]?.textContent.replace(/\s+/g, ' ').trim()).find(Boolean);
    chapters.push({ title: titles.get(item.path) || heading?.slice(0, 80) || `Section ${chapters.length + 1}`, text });
  }
  if (!chapters.length) throw new Error('No readable text was found in this book. It may contain only pictures.');
  return { title: named(opf, 'title')[0]?.textContent.trim() || '', author: named(opf, 'creator')[0]?.textContent.trim() || '', chapters: parts(chapters) };
}

async function importFile(f) {
  const type = f.name.split('.').pop().toLowerCase(), name = f.name.replace(/\.[^.]+$/, '');
  if (f.size > LIMIT) throw new Error('This file is larger than 60 MB.');
  const buffer = await f.arrayBuffer();
  const file = { id: `my-${Date.now().toString(36)}${Math.random().toString(36).slice(2, 6)}`, title: name, author: '', type, added: Date.now() };
  if (type === 'epub') {
    const book = await parseEpub(buffer);
    Object.assign(file, { kind: 'book', title: book.title || name, author: book.author, chapters: book.chapters });
  } else if (type === 'txt') {
    Object.assign(file, { kind: 'book', chapters: parseText(decode(buffer)) });
    if (!file.chapters.length) throw new Error('This file is empty.');
  } else if (type === 'srt' || type === 'vtt') {
    Object.assign(file, { kind: 'subs', lines: parseSubtitles(decode(buffer)) });
    if (!file.lines.length) throw new Error('No subtitle lines were found in this file.');
  } else throw new Error('Only .txt, .srt, .vtt and .epub files can be opened.');
  file.size = new Blob([JSON.stringify(file.chapters || file.lines)]).size;
  try { await put(file); } catch (e) { throw new Error(e?.name === 'QuotaExceededError' ? 'There is no room left on this device. Delete a file first.' : 'The browser could not save this file. Private windows may not allow it.'); }
  return file;
}

/* ------------------------------------------------------------------- List */

async function shelf(root) {
  const list = h('div', { class: 'stack' }), note = h('div', { class: 'stack', role: 'status' });
  const picker = h('input', { type: 'file', accept: '.txt,.srt,.vtt,.epub', multiple: true, hidden: true, onchange: async () => {
    const chosen = [...picker.files], problems = [];
    picker.value = '';
    let added = 0;
    for (const f of chosen) {
      fill(note, h('p', { class: 'note' }, `Opening ${f.name}…`));
      try { await importFile(f); added++; } catch (e) { problems.push(`${f.name}: ${e.message}`); }
    }
    fill(note, added > 0 && h('p', { class: 'good' }, icon('check', 18), added === 1 ? 'One file was added.' : `${added} files were added.`), problems.map(p => h('p', { class: 'bad' }, p)));
    navigator.storage?.persist?.().catch(() => {}); // ask the browser not to clear the shelf by itself
    draw();
  } });
  root.append(h('h1', null, 'My library'),
    h('section', { class: 'card' }, h('h2', null, 'Add your own book or subtitles'), h('p', null, 'Books: .epub or .txt. Subtitles: .srt or .vtt.'),
      h('div', { class: 'callout' }, h('strong', null, 'Your files stay on this device. '), 'They are never uploaded, synced or added to your export file. If you clear this browser’s data, they are gone, so keep the originals.'),
      h('div', null, btn('Choose files', () => picker.click(), { kind: 'primary', icon: 'plus' })), picker, note), list);

  async function draw() {
    let files;
    try { files = (await allInfo()).sort((a, b) => (position(b.id).t || b.added) - (position(a.id).t || a.added)); } catch {
      fill(list, emptyCard('This browser cannot keep files', 'Storage is switched off, perhaps because this is a private window. Open the app in a normal window.'));
      return;
    }
    if (!files.length) { fill(list, h('p', { class: 'muted' }, 'Nothing here yet. Free classic books: ', h('a', { href: 'https://www.gutenberg.org/', target: '_blank', rel: 'noopener' }, 'Project Gutenberg'), '.')); return; }
    const free = await navigator.storage?.estimate?.().catch(() => null);
    fill(list, h('h2', null, 'On this device'), files.map(f => {
      const at = position(f.id).at || 0;
      return h('section', { class: 'card file', dataset: { file: f.id } }, h('div', null, h('h3', null, f.title), f.author && h('p', { class: 'muted' }, f.author)),
        h('div', { class: 'row' }, chip(`.${f.type}`), chip(size(f.size)), chip(f.kind === 'subs' ? `${f.count} lines` : `${f.count} ${f.count === 1 ? 'part' : 'parts'}`), at > 0 && chip(`At ${at + 1} of ${f.count}`, 'accent-chip')),
        h('div', { class: 'row' }, h('a', { class: 'btn primary', href: `#/library/${f.id}` }, f.kind === 'subs' ? 'Listen and shadow' : at > 0 || position(f.id).p ? 'Continue' : 'Read'),
          h('a', { class: 'btn', href: `#/library/${f.id}/words` }, 'Mine this file'), btn('Delete', () => ask(f), { kind: 'quiet' })));
    }), h('p', { class: 'muted' }, `Your files use ${size(files.reduce((t, f) => t + f.size, 0))}.`, free?.quota ? ` This browser lets the app use up to about ${size(free.quota)}.` : ''));
  }
  function ask(f) {
    const s = sheet('Delete this file?', h('p', null, `“${f.title}” will be removed from this device. Words you saved from it stay.`), h('div', { class: 'row' }, btn('Delete it', async () => {
      await remove(f.id);
      delete pageState('library').at[f.id];
      savePage('library');
      s.close();
      draw();
      toast('The file was deleted.');
    }, { kind: 'danger' }), btn('Keep it', () => s.close())));
  }
  await draw();
}

/* ----------------------------------------------------------------- Reader */

function reader(root, f) {
  const place = position(f.id);
  let at = Math.min(place.at || 0, f.chapters.length - 1), ready = false, timer;
  const select = h('select', { class: 'field', 'aria-label': 'Chapter', onchange: () => show(Number(select.value)) }, f.chapters.map((c, i) => h('option', { value: String(i) }, c.title)));
  const text = h('article', { class: 'card reader' }), foot = h('div', { class: 'sticky' });
  const share = h('p', { class: 'muted' });
  const keep = () => { place.t = Date.now(); savePage('library'); };
  const show = (i, paragraph = 0) => {
    ready = false;
    at = i;
    Object.assign(place, { at, p: paragraph });
    keep();
    select.value = String(i);
    share.textContent = `Part ${i + 1} of ${f.chapters.length}, ${countWords(f.chapters[i].text)} words. Tap any word for its meaning.`;
    fill(text, h('h2', null, f.chapters[i].title), prose(f.chapters[i].text));
    fill(foot, btn('Back', () => show(at - 1), { icon: 'left', disabled: i === 0 }), btn('Next part', () => show(at + 1), { kind: 'primary', disabled: i === f.chapters.length - 1 }));
    requestAnimationFrame(() => {
      const p = text.querySelectorAll('p')[paragraph];
      if (paragraph && p) window.scrollTo(0, p.getBoundingClientRect().top + scrollY - 70); else window.scrollTo(0, 0);
      setTimeout(() => { ready = true; }, 100);
    });
  };
  const note = () => {
    if (!ready || !text.isConnected) return;
    const p = [...text.querySelectorAll('p')].findIndex(el => el.getBoundingClientRect().bottom > 80);
    if (p >= 0 && p !== place.p) { place.p = p; keep(); }
  };
  const scrolled = () => { clearTimeout(timer); timer = setTimeout(note, 250); };
  addEventListener('scroll', scrolled, { passive: true });
  onLeave(() => { removeEventListener('scroll', scrolled); clearTimeout(timer); });
  root.append(select, share, text, foot);
  show(at, place.p || 0);
}

function subtitles(root, f) {
  const PAGE = 20, place = position(f.id), pages = Math.ceil(f.lines.length / PAGE);
  let accent = S.profile.accent, hidden = !!place.hidden, page = Math.min(Math.floor((place.at || 0) / PAGE), pages - 1);
  const list = h('div', { class: 'stack' }), foot = h('div', { class: 'sticky' }), top = h('div', { class: 'stack' });
  const stamp = t => `${t >= 3600 ? `${Math.floor(t / 3600)}:` : ''}${String(Math.floor(t / 60) % 60).padStart(t >= 3600 ? 2 : 1, '0')}:${String(Math.floor(t % 60)).padStart(2, '0')}`;
  const show = (p, scroll = true) => {
    page = p;
    Object.assign(place, { at: p * PAGE, hidden, t: Date.now() });
    savePage('library');
    const lines = f.lines.slice(p * PAGE, (p + 1) * PAGE);
    fill(top, h('p', null, 'Hear a line in your device’s voice, then say it with the same tune.'), h('div', { class: 'row' }, accentChip({ value: accent, onchange: a => { accent = a; } }),
      btn(hidden ? 'Show all text' : 'Hide all text', () => { hidden = !hidden; show(page, false); }, { small: true })),
    h('p', { class: 'muted' }, `Lines ${p * PAGE + 1} to ${p * PAGE + lines.length} of ${f.lines.length}`));
    fill(list, lines.map(l => h('section', { class: 'card' }, shadowLine(l.text, { accent: () => accent, who: stamp(l.t), hidden }))));
    fill(foot, btn('Back', () => show(page - 1), { icon: 'left', disabled: p === 0 }), btn('Next lines', () => show(page + 1), { kind: 'primary', disabled: p === pages - 1 }));
    if (scroll) window.scrollTo(0, 0);
  };
  root.append(top, list, foot);
  show(page, false);
}

/* -------------------------------------------------------------- Mine words */

/** The less common words of a file: [{word, times, card: light deck word or null}] */
async function rareWords(f) {
  const text = (f.chapters || f.lines).map(x => x.text).join('\n');
  const [core, index] = await Promise.all([data.core3000(), data.wordIndex()]);
  const common = new Set(core.map(x => (typeof x === 'string' ? x : x.w).toLowerCase()));
  for (const w of BASIC) common.add(w); // core3000 leaves out the words every B1 learner knows
  const deck = new Map();
  for (const w of index) if (w.deck !== 'notorious' || S.settings.adult) for (const form of [w.word, ...w.forms]) if (!deck.has(form.toLowerCase())) deck.set(form.toLowerCase(), w);
  const seen = new Map();
  for (const [raw] of text.matchAll(/\p{L}[\p{L}'’-]*\p{L}/gu)) {
    const low = raw.toLowerCase().replace(/’/g, "'");
    const it = seen.get(low) || { times: 0, lower: false };
    it.times++;
    it.lower ||= raw[0] !== raw[0].toUpperCase();
    seen.set(low, it);
  }
  const found = new Map();
  for (const [word, { times, lower }] of seen) {
    if (!lower || word.length < 4 || /'/.test(word)) continue; // only ever with a capital letter: probably a name
    const forms = data.baseForms(word);
    if (forms.some(x => common.has(x))) continue;
    const card = forms.map(x => deck.get(x)).find(Boolean) || null;
    if (card && /^(A1|A2|B1)$/.test(card.level || '')) continue;
    if (!card && !core.length && word.length < 8) continue; // no common-word list yet: long words are a fair guess
    const key = card ? `#${card.id}` : forms.find(x => x !== word && seen.has(x)) || word;
    const old = found.get(key);
    if (old) old.times += times; else found.set(key, { word: card ? card.word : key, times, card });
  }
  return { hasCommon: core.length > 0, words: [...found.values()].sort((a, b) => b.times - a.times || a.word.localeCompare(b.word)) };
}

async function mineWords(root, f) {
  const out = h('div', { class: 'stack' }, h('p', { class: 'muted' }, 'Looking for less common words…'));
  root.append(out);
  const { hasCommon, words } = await rareWords(f);
  if (!words.length) { fill(out, emptyCard('No less common words found', 'You should be able to read this file comfortably.')); return; }
  let shown = 40;
  const saved = w => (w.card ? !!srs.get(wordKey(w.card.id)) : S.mine.words.some(x => !x.gone && x.word.toLowerCase() === w.word));
  const row = w => {
    const done = () => { fill(add, icon('check', 18), h('span', null, 'Saved')); add.disabled = true; };
    const add = btn('Add', () => { if (w.card) srs.see(wordKey(w.card.id)); else addMine({ word: w.word, senses: [] }); done(); }, { icon: 'plus', small: true, 'aria-label': `Add ${w.word} to my words` });
    if (saved(w)) done();
    return h('li', { class: 'mined' }, h('button', { type: 'button', class: 'plain', onclick: () => showWord(w.word) }, h('strong', null, w.word),
      h('small', null, `${w.times === 1 ? 'once' : `${w.times} times`}${w.card ? ` · ${w.card.gloss}` : ''}`)), w.card?.level ? chip(w.card.level) : h('span'), add);
  };
  const draw = () => fill(out, h('p', null, `${words.length} less common ${words.length === 1 ? 'word' : 'words'}, the most frequent first. Tap a word for its meaning, or add it to your reviews.`),
    !hasCommon && h('p', { class: 'callout' }, 'The list of common words is not here yet, so this shows words from your decks and other long words.'),
    h('ul', { class: 'words' }, words.slice(0, shown).map(row)), words.length > shown && btn('Show more', () => { shown += 40; draw(); }));
  draw();
}

export default {
  route: 'library', title: 'My library',
  async render(root, [id, view]) {
    track('reading');
    if (!id) return void await shelf(root);
    const f = await getFile(id).catch(() => null);
    root.append(h('a', { href: '#/library' }, 'My library'));
    if (!f) { root.append(emptyCard('This file is not on this device', 'It was deleted, or it was added on another device. Files are never synced.', btn('Open my library', () => go('#/library'), { kind: 'primary' }))); return; }
    const main = f.kind === 'subs' ? 'Listen and shadow' : 'Read';
    root.append(h('h1', null, f.title), h('nav', { class: 'seg', 'aria-label': 'File' }, [['', main], ['words', 'Mine this file']].map(([k, label]) =>
      h('a', { href: `#/library/${id}${k ? `/${k}` : ''}`, class: k === (view || '') ? 'on' : '', 'aria-current': k === (view || '') ? 'page' : null }, label))));
    if (view === 'words') await mineWords(root, f);
    else if (f.kind === 'subs') { track('listening'); subtitles(root, f); } else reader(root, f);
  },
};
