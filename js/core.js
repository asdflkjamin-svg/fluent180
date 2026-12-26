// Shared core: DOM helper, router, store, timer, SRS, speech, scoring, lookup.
// The parts other pages may use are described in build/MODULES.md.
import * as data from './data.js';
import { PAGES } from './pages/index.js';

/* ------------------------------------------------------------------ DOM */

const SVG = 'http://www.w3.org/2000/svg';

/** h('div', {class, onclick, dataset, style, ...}, ...children). Text is always a text node. */
export function h(tag, attrs, ...children) {
  const el = document.createElement(tag);
  for (const [k, v] of Object.entries(attrs || {})) {
    if (v === null || v === undefined || v === false) continue;
    if (k.startsWith('on') && typeof v === 'function') el.addEventListener(k.slice(2), v);
    else if (k === 'class') el.className = v;
    else if (k === 'dataset') Object.assign(el.dataset, v);
    else if (k === 'style' && typeof v === 'object') Object.assign(el.style, v);
    else if (k === 'value') el.value = v;
    else if ((k === 'href' || k === 'src') && /^\s*(javascript|data:text\/html)/i.test(v)) continue;
    else el.setAttribute(k, v === true ? '' : v);
  }
  add(el, children);
  // a <select> can only take its value once the options exist
  if (tag === 'select' && attrs && attrs.value !== undefined) el.value = attrs.value;
  return el;
}

function add(el, children) {
  for (const c of children) {
    if (Array.isArray(c)) add(el, c);
    else if (c instanceof Node) el.append(c);
    else if (c !== null && c !== undefined && c !== false && c !== '') el.append(String(c));
  }
}

/** Empty an element and fill it again. */
export function fill(el, ...children) {
  el.replaceChildren();
  add(el, children);
  return el;
}

/** Create an SVG element. */
export function svg(tag, attrs, ...children) {
  const el = document.createElementNS(SVG, tag);
  for (const [k, v] of Object.entries(attrs || {})) if (v !== null && v !== undefined) el.setAttribute(k, v);
  add(el, children);
  return el;
}

const ICONS = {
  today: 'M4 6h16v14H4zM4 10h16M8 3v4M16 3v4M9 15l2 2 4-4',
  review: 'M4 12a8 8 0 0 1 14-5.3L20 9M20 4v5h-5M20 12a8 8 0 0 1-14 5.3L4 15M4 20v-5h5',
  vocab: 'M4 5a2 2 0 0 1 2-2h14v15H6a2 2 0 0 0-2 2zM4 20a2 2 0 0 0 2 1h14M9 13l3-7 3 7M10 11h4',
  practice: 'M4 4h7v7H4zM13 4h7v7h-7zM4 13h7v7H4zM13 13h7v7h-7z',
  grammar: 'M4 6h16M4 12h10M4 18h7M16 17l2 2 4-5',
  listening: 'M4 14v-2a8 8 0 0 1 16 0v2M4 14h3v6H5a1 1 0 0 1-1-1zM20 14h-3v6h2a1 1 0 0 0 1-1z',
  scenes: 'M3 9h18v11H3zM3 9l2-5h16l-2 5M9 4L7 9M15 4l-2 5',
  speaking: 'M12 3a3 3 0 0 1 3 3v6a3 3 0 0 1-6 0V6a3 3 0 0 1 3-3zM5 11a7 7 0 0 0 14 0M12 18v3',
  reading: 'M12 6c-2-2-5-2-9-2v14c4 0 7 0 9 2 2-2 5-2 9-2V4c-4 0-7 0-9 2zM12 6v14',
  library: 'M4 4h4v16H4zM8 4h4v16H8zM13 5l4-1 4 15-4 1z',
  writing: 'M4 20l1-5L16 4l4 4L9 19zM13 7l4 4',
  culture: 'M12 3a9 9 0 1 0 0 18 9 9 0 0 0 0-18zM3 12h18M12 3c3 3 3 15 0 18M12 3c-3 3-3 15 0 18',
  tests: 'M6 3h12v18H6zM9 8h6M9 12h6M9 16h3',
  progress: 'M4 20V10M10 20V4M16 20v-8M21 20H3',
  settings: 'M4 7h10M18 7h2M4 17h2M10 17h10M16 5v4M8 15v4',
  play: 'M7 4l13 8-13 8z', stop: 'M6 6h12v12H6z',
  sound: 'M4 9v6h4l5 4V5L8 9zM16 9a4 4 0 0 1 0 6M18.5 6.5a8 8 0 0 1 0 11',
  check: 'M4 12l5 6L20 6', close: 'M5 5l14 14M19 5L5 19', left: 'M15 5l-7 7 7 7', right: 'M9 5l7 7-7 7',
  search: 'M10.5 4a6.5 6.5 0 1 0 0 13 6.5 6.5 0 0 0 0-13zM15.5 15.5L21 21',
  picture: 'M3 5h18v14H3zM3 16l5-5 5 5 3-3 5 5M15 9h.01', flame: 'M12 3c1 4 6 6 6 11a6 6 0 0 1-12 0c0-3 2-4 2-7 2 1 3 2 3 4 1-2 1-5 1-8z',
  warn: 'M12 4l9 16H3zM12 10v4M12 17h.01', idea: 'M9 18h6M10 21h4M12 3a6 6 0 0 0-3 11v1h6v-1a6 6 0 0 0-3-11z', star: 'M12 4l2.4 5.2 5.6.6-4.2 3.8 1.2 5.6-5-2.9-5 2.9 1.2-5.6L4 9.8l5.6-.6z',
  plus: 'M12 5v14M5 12h14', clock: 'M12 3a9 9 0 1 0 0 18 9 9 0 0 0 0-18zM12 7v5l3 2',
};

/** A line icon by name (see ICONS). */
export function icon(name, size = 22) {
  return svg('svg', { viewBox: '0 0 24 24', width: size, height: size, class: 'icon', 'aria-hidden': 'true' },
    svg('path', { d: ICONS[name] || ICONS.star }));
}

/** btn('Next', onclick, {kind: 'primary' | 'ghost' | 'quiet' | 'danger', icon, small, ...attrs}) */
export function btn(label, onclick, { kind = 'ghost', icon: ic, small, class: extra = '', ...attrs } = {}) {
  return h('button', { type: 'button', class: `btn ${kind} ${small ? 'small' : ''} ${extra}`.trim(), onclick, ...attrs },
    ic && icon(ic, 18), label && h('span', null, label));
}

export const chip = (text, kind = '') => h('span', { class: `chip ${kind}` }, text);
/** Long explanations as short paragraphs of two or three sentences, instead of one wall of text. */
export function paras(text, cls = '') {
  const out = [];
  let part = '';
  for (const s of String(text ?? '').match(/[^\s](?:.|\n)*?(?:[.!?]["”’')]*(?=\s+["“‘(/A-Z])|$)/g) || []) {
    part += (part ? ' ' : '') + s.trim();
    if (part.length >= 130 && !/(?:\b(?:Mr|Mrs|Ms|Dr|St|vs|etc|[A-Z])|\.[a-z])\.$/.test(part)) { out.push(part); part = ''; }
  }
  if (part && out.length && part.length < 60) out[out.length - 1] += ` ${part}`; else if (part) out.push(part);
  return out.map(p => h('p', { class: cls || null }, p));
}
export const urdu = text => h('span', { class: 'ur', lang: 'ur', dir: 'rtl' }, text);
export const bar = (ratio, label) => h('div', {
  class: 'bar', role: 'progressbar', 'aria-valuemin': 0, 'aria-valuemax': 100, 'aria-label': label || 'Progress',
  'aria-valuenow': Math.round(100 * Math.min(1, ratio || 0)),
}, h('i', { style: { width: `${100 * Math.min(1, ratio || 0)}%` } }));
/** A calm "nothing here" card. */
export const emptyCard = (title, text, ...more) => h('section', { class: 'card empty' }, h('h2', null, title), h('p', null, text), ...more);

let toastTimer;
export function toast(message, { action, onaction, ms = 4000 } = {}) {
  const el = document.getElementById('toast');
  fill(el, h('span', null, message), action && btn(action, () => { el.hidden = true; onaction(); }, { kind: 'quiet', small: true }));
  el.hidden = false;
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => { el.hidden = true; }, ms);
}

/** Open a sheet (dialog). Returns {el, body, close}. */
export function sheet(title, ...children) {
  const body = h('div', { class: 'sheet-body' }, ...children);
  const el = h('dialog', { class: 'sheet', 'aria-label': title },
    h('div', { class: 'sheet-head' }, h('h2', null, title), btn('', () => el.close(), { kind: 'quiet', icon: 'close', 'aria-label': 'Close' })), body);
  el.addEventListener('click', e => { if (e.target === el) el.close(); });
  el.addEventListener('close', () => el.remove());
  document.body.append(el);
  el.showModal();
  return { el, body, close: () => el.close() };
}

/* ---------------------------------------------------------------- Dates */

export const DAYS = 180;
export function dateKey(d = new Date()) {
  return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}-${String(d.getDate()).padStart(2, '0')}`;
}
export function addDays(key, n) {
  const [y, m, d] = key.split('-').map(Number);
  return dateKey(new Date(y, m - 1, d + n));
}
function daysBetween(a, b) {
  const utc = k => { const [y, m, d] = k.split('-').map(Number); return Date.UTC(y, m - 1, d); };
  return Math.round((utc(b) - utc(a)) / 864e5);
}
/** 5400 -> "1 h 30 min" */
export function duration(secs) {
  const m = Math.floor(secs / 60);
  return m < 60 ? `${m} min` : `${Math.floor(m / 60)} h${m % 60 ? ` ${m % 60} min` : ''}`;
}

/* ---------------------------------------------------------------- Store */

const KEY = 'f180';
const SECRETS = ['geminiKey', 'gistToken'];

const blank = () => ({
  v: 1, resetAt: 0,
  profile: { start: '', level: 'B2', accents: ['en-GB', 'en-US', 'en-AU', 'en-IN'], accent: 'en-GB', voiceRate: 1, u: 0 },
  day: { n: 1, date: '', blocks: {} },
  srs: {}, slips: [], log: {}, tests: [], mine: { words: [], texts: [] }, sweep: {}, pages: {},
  settings: { geminiKey: '', model: '', gistToken: '', gistId: '', theme: 'light', look: 2, adult: false, u: 0 },
});

/** The live state. Read it freely; change it through the helpers, or change it and call save(). */
export const S = blank();
data.setGate(() => S.settings.adult === true);

function adopt(saved) {
  const base = blank();
  for (const k of Object.keys(base)) {
    const v = saved && saved[k];
    if (v === undefined || v === null) S[k] = base[k];
    else if (['profile', 'settings', 'mine', 'day'].includes(k)) S[k] = { ...base[k], ...v };
    else S[k] = v;
  }
  // Look 2 is light by default. A saved 'auto' from before was only the old default, so it moves to light once.
  if (saved?.settings && !saved.settings.look && S.settings.theme === 'auto') S.settings.theme = 'light';
}

let saveTimer, saveBy = 0;
/** Written 400 ms after the last change, and never later than 2 s after the first one. */
export function save() {
  if (!saveTimer) saveBy = Date.now() + 2000;
  clearTimeout(saveTimer);
  saveTimer = setTimeout(flush, Math.max(0, Math.min(400, saveBy - Date.now())));
}
function flush() {
  if (!saveTimer) return;
  clearTimeout(saveTimer);
  saveTimer = null;
  try {
    localStorage.setItem(KEY, JSON.stringify(S));
  } catch {
    toast('This browser is out of storage, so your latest progress is not saved. Export your data in Settings.', { ms: 9000 });
  }
}

/** Change settings or profile values: setting({theme: 'dark'}), profile({level: 'C1'}) */
export function setting(changes) { Object.assign(S.settings, changes, { u: Date.now() }); save(); }
export function profile(changes) { Object.assign(S.profile, changes, { u: Date.now() }); save(); }

/** Your page's own saved object, synced like the rest: const st = pageState('listening'); st.x = 1; savePage('listening') */
export const pageState = name => (S.pages[name] ||= { u: 0 });
export function savePage(name) { pageState(name).u = Date.now(); save(); }

const newer = (a, b, stamp = 'u') => ((b?.[stamp] || 0) > (a?.[stamp] || 0) ? b : a);
function mergeLists(a = [], b = [], id) {
  const out = new Map(a.map(x => [id(x), x]));
  for (const x of b) out.set(id(x), out.has(id(x)) ? newer(out.get(id(x)), x) : x);
  return [...out.values()];
}
function mergeMaps(a = {}, b = {}, pick) {
  const out = { ...a };
  for (const [k, v] of Object.entries(b)) out[k] = k in out ? pick(out[k], v) : v;
  return out;
}

/** Last write wins, item by item. Logged time takes the larger number. */
function mergeState(a, b) {
  const secrets = Object.fromEntries(SECRETS.map(k => [k, a.settings[k] || b.settings?.[k] || '']));
  const blocks = (x = {}, y = {}) => mergeMaps(x, y, (p, q) => ({ ...p, ...q, done: !!(p.done || q.done), secs: Math.max(p.secs || 0, q.secs || 0) }));
  const sameDay = b.day && b.day.date === a.day.date;
  return {
    v: 1, resetAt: Math.max(a.resetAt || 0, b.resetAt || 0),
    profile: { ...newer(a.profile, b.profile) },
    settings: { ...newer(a.settings, b.settings), ...secrets, gistId: a.settings.gistId || b.settings?.gistId || '' },
    day: sameDay ? { ...a.day, blocks: blocks(a.day.blocks, b.day.blocks) } : ((b.day?.date || '') > (a.day.date || '') ? b.day : a.day),
    srs: mergeMaps(a.srs, b.srs, (x, y) => newer(x, y)),
    sweep: mergeMaps(a.sweep, b.sweep, (x, y) => (y[1] > x[1] ? y : x)),
    pages: mergeMaps(a.pages, b.pages, (x, y) => newer(x, y)),
    log: mergeMaps(a.log, b.log, (x, y) => mergeMaps(x, y, (p, q) => (typeof p === 'number' && typeof q === 'number' ? Math.max(p, q) : p))),
    slips: mergeLists(a.slips, b.slips, x => x.id),
    tests: mergeLists(a.tests, b.tests, x => x.id || x.t),
    mine: {
      words: mergeLists(a.mine.words, b.mine?.words, x => x.id),
      texts: mergeLists(a.mine.texts, b.mine?.texts, x => x.id),
    },
  };
}

const withoutSecrets = () => {
  const copy = JSON.parse(JSON.stringify(S));
  for (const k of SECRETS) delete copy.settings[k];
  return copy;
};

/** Text of the export file. Keys and tokens are never included. */
export const exportState = () => JSON.stringify({ app: 'fluent180', exported: new Date().toISOString(), state: withoutSecrets() });

/** Merge an exported file into this device. Throws a readable Error when the file is wrong. */
export function importState(text) {
  let file;
  try { file = JSON.parse(text); } catch { throw new Error('This file is not a Fluent 180 export: it is not valid JSON.'); }
  const st = file?.state;
  const isMap = x => x && typeof x === 'object' && !Array.isArray(x);
  if (file?.app !== 'fluent180' || !isMap(st) || !isMap(st.srs) || !isMap(st.log) || !Array.isArray(st.slips)) {
    throw new Error('This file is not a Fluent 180 export.');
  }
  adopt(mergeState(S, st));
  save();
  applyTheme();
  paintTop();
}

const WIPE = 'f180-wipe';
/** Forget everything on this device. Reload afterwards: imported books are deleted at the next start, when no page holds them open. */
export function resetState() {
  adopt({ resetAt: Date.now() });
  save();
  flush();
  localStorage.setItem(WIPE, '1');
  applyTheme();
}
function wipeLibrary() {
  if (!localStorage.getItem(WIPE)) return;
  const r = indexedDB.deleteDatabase('f180-library');
  r.onsuccess = () => { localStorage.removeItem(WIPE); toast('Everything was reset.'); };
}

/** Two-way sync with a private GitHub Gist. Runs only when the learner presses the button. */
export async function syncNow() {
  const { gistToken } = S.settings;
  if (!gistToken) throw new Error('Add a GitHub token first.');
  const call = async (path, options = {}) => {
    let r;
    try {
      r = await fetch(`https://api.github.com/${path}`, {
        ...options, cache: 'no-store',
        headers: { Accept: 'application/vnd.github+json', Authorization: `Bearer ${gistToken}`, ...(options.body && { 'Content-Type': 'application/json' }) },
      });
    } catch { throw new Error('GitHub could not be reached. Check your connection.'); }
    if (r.status === 401) throw new Error('GitHub did not accept the token. Make a new one with the “gist” permission.');
    if (r.status === 403) throw new Error('GitHub refused the request. The token needs the “gist” permission, or you have reached the hourly limit.');
    if (r.status === 404) throw new Error('That Gist was not found. Clear the Gist id to make a new one.');
    if (!r.ok) throw new Error(`GitHub answered with an error (${r.status}).`);
    return r.json();
  };
  const FILE = 'fluent180.json';
  let id = S.settings.gistId;
  if (!id) id = (await call('gists?per_page=100')).find(g => g.files[FILE])?.id || '';
  if (id) {
    const file = (await call(`gists/${encodeURIComponent(id)}`)).files[FILE];
    if (file) {
      const text = file.truncated ? await (await fetch(file.raw_url)).text() : file.content;
      importState(text);
    }
  }
  const body = JSON.stringify({ description: 'Fluent 180 progress', public: false, files: { [FILE]: { content: exportState() } } });
  const saved = await call(id ? `gists/${encodeURIComponent(id)}` : 'gists', { method: id ? 'PATCH' : 'POST', body });
  setting({ gistId: saved.id, syncedAt: Date.now() });
}

/* ------------------------------------------------- Day, log, XP, timer */

/** Which day of the course it is (1 to 180). Day 1 until the learner starts. */
export function dayNumber() {
  if (!S.profile.start) return 1;
  return Math.min(DAYS, Math.max(1, daysBetween(S.profile.start, dateKey()) + 1));
}
/** Today's plan (data/days/NNN.json) or null. */
export const todayPlan = () => data.day(dayNumber());
/** One block of today's plan: await todayBlock('grammar') -> {id, mins, unit} or null */
export const todayBlock = async id => (await todayPlan())?.blocks.find(b => b.id === id) || null;

function freshDay() {
  const date = dateKey(), n = dayNumber();
  if (S.day.date !== date || S.day.n !== n) S.day = { n, date, blocks: S.day.date === date ? S.day.blocks : {} };
  return S.day;
}
export const blockState = id => (freshDay().blocks[id] ||= { done: false, secs: 0 });
export function doneBlock(id, done = true) {
  const b = blockState(id);
  if (done && !b.done) addXp(20);
  b.done = done;
  save();
  paintTop();
}

const logToday = () => (S.log[dateKey()] ||= { xp: 0 });
export function addXp(n) { logToday().xp = (logToday().xp || 0) + n; save(); paintTop(); }

export const SKILLS = ['vocab', 'grammar', 'listening', 'speaking', 'pron', 'reading', 'writing', 'culture', 'review'];
export const daySecs = (key = dateKey()) => SKILLS.reduce((t, k) => t + (S.log[key]?.[k] || 0), 0);
const activeDay = key => daySecs(key) >= 600 || (S.log[key]?.xp || 0) >= 50;
/** Days in a row with at least 10 minutes or 50 XP. Today only counts once it is reached. */
export function streak() {
  let key = dateKey(), n = 0;
  if (!activeDay(key)) key = addDays(key, -1);
  while (activeDay(key)) { n++; key = addDays(key, -1); }
  return n;
}

const BLOCK_OF = { vocab: 'vocab', grammar: 'grammar', listening: 'listening', speaking: 'speaking', pron: 'speaking', reading: 'reading', writing: 'writing', culture: 'scene', review: 'review' };
let tracking = null, lastInput = Date.now(), lastTick = Date.now();

/** Count time for a skill until the learner leaves the page: track('grammar') */
export function track(skill, block = BLOCK_OF[skill]) {
  if (skill && !SKILLS.includes(skill)) throw new Error(`Unknown skill: ${skill}`);
  tick();
  tracking = skill ? { skill, block } : null;
}
/** Say that the learner is active, for example while an embedded video plays. */
export function touch() { lastInput = Date.now(); }

function tick() {
  const now = Date.now(), secs = Math.min(10, (now - lastTick) / 1000);
  lastTick = now;
  if (window.speechSynthesis?.speaking) touch();
  if (!tracking || document.hidden || now - lastInput > 90000) return;
  const log = logToday();
  log[tracking.skill] = (log[tracking.skill] || 0) + secs;
  blockState(tracking.block).secs += secs;
  save();
  paintTop();
}

/* ------------------------------------------------------------------ SRS */

const INTERVALS = [1, 3, 7, 21, 60, 180, 365];

/** Item key for a word id: numbers are words, text ids are expressions. */
export const wordKey = id => (/^\d+$|^mine-|^ie-/.test(String(id)) ? `w:${id}` : `x:${id}`);

export const srs = {
  get: key => S.srs[key] || null,
  /** new | seen | understood | spoken | owned */
  state: key => S.srs[key]?.state || 'new',
  /** First meeting: comes back tomorrow. Safe to call again. Returns true the first time. */
  see(key) {
    if (S.srs[key]) return false;
    S.srs[key] = { box: 0, due: addDays(dateKey(), 1), seen: 1, lapses: 0, state: 'seen', last: '', spoke: false, u: Date.now() };
    save();
    return true;
  },
  /** Record a recall. good: did they know it? spoken: did they say it aloud? */
  answer(key, good, { spoken = false } = {}) {
    this.see(key);
    const it = S.srs[key], today = dateKey();
    it.seen++;
    if (spoken && good) it.spoke = true;
    if (!good) {
      it.lapses++;
      it.box = Math.max(0, it.box - 2);
      it.due = addDays(today, 1);
      it.understood = false;
    } else {
      it.understood = true;
      if (it.last !== today) it.box = Math.min(INTERVALS.length - 1, it.box + 1); // one step a day at most
      it.due = addDays(today, INTERVALS[it.box]);
    }
    it.last = today;
    this.settle(it);
    return it;
  },
  /** The learner used the item aloud, outside a recall. */
  spoke(key) {
    this.see(key);
    S.srs[key].spoke = true;
    this.settle(S.srs[key]);
  },
  settle(it) {
    it.state = it.spoke ? (it.box >= 4 ? 'owned' : 'spoken') : it.understood ? 'understood' : 'seen';
    it.u = Date.now();
    save();
  },
  /** Keys that are due, oldest first. Items behind the 18+ switch wait until it is on. */
  due(today = dateKey()) {
    return Object.keys(S.srs).filter(k => S.srs[k].due <= today && !data.hidden(k.slice(2))).sort((a, b) => S.srs[a].due.localeCompare(S.srs[b].due));
  },
};

/* ---------------------------------------------------------------- Slips */

/** Save a mistake for review: addSlip({kind: 'grammar', wrong, right, why, rule}) */
export function addSlip({ kind, wrong, right, why = '', rule = '' }) {
  if (!wrong || !right || normalise(wrong) === normalise(right)) return;
  const id = `${normalise(wrong)}>${normalise(right)}`;
  const old = S.slips.find(s => s.id === id);
  if (old) Object.assign(old, { box: 0, due: addDays(dateKey(), 1), times: (old.times || 1) + 1, u: Date.now() });
  else S.slips.push({ id, t: Date.now(), kind, wrong, right, why, rule, box: 0, due: addDays(dateKey(), 1), times: 1, u: Date.now() });
  save();
}
/** Three good fixes on different days retire a slip. */
export const slipOpen = s => (s.box || 0) < 3;
export const dueSlips = () => S.slips.filter(s => slipOpen(s) && (s.due || '') <= dateKey());
export function answerSlip(slip, good) {
  slip.box = good ? (slip.box || 0) + 1 : 0;
  slip.due = addDays(dateKey(), INTERVALS[slip.box] || 7);
  slip.u = Date.now();
  save();
}

/* ------------------------------------------------------ Text and scores */

const SHORT = [[/\bcan't\b/g, 'cannot'], [/\bcan not\b/g, 'cannot'], [/\bwon't\b/g, 'will not'], [/\bshan't\b/g, 'shall not'], [/n't\b/g, ' not'],
  [/\b(i)'m\b/g, '$1 am'], [/'re\b/g, ' are'], [/'ve\b/g, ' have'], [/'ll\b/g, ' will'], [/\blet's\b/g, 'let us'],
  [/\b(he|she|it|that|there|here|what|who|where|how)'s\b/g, '$1 is']];

/** Lower case, no punctuation, short forms opened, so that answers can be compared. */
export function normalise(text) {
  let t = String(text).toLowerCase().replace(/[’‘`´]/g, "'");
  for (const [from, to] of SHORT) t = t.replace(from, to);
  return t.replace(/(\d),(?=\d)/g, '$1').replace(/[^\p{L}\p{N}' ]+/gu, ' ').replace(/(^|\s)'+|'+(?=\s|$)/g, ' ').replace(/\s+/g, ' ').trim();
}
export const isMatch = (said, answers) => [].concat(answers).some(a => normalise(a) === normalise(said) && normalise(said) !== '');

/** Compare what was said with a target: {ratio, missed, extra, words: [{w, ok}]} */
export function score(said, target) {
  const shown = target.split(/\s+/).filter(w => normalise(w));
  const want = [], owner = [];
  shown.forEach((w, i) => normalise(w).split(' ').forEach(part => { want.push(part); owner.push(i); }));
  const got = normalise(said).split(' ').filter(Boolean);
  const table = Array.from({ length: want.length + 1 }, () => new Uint16Array(got.length + 1));
  for (let i = want.length - 1; i >= 0; i--) {
    for (let j = got.length - 1; j >= 0; j--) {
      table[i][j] = want[i] === got[j] ? table[i + 1][j + 1] + 1 : Math.max(table[i + 1][j], table[i][j + 1]);
    }
  }
  const ok = shown.map(() => true), extra = [];
  let i = 0, j = 0;
  while (i < want.length || j < got.length) {
    if (i < want.length && j < got.length && want[i] === got[j]) { i++; j++; }
    else if (j >= got.length || (i < want.length && table[i + 1][j] >= table[i][j + 1])) ok[owner[i++]] = false;
    else extra.push(got[j++]);
  }
  return {
    ratio: want.length ? table[0][0] / want.length : 0,
    missed: shown.filter((_, k) => !ok[k]), extra, words: shown.map((w, k) => ({ w, ok: ok[k] })),
  };
}

/** Show a score() result: the target line with missed words marked. */
export function scoreView(result) {
  const pct = Math.round(result.ratio * 100);
  return h('div', { class: 'score' }, bar(result.ratio, 'Match'),
    h('p', null, h('strong', null, `${pct}% `), pct >= 90 ? 'Very close.' : pct >= 60 ? 'Good. Listen to the marked words again.' : 'Listen once more, then try again slowly.'),
    h('p', { class: 'score-line' }, result.words.map(({ w, ok }) => [h('span', { class: ok ? 'hit' : 'miss' }, w), ' '])),
    result.extra.length ? h('p', { class: 'muted' }, `Also heard: ${result.extra.join(' ')}`) : null);
}

/* -------------------------------------------------------- Text to speech */

export const ACCENTS = {
  'en-GB': 'British', 'en-US': 'American', 'en-AU': 'Australian', 'en-IN': 'Indian', 'en-IE': 'Irish',
  'en-scotland': 'Scottish', 'en-CA': 'Canadian', 'en-ZA': 'South African', 'en-NZ': 'New Zealand',
};
export const accentName = a => ACCENTS[a] || (a === 'mixed' ? 'Mixed accents' : a);
const synth = window.speechSynthesis;
const lang = v => v.lang.replace('_', '-');

function voices() {
  if (!synth) return Promise.resolve([]);
  const now = synth.getVoices();
  if (now.length) return Promise.resolve(now);
  return new Promise(done => {
    const finish = () => { clearTimeout(t); synth.removeEventListener('voiceschanged', finish); done(synth.getVoices()); };
    const t = setTimeout(finish, 1500);
    synth.addEventListener('voiceschanged', finish);
  });
}

async function pickVoice(accent) {
  const all = (await voices()).filter(v => /^en\b/i.test(lang(v)));
  const best = list => list.find(v => /natural|google|premium|enhanced/i.test(v.name)) || list[0];
  if (accent === 'en-scotland') {
    const scot = all.find(v => /scot|fiona/i.test(v.name + v.lang));
    if (scot) return { voice: scot, exact: true };
    accent = 'en-GB';
    return { voice: best(all.filter(v => lang(v) === accent)) || best(all), exact: false };
  }
  const same = best(all.filter(v => lang(v).toLowerCase() === accent.toLowerCase()));
  return same ? { voice: same, exact: true } : { voice: best(all.filter(v => lang(v) === 'en-GB')) || best(all), exact: false };
}

let speaking = 0;
const told = new Set();
export function stopSpeech() { speaking++; synth?.cancel(); }

/** Read text aloud. Resolves when finished: {accent: the accent really used, exact, finished}. */
export async function say(text, { accent = S.profile.accent, rate = S.profile.voiceRate } = {}) {
  stopSpeech();
  const me = speaking;
  const { voice, exact } = await pickVoice(accent);
  if (!voice) {
    toast('This device has no English voice. Add one in your system’s text-to-speech settings.');
    return { accent: null, exact: false, finished: false };
  }
  const used = lang(voice);
  if (!exact && !told.has(accent)) {
    told.add(accent);
    toast(`No ${accentName(accent)} voice on this device, so you hear ${accentName(used)}.`);
  }
  // Chrome stops long texts after about 15 seconds, so speak them in short pieces.
  const pieces = String(text).match(/[^.!?;\n]+[.!?;]*["'”’)]*|[.!?;]+/g)?.map(s => s.trim()).filter(Boolean) || [];
  for (const piece of pieces) {
    if (me !== speaking) return { accent: used, exact, finished: false };
    await new Promise(done => {
      const u = new SpeechSynthesisUtterance(piece);
      u.voice = voice; u.lang = used; u.rate = rate;
      const t = setTimeout(done, 5000 + piece.length * 150 / rate); // some browsers forget to fire "end"
      u.onend = u.onerror = () => { clearTimeout(t); done(); };
      synth.speak(u);
    });
  }
  return { accent: used, exact, finished: me === speaking };
}

/** Round play button. opts: {accent, rate, label}. Accent may be a function. */
export function audioBtn(text, { accent, rate, label = 'Listen' } = {}) {
  const b = h('button', { type: 'button', class: 'audio', 'aria-label': label === 'Listen' ? `Listen: ${text}` : label, title: 'Listen' }, icon('sound', 20));
  b.addEventListener('click', async e => {
    e.stopPropagation();
    e.preventDefault();
    if (b.classList.contains('on')) return stopSpeech();
    b.classList.add('on');
    await say(text, { accent: typeof accent === 'function' ? accent() : accent, rate });
    b.classList.remove('on');
  });
  return b;
}

/** Small accent switch. Without options it changes the learner's accent everywhere. */
export function accentChip({ value, onchange } = {}) {
  const now = value || S.profile.accent;
  const note = h('small', { class: 'accent-note' });
  const show = async a => { const { voice, exact } = await pickVoice(a); note.textContent = !voice ? 'no voice' : exact ? '' : `plays ${accentName(lang(voice))}`; };
  const select = h('select', {
    'aria-label': 'Accent', value: now,
    onchange: () => { onchange ? onchange(select.value) : profile({ accent: select.value }); show(select.value); },
  }, Object.entries(ACCENTS).map(([k, v]) => h('option', { value: k }, v)));
  show(now);
  return h('label', { class: 'accent' }, icon('sound', 16), select, note);
}

/* --------------------------------------------------- Microphone: STT, recorder */

const Recognition = window.SpeechRecognition || window.webkitSpeechRecognition;
export const canListen = () => !!Recognition;
const MIC_ERRORS = {
  'not-allowed': 'The microphone is blocked. Allow it in your browser, or type your answer.',
  'service-not-allowed': 'Speech recognition is not allowed here. You can type your answer.',
  'audio-capture': 'No microphone was found. You can type your answer.',
  network: 'Speech recognition needs the internet. You can type your answer.',
  'no-speech': 'Nothing was heard. Try again a little closer, or type your answer.',
};
let activeListen = null;

/** Speech to text. Resolves {text, error}; never rejects. The returned promise also has .stop(). */
export function listen({ lang: l = 'en-GB', onResult, onPartial, long = false } = {}) {
  if (!Recognition) return Object.assign(Promise.resolve({ text: '', error: 'This browser cannot turn speech into text. You can type your answer.' }), { stop() {} });
  activeListen?.stop();
  stopSpeech();
  const rec = new Recognition();
  rec.lang = l === 'en-scotland' || l === 'mixed' ? 'en-GB' : l;
  rec.interimResults = true;
  rec.continuous = long;
  let text = '', partial = '', error = '';
  const promise = new Promise(done => {
    let finished = false;
    const finish = () => {
      if (finished) return;
      finished = true;
      clearTimeout(limit);
      if (activeListen === promise) activeListen = null;
      const out = (text || partial).trim();
      if (out) onResult?.(out);
      done({ text: out, error: out ? '' : error || MIC_ERRORS['no-speech'] });
    };
    const limit = setTimeout(() => { try { rec.abort(); } catch { /* already stopped */ } finish(); }, long ? 180000 : 25000);
    rec.onresult = e => {
      touch();
      text = ''; partial = '';
      for (const r of e.results) {
        partial += `${r[0].transcript} `;
        if (r.isFinal) text += `${r[0].transcript} `;
      }
      if (long) text = '';
      onPartial?.(partial.trim());
    };
    rec.onerror = e => { if (e.error !== 'aborted') error = MIC_ERRORS[e.error] || 'The microphone did not work. You can type your answer.'; };
    rec.onend = finish;
    try { rec.start(); } catch { error = 'The microphone did not start. You can type your answer.'; finish(); }
  });
  promise.stop = () => { try { rec.stop(); } catch { /* not started */ } };
  activeListen = promise;
  return promise;
}

/** Mic button. onResult(text) after speech; onError(message) when it did not work. */
export function micBtn({ lang: l, onResult, onPartial, onError = toast, long, label = 'Speak' } = {}) {
  let session = null;
  const text = h('span', null, label);
  const b = h('button', { type: 'button', class: 'mic', 'aria-pressed': 'false' }, icon('speaking', 22), text);
  b.addEventListener('click', async () => {
    if (session) return session.stop();
    b.classList.add('on');
    b.setAttribute('aria-pressed', 'true');
    text.textContent = 'Listening… tap to stop';
    session = listen({ lang: l || S.profile.accent, long, onPartial });
    const { text: said, error } = await session;
    session = null;
    b.classList.remove('on');
    b.setAttribute('aria-pressed', 'false');
    text.textContent = label;
    if (said) onResult?.(said); else onError(error);
  });
  return b;
}

/**
 * Answer by voice or keyboard. onAnswer(text, {spoken}) runs when the learner presses the button.
 * opts: {onAnswer, button, placeholder, rows, lang, auto: send speech at once, long, typed: no microphone (chats)}
 */
export function answerBox({ onAnswer, button = 'Check', placeholder = 'Speak, or type here', rows = 1, lang: l, auto = false, long = false, typed = false } = {}) {
  let spoken = false;
  const note = h('p', { class: 'note', role: 'status' });
  const field = h(rows > 1 ? 'textarea' : 'input', {
    ...(rows > 1 ? { rows } : { type: 'text' }), class: 'field', placeholder, 'aria-label': placeholder,
    autocomplete: 'off', autocapitalize: 'off', spellcheck: 'false',
    oninput: () => { if (!field.value) spoken = false; },
    onkeydown: e => { if (e.key === 'Enter' && !e.shiftKey && !e.isComposing) { e.preventDefault(); send(); } },
  });
  const send = () => {
    const text = field.value.trim();
    if (!text) { note.textContent = 'Say or type something first.'; field.focus(); return; }
    note.textContent = '';
    onAnswer(text, { spoken });
  };
  const mic = micBtn({
    lang: l, long,
    onPartial: t => { field.value = t; },
    onResult: t => { field.value = t; spoken = true; note.textContent = auto ? '' : 'Correct anything it misheard, then press the button.'; if (auto) send(); },
    onError: m => { note.textContent = m; field.focus(); },
  });
  const el = h('div', { class: 'answer' }, field, h('div', { class: 'row' }, !typed && mic, btn(button, send, { kind: 'primary' })), note);
  return Object.assign(el, { field, clear() { field.value = ''; spoken = false; note.textContent = ''; } });
}

/** Record the learner's voice: const r = recorder(); await r.start(); const {blob, url, secs} = await r.stop() */
export function recorder() {
  let rec = null, stream = null, started = 0;
  const chunks = [];
  const release = () => stream?.getTracks().forEach(t => t.stop());
  return {
    supported: !!(navigator.mediaDevices?.getUserMedia && window.MediaRecorder),
    async start() {
      if (!this.supported) throw new Error('This browser cannot record sound.');
      try { stream = await navigator.mediaDevices.getUserMedia({ audio: true }); } catch { throw new Error('The microphone is blocked or missing.'); }
      chunks.length = 0;
      rec = new MediaRecorder(stream);
      rec.ondataavailable = e => { if (e.data.size) chunks.push(e.data); };
      rec.start();
      started = Date.now();
    },
    stop() {
      return new Promise(done => {
        if (!rec || rec.state === 'inactive') { release(); return done(null); }
        rec.onstop = () => {
          release();
          const blob = new Blob(chunks, { type: rec.mimeType || 'audio/webm' });
          done({ blob, url: URL.createObjectURL(blob), secs: (Date.now() - started) / 1000 });
        };
        rec.stop();
      });
    },
  };
}

/** Record button with a player underneath. onDone({blob, url, secs}) */
export function recordBox({ onDone, label = 'Record yourself' } = {}) {
  let r = null, last = null, busy = false;
  const out = h('div', { class: 'playback' });
  const text = h('span', null, label);
  const b = h('button', { type: 'button', class: 'mic record' }, icon('speaking', 22), text);
  const stop = async () => {
    const take = await r.stop();
    r = null;
    b.classList.remove('on');
    text.textContent = 'Record again';
    if (!take) return;
    if (last) URL.revokeObjectURL(last);
    last = take.url;
    fill(out, h('audio', { controls: true, src: take.url }));
    onDone?.(take);
  };
  b.addEventListener('click', async () => {
    if (busy) return;
    busy = true;
    try {
      if (r) await stop();
      else {
        stopSpeech();
        const next = recorder();
        await next.start();
        r = next;
        b.classList.add('on');
        text.textContent = 'Recording… tap to stop';
        leaving.add(() => { if (r === next) stop(); });
      }
    } catch (e) { fill(out, h('p', { class: 'note' }, e.message)); }
    busy = false;
  });
  return h('div', { class: 'recordbox' }, b, out);
}

/* ------------------------------------------------------------- Questions */

/**
 * One question. With `options` it shows choices (`answer` = index), otherwise a voice/typing box (`answers`).
 * onDone(correct, given, {spoken}) runs once, after the first try.
 */
export function question({ q, options, answer, answers = [], why, onDone, lang: l }) {
  const result = h('div', { class: 'result', role: 'status' });
  let done = false;
  const finish = (good, given, info = {}) => {
    const first = !done;
    done = true;
    const right = options ? options[answer] : answers[0];
    fill(result, h('p', { class: good ? 'good' : 'bad' }, icon(good ? 'check' : 'close', 18), good ? 'Right.' : ['Answer: ', h('strong', null, right)]),
      why && h('p', null, why));
    if (first) onDone?.(good, given, info);
  };
  const body = options
    ? h('div', { class: 'options' }, options.map((o, i) => h('button', {
      type: 'button', class: 'option',
      onclick: e => {
        if (done) return;
        e.currentTarget.classList.add(i === answer ? 'right' : 'wrong');
        e.currentTarget.parentNode.children[answer].classList.add('right');
        finish(i === answer, o);
      },
    }, o)))
    : answerBox({ lang: l, onAnswer: (text, info) => finish(isMatch(text, answers), text, info) });
  return h('div', { class: 'question' }, h('p', { class: 'q' }, q), body, result);
}

/* ---------------------------------------------------------------- Lookup */

/** Find a word: local decks and saved words first, then the free online dictionary. */
export async function lookup(raw) {
  const local = await data.findLocal(raw);
  if (local) return { from: 'decks', word: local };
  const forms = data.baseForms(raw);
  const mine = S.mine.words.find(w => !w.gone && w.senses.length && forms.includes(w.word.toLowerCase()));
  if (mine) return { from: 'mine', word: mine };
  const term = forms[0];
  if (!term) return { from: null, error: 'There is no word to look up here.' };
  let r;
  try { r = await fetch(`https://api.dictionaryapi.dev/api/v2/entries/en/${encodeURIComponent(term)}`); } catch {
    return { from: null, error: 'The online dictionary could not be reached. Try again when you are online.' };
  }
  if (r.status === 404) return { from: null, error: `“${term}” is not in the free dictionary.` };
  if (!r.ok) return { from: null, error: 'The online dictionary is busy. Try again in a minute.' };
  const [entry] = await r.json();
  return {
    from: 'online',
    word: {
      word: entry.word, ipa: entry.phonetic || entry.phonetics?.find(p => p.text)?.text || '',
      senses: entry.meanings.slice(0, 4).flatMap(m => m.definitions.slice(0, 2).map(d => ({ pos: m.partOfSpeech, def: d.definition, ex: d.example || '' }))),
    },
  };
}

/** Save a word to "My words" and to review. */
export function addMine(w) {
  const id = `mine-${normalise(w.word).replace(/[^a-z0-9]+/g, '-')}`;
  const old = S.mine.words.find(x => x.id === id);
  if (old && !old.gone && (old.senses.length || !w.senses?.length)) return false;
  const item = { id, word: w.word, ipa: w.ipa || '', senses: w.senses || [], ...(w.note && { note: w.note }), gone: false, u: Date.now() };
  if (old) Object.assign(old, item); else S.mine.words.push(item);
  if (S.srs[wordKey(id)]?.due > '9000') delete S.srs[wordKey(id)];
  srs.see(wordKey(id));
  addXp(2);
  return true;
}

/** Take a word off "My words" and out of review. */
export function dropMine(word) {
  const item = S.mine.words.find(x => !x.gone && normalise(x.word) === normalise(word));
  if (!item) return;
  Object.assign(item, { gone: true, u: Date.now() });
  const it = S.srs[wordKey(item.id)];
  if (it) Object.assign(it, { due: '9999-12-31', u: Date.now() });
  save();
}

/** Open the explanation of a word in a sheet. */
export async function showWord(raw) {
  const { body, el } = sheet(String(raw).trim(), h('p', { class: 'muted' }, 'Looking it up…'));
  const { from, word: w, error } = await lookup(raw);
  if (!el.isConnected) return;
  if (!w) return fill(body, h('p', null, error));
  const addBtn = btn('Add to my words', () => {
    addMine(w);
    fill(addBtn, icon('check', 18), 'Saved to my words');
    addBtn.disabled = true;
  }, { kind: 'primary', icon: 'plus' });
  fill(body,
    h('div', { class: 'row' }, h('strong', { class: 'big' }, w.word), h('span', { class: 'ipa' }, w.ipa), audioBtn(w.word)),
    w.senses.map(s => h('div', { class: 'sense-mini' }, h('p', null, s.pos && chip(s.pos), ' ', s.def || s.gloss), s.ur && urdu(s.ur), s.ex && h('p', { class: 'ex' }, s.ex))),
    w.implied && h('p', { class: 'callout' }, h('strong', null, 'What it implies: '), w.implied),
    from === 'online' ? addBtn : h('a', { class: 'btn ghost', href: `#/word/${w.id}`, onclick: () => el.close() }, 'Open the full card'));
}

/** Turn text into words that can be tapped for an explanation. */
export function tappable(text) {
  return String(text).split(/([\p{L}][\p{L}'’-]*)/u).map((part, i) => (i % 2
    ? h('span', { class: 'tap', role: 'button', tabindex: 0, onclick: () => showWord(part), onkeydown: e => { if (e.key === 'Enter') showWord(part); } }, part)
    : part));
}

/* ---------------------------------------------------------------- Router */

export const go = hash => { location.hash = hash; };
let turn = 0;
const leaving = new Set();
/** Run a function when the learner leaves this page. */
export const onLeave = fn => leaving.add(fn);

async function loadPage(page) {
  const file = page.file || `${page.route}.js`;
  try {
    return (await import(`./pages/${file}`)).default;
  } catch (err) {
    const there = await fetch(`js/pages/${file}`).then(r => r.ok, () => null);
    if (there) console.error(err);
    return { render: root => root.append(there
      ? emptyCard('This page did not open', 'Something went wrong while loading it. Reload the app and try again.', btn('Reload', () => location.reload(), { kind: 'primary' }))
      : there === null
        ? emptyCard(page.title, 'You are offline and this page is not saved on this device yet. Open it once while you are online.')
        : emptyCard(`${page.title}: coming soon`, 'This part is still being prepared. Everything else works.', h('a', { class: 'btn primary', href: '#/today' }, 'Back to today'))) };
  }
}

const practice = {
  render(root) {
    root.append(h('h1', null, 'Practice'), h('div', { class: 'grid' }, PAGES.filter(p => p.nav === 'practice').map(p =>
      h('a', { class: 'card link', href: `#/${p.route}` }, icon(p.icon, 26), h('div', null, h('h3', null, p.title), h('p', { class: 'muted' }, p.desc))))));
  },
};

/** Open an address such as '#/word/453'. The page gets render(root, ['453'], 'word'). */
export async function route(hash = location.hash) {
  const me = ++turn;
  let parts;
  try { parts = hash.replace(/^#\/?/, '').split('/').filter(Boolean).map(decodeURIComponent); } catch { parts = []; }
  const name = parts.shift() || 'today';
  for (const fn of leaving) { try { fn(); } catch (e) { console.error(e); } }
  leaving.clear();
  stopSpeech();
  activeListen?.stop();
  track(null);
  document.querySelectorAll('dialog[open]').forEach(d => d.close());
  const page = name === 'practice' ? { route: name, title: 'Practice', nav: 'main' } : PAGES.find(p => p.route === name);
  paintNav(page);
  const mod = name === 'practice' ? practice : page ? await loadPage(page)
    : { render: root => root.append(emptyCard('Page not found', 'There is no page at this address.', h('a', { class: 'btn primary', href: '#/today' }, 'Go to today'))) };
  if (me !== turn) return;
  const root = h('div', { class: `page page-${name}` });
  document.title = `${mod.title || page?.title || 'Not found'} · Fluent 180`;
  fill(document.getElementById('main'), root);
  window.scrollTo(0, 0);
  try {
    const cleanup = await mod.render(root, parts, name);
    if (typeof cleanup === 'function') { if (me === turn) onLeave(cleanup); else cleanup(); }
  } catch (err) {
    console.error(err);
    if (me === turn) fill(root, emptyCard('Something went wrong', 'This page could not be shown. Your progress is safe.', btn('Try again', () => route(), { kind: 'primary' })));
  }
}

/* ----------------------------------------------------------------- Shell */

function navLink(p, current) {
  return h('a', { href: `#/${p.route}`, class: p.route === current ? 'on' : '', 'aria-current': p.route === current ? 'page' : null }, icon(p.icon), h('span', null, p.title));
}
function paintNav(page) {
  const current = { word: 'vocab', about: 'settings' }[page?.route] || page?.route;
  const main = PAGES.filter(p => p.nav === 'main'), more = { route: 'practice', title: 'Practice', icon: 'practice' };
  fill(document.getElementById('tabs'), [...main.slice(0, 3), more, ...main.slice(3)].map(p => navLink(p, page?.nav === 'practice' ? 'practice' : current)));
  fill(document.getElementById('rail'), h('div', { class: 'brand' }, 'Fluent 180'),
    main.slice(0, 3).map(p => navLink(p, current)), h('hr'), PAGES.filter(p => p.nav === 'practice').map(p => navLink(p, current)), h('hr'),
    main.slice(3).map(p => navLink(p, current)), PAGES.filter(p => p.nav === 'side').map(p => navLink(p, current)));
}

let topShown = '';
function paintTop() {
  const secs = daySecs(), days = streak(), xp = S.log[dateKey()]?.xp || 0;
  const now = [dayNumber(), Math.floor(secs / 60), days, xp].join();
  if (now === topShown) return;
  topShown = now;
  fill(document.getElementById('top'),
    h('a', { href: '#/today', class: 'top-day' }, `Day ${dayNumber()}`),
    h('div', { class: 'top-bar', title: 'Time today, out of 8 hours' }, bar(secs / 28800, 'Time today'), h('small', null, `${duration(secs)} of 8 h`)),
    h('span', { class: 'top-stat', title: 'Days in a row' }, icon('flame', 18), String(days)),
    h('span', { class: 'top-stat', title: 'Points today' }, icon('star', 18), String(xp)),
    h('a', { href: '#/settings', class: 'top-settings', 'aria-label': 'Settings' }, icon('settings', 22)));
}

export function applyTheme() {
  const dark = S.settings.theme === 'dark' || (S.settings.theme === 'auto' && matchMedia('(prefers-color-scheme: dark)').matches);
  document.documentElement.dataset.theme = dark ? 'dark' : 'light';
  document.querySelector('meta[name=theme-color]').content = dark ? '#1b1815' : '#f8f2e7';
}

async function startWorker() {
  if (!('serviceWorker' in navigator)) return;
  navigator.serviceWorker.addEventListener('message', e => {
    if (e.data === 'updated') toast('A new version is ready.', { action: 'Reload', onaction: () => location.reload(), ms: 15000 });
  });
  try {
    await navigator.serviceWorker.register('sw.js');
    const reg = await navigator.serviceWorker.ready;
    // Files opened before the worker took over are handed to it, so they also work offline.
    // An observer, because a large file can still be on its way at this moment.
    new PerformanceObserver(list => {
      const used = list.getEntries().map(r => r.name).filter(u => u.startsWith(location.origin));
      if (used.length) reg.active.postMessage({ keep: [...new Set(used)] });
    }).observe({ type: 'resource', buffered: true });
  } catch (e) { console.warn('Offline mode is not available:', e.message); }
}

/** Start the app (called once by index.html). */
export function boot() {
  let saved = null;
  try { saved = JSON.parse(localStorage.getItem(KEY)); } catch { console.warn('Saved progress could not be read.'); }
  adopt(saved);
  wipeLibrary();
  applyTheme();
  matchMedia('(prefers-color-scheme: dark)').addEventListener('change', applyTheme);
  for (const e of ['pointerdown', 'keydown', 'wheel', 'touchmove', 'timeupdate']) {
    document.addEventListener(e, touch, { capture: true, passive: true });
  }
  document.addEventListener('visibilitychange', () => { tick(); if (document.hidden) flush(); });
  addEventListener('pagehide', () => { tick(); flush(); });
  // Another tab saved: take its news, so that neither tab overwrites the other.
  addEventListener('storage', e => {
    if (e.key !== KEY || !e.newValue) return;
    const other = JSON.parse(e.newValue);
    const reset = (other.resetAt || 0) > (S.resetAt || 0);
    adopt(reset ? other : mergeState(S, other));
    if (reset) { clearTimeout(saveTimer); saveTimer = null; location.reload(); return; } // lets go of the imported books
    applyTheme();
    paintTop();
  });
  setInterval(tick, 5000);
  freshDay();
  paintTop();
  data.index().then(() => { // it names the 18+ items, which must be known before the first page
    addEventListener('hashchange', () => route());
    route();
  });
  startWorker();
}
