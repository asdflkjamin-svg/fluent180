// Listening lessons and the accent game. The lesson parts at the top are shared with scenes, reading and library.
import { S, h, svg, fill, icon, btn, chip, urdu, bar, emptyCard, sheet, track, touch, addXp, doneBlock, dateKey, say, stopSpeech, audioBtn, accentChip, accentName, ACCENTS, micBtn, canListen, recordBox, answerBox, question, score, scoreView, normalise, tappable, showWord, addMine, todayBlock, pageState, savePage, onLeave } from '../core.js';
import * as data from '../data.js';
import { judge, feedback } from '../ai.js';

/* ------------------------------------------------------------ Small parts */

export const part = (title, ...children) => h('section', { class: 'part' }, h('h3', null, title), ...children);
/** "mixed" is not a voice: use the learner's own accent. */
export const voiceOf = accent => (ACCENTS[accent] ? accent : undefined);
const pauseIcon = () => svg('svg', { viewBox: '0 0 24 24', width: 26, height: 26, class: 'icon', 'aria-hidden': 'true' }, svg('path', { d: 'M8 5v14M16 5v14', 'stroke-width': 3 }));
const clock = secs => `${Math.floor(secs / 60)}:${String(Math.floor(secs % 60)).padStart(2, '0')}`;

/** Run fn again and again until the element is taken off the page. */
export function whileShown(el, fn, ms) {
  let seen = false;
  const timer = setInterval(() => {
    if (el.isConnected) { seen = true; fn(); } else if (seen) clearInterval(timer);
  }, ms);
  onLeave(() => clearInterval(timer));
}

/** Text as paragraphs of tappable words. _Underscores_ mark italics, as in Project Gutenberg files. */
export function prose(text, glossary = []) {
  const known = new Map(glossary.map(g => [normalise(g.w), g]));
  const words = s => tappable(s).map(node => {
    if (!(node instanceof Element) || !known.size) return node;
    const g = data.baseForms(node.textContent).map(f => known.get(normalise(f))).find(Boolean);
    if (!g) return node;
    const open = () => glossSheet(g);
    return h('span', { class: 'tap gloss', role: 'button', tabindex: 0, onclick: open, onkeydown: e => { if (e.key === 'Enter') open(); } }, node.textContent);
  });
  return String(text).trim().split(/\n\s*\n/).map(p => h('p', null, p.replace(/\s+/g, ' ').split(/_([^_]+)_/)
    .map((s, i) => (i % 2 ? h('em', null, words(s)) : words(s)))));
}

function addWordBtn(g) {
  const saved = () => { fill(b, icon('check', 18), h('span', null, 'Saved')); b.disabled = true; };
  const b = btn('Add to my words', () => { addMine({ word: g.w, senses: [{ pos: '', def: g.meaning, ur: g.ur || '', ex: g.ex || '' }] }); saved(); }, { icon: 'plus', small: true });
  if (S.mine.words.some(w => !w.gone && normalise(w.word) === normalise(g.w))) saved();
  return b;
}
function glossSheet(g) {
  const s = sheet(g.w, h('p', { class: 'def' }, g.meaning), g.ur && urdu(g.ur), h('div', { class: 'row' }, audioBtn(g.w), addWordBtn(g),
    !/\s/.test(g.w) && btn('More about this word', () => { s.close(); showWord(g.w); }, { kind: 'quiet', small: true })));
}

/** Words with meaning, Urdu, sound and "add to my words". */
export const wordNotes = (list = [], accent) => h('ul', { class: 'words notes' }, list.map(g => h('li', null,
  h('div', { class: 'ex' }, h('div', null, h('strong', null, g.w), h('p', null, g.meaning)), audioBtn(g.w, { accent })),
  g.ur && urdu(g.ur), addWordBtn(g))));

/* ------------------------------------------------------ Questions, answers */

const SMALL = new Set('a an the to of it is was are were be he she they we you i his her their its because in on at for by and that this so'.split(' '));
const NOT = new Set(['not', 'no', 'never', 'nothing', 'nobody', 'without', 'cannot']);
const NUMBERS = new Map('zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen twenty'.split(' ').map((w, i) => [w, String(i)])
  .concat([['thirty', '30'], ['forty', '40'], ['fifty', '50'], ['sixty', '60'], ['seventy', '70'], ['eighty', '80'], ['ninety', '90'], ['hundred', '100']]));

function distance(a, b) {
  let row = Array.from({ length: b.length + 1 }, (_, i) => i);
  for (let i = 1; i <= a.length; i++) {
    const next = [i];
    for (let j = 1; j <= b.length; j++) next[j] = Math.min(row[j] + 1, next[j - 1] + 1, row[j - 1] + (a[i - 1] === b[j - 1] ? 0 : 1));
    row = next;
  }
  return row[b.length];
}
function sameWord(a, b) {
  if (a === b) return true;
  if (/\d/.test(a + b)) return false;
  if (data.baseForms(a).some(f => data.baseForms(b).includes(f))) return true;
  const n = Math.min(a.length, b.length);
  return n >= 6 && a[0] === b[0] && distance(a, b) <= (n >= 10 ? 2 : 1); // a typing slip in a long word
}

/** Tolerant match: the main words of an accepted answer, in order, inside what was said. */
export function near(said, answers) {
  const tokens = t => normalise(t).split(' ').filter(Boolean).map(w => NUMBERS.get(w) || w);
  const got = tokens(said);
  if (!got.length) return false;
  return [].concat(answers).some(answer => {
    const all = tokens(answer), main = all.filter(w => !SMALL.has(w));
    if (all.join(' ') === got.join(' ')) return true;
    if (!main.length || all.some(w => NOT.has(w)) !== got.some(w => NOT.has(w))) return false;
    let at = 0, hits = 0;
    for (const w of main) {
      const i = got.findIndex((g, k) => k >= at && sameWord(g, w));
      if (i >= 0) { hits++; at = i + 1; }
    }
    return hits / main.length >= (main.length >= 5 ? 0.7 : 1);
  });
}

/** One question of a lesson: choices, or a typed/spoken answer with tolerant matching. onDone(good) runs after the first try, and again if the learner says a rejected answer was right. */
export function ask(q, { lang, onDone } = {}) {
  const done = good => { if (good) addXp(3); onDone?.(good); };
  if (q.options) return question({ ...q, onDone: done });
  const result = h('div', { class: 'result', role: 'status' });
  let first = true;
  const box = answerBox({
    lang,
    onAnswer(text) {
      const good = near(text, q.answers);
      const right = () => fill(result, h('p', { class: 'good' }, icon('check', 18), 'Right.'), normalise(text) !== normalise(q.answers[0]) && h('p', { class: 'muted' }, `Model answer: ${q.answers[0]}`), q.why && h('p', null, q.why));
      const now = first;
      first = false;
      if (good) { right(); if (now) done(true); return; }
      if (now) done(false);
      fill(result, h('p', { class: 'bad' }, icon('close', 18), 'Answer: ', h('strong', null, q.answers[0])), q.why && h('p', null, q.why),
        now && h('div', null, btn('My answer means the same', () => { right(); done(true); }, { kind: 'quiet', small: true })));
    },
  });
  return h('div', { class: 'question' }, h('p', { class: 'q' }, q.q), box, result);
}

/** Say or type something of your own, then get feedback (Gemini, or LanguageTool with a checklist). */
export function tryIt({ task, model, checklist, rows = 2, long = false, typed = false, lang, kind = 'speaking', button = 'Check my English', placeholder = 'Speak, or type here', onDone }) {
  const out = h('div');
  let busy = false, first = true;
  const box = answerBox({
    rows, long, typed, lang, button, placeholder,
    async onAnswer(text, { spoken }) {
      if (busy) return;
      busy = true;
      fill(out, h('p', { class: 'note', role: 'status' }, 'Checking…'));
      const r = await judge(text, { task, kind, spoken });
      busy = false;
      if (first) { first = false; addXp(5); }
      fill(out, feedback(r, { model, checklist }));
      onDone?.(text, { spoken });
    },
  });
  return h('div', { class: 'stack' }, box, out);
}

/** A longer spoken task: a clock that runs while the microphone is on, transcript, feedback, and a recording to listen back to. */
export function speakTask({ task, model, checklist, secs = 60, lang, kind, onDone }) {
  let spent = 0;
  const time = h('strong', null, clock(0)), progress = h('div', null, bar(0, 'Speaking time'));
  const box = tryIt({
    task, model, checklist, lang, kind, rows: 5, long: true, button: 'Get feedback', placeholder: 'Your words appear here. You can also type.', onDone,
  });
  const el = h('div', { class: 'stack' }, h('p', { class: 'big' }, task),
    h('div', { class: 'row spread' }, h('span', { class: 'muted' }, `Aim for ${secs} seconds. Keep talking, even with mistakes.`), h('span', null, time, ` of ${clock(secs)}`)), progress, box,
    part('Hear yourself', h('p', { class: 'muted' }, 'Say it once more and record it. Then listen back and compare. The recording stays on this device and is not saved.'), recordBox({ label: 'Record my voice' })));
  whileShown(el, () => {
    if (!box.querySelector('.mic.on')) return;
    spent += 0.5;
    time.textContent = clock(spent);
    fill(progress, bar(spent / secs, 'Speaking time'));
  }, 500);
  return el;
}

/** One line to hear and repeat. opts: {accent: () => code, who, hidden, onScore(ratio)} */
export function shadowLine(text, { accent = () => undefined, who, hidden = false, onScore } = {}) {
  const out = h('div', { class: 'stack' });
  const words = h('p', { class: 'line-text' });
  let first = true, recording = false;
  const reveal = on => fill(words, who && h('small', { class: 'muted' }, `${who} `), on ? text : btn('Show the text', () => reveal(true), { kind: 'quiet', small: true }));
  reveal(!hidden);
  const record = why => {
    if (recording) return fill(out.firstChild, why);
    recording = true;
    fill(out, h('p', { class: 'note', role: 'status' }, why), h('p', { class: 'note' }, 'You can still record yourself and compare with the voice.'), recordBox());
  };
  const el = h('div', { class: 'shadow-line' }, words, h('div', { class: 'row' }, audioBtn(text, { accent, label: hidden ? 'Listen to this line' : 'Listen' }),
    btn('Slower', () => say(text, { accent: accent(), rate: 0.7 }), { kind: 'quiet', small: true }),
    canListen() && micBtn({
      lang: accent(), label: 'Say it', onError: record,
      onResult(said) {
        const r = score(said, text);
        recording = false;
        reveal(true);
        fill(out, scoreView(r));
        if (first) { first = false; if (r.ratio >= 0.7) addXp(3); }
        onScore?.(r.ratio);
      },
    })), out);
  if (!canListen()) record('This browser cannot turn speech into text.');
  return el;
}

/** Hear a sentence, type it, see the difference word by word. */
function dictationLine(text, n, { accent, onScore }) {
  const out = h('div', { class: 'result', role: 'status' });
  const field = h('textarea', { class: 'field', rows: 2, placeholder: 'Type what you hear', 'aria-label': `Sentence ${n}: type what you hear`, autocomplete: 'off', autocapitalize: 'off', spellcheck: 'false',
    onkeydown: e => { if (e.key === 'Enter' && !e.shiftKey && !e.isComposing) { e.preventDefault(); check(); } } });
  let first = true;
  const check = () => {
    if (!field.value.trim()) { fill(out, h('p', { class: 'note' }, 'Type what you heard first, even a few words.')); return; }
    const r = score(field.value, text);
    fill(out, diffView(r));
    if (first) { first = false; if (r.ratio >= 0.8) addXp(3); onScore?.(r.ratio); }
  };
  return h('section', { class: 'card dictation' }, h('div', { class: 'row spread' }, h('strong', null, `Sentence ${n}`),
    h('div', { class: 'row' }, audioBtn(text, { accent, label: `Play sentence ${n}` }), btn('Slower', () => say(text, { accent: accent(), rate: 0.7 }), { kind: 'quiet', small: true }))),
  field, h('div', null, btn('Check', check, { kind: 'primary' })), out);
}
const diffView = r => h('div', { class: 'score' }, bar(r.ratio, 'Words right'), h('p', null, h('strong', null, `${Math.round(r.ratio * 100)}% `), `${r.words.filter(w => w.ok).length} of ${r.words.length} words.`),
  h('p', { class: 'score-line' }, r.words.map(({ w, ok }) => [h('span', { class: ok ? 'hit' : 'miss' }, w), ' '])),
  r.extra.length ? h('p', { class: 'muted' }, `Not in the sentence: ${r.extra.join(', ')}`) : null);

/* ----------------------------------------------------------------- Player */

const TUBE = 'https://www.youtube-nocookie.com';

/** Sound or video with start and end, speed and "back 5 seconds". Nothing is loaded before the learner presses play. → {el, pause()} */
export function player(media, { title = 'Recording', page } = {}) {
  return media.type === 'youtube' ? tubePlayer(media, title) : soundPlayer(media, title, page);
}
const speedMenu = (steps, set) => h('label', { class: 'speed' }, 'Speed ', h('select', { class: 'field', 'aria-label': 'Speed', value: '1', onchange: e => set(Number(e.target.value)) },
  steps.map(s => h('option', { value: String(s) }, `${s}×`))));

function soundPlayer(media, title, page) {
  const from = media.start || 0;
  const note = h('p', { class: 'note', role: 'status' });
  const audio = h('audio', { src: media.url, preload: 'none' });
  const end = () => media.end || (Number.isFinite(audio.duration) ? audio.duration : 0);
  const time = h('span', { class: 'muted time' }, media.end ? `0:00 / ${clock(media.end - from)}` : '0:00');
  const range = h('input', { type: 'range', min: 0, max: 1000, value: 0, 'aria-label': 'Position', disabled: true, oninput: () => { audio.currentTime = from + (end() - from) * range.value / 1000; } });
  const play = h('button', { type: 'button', class: 'play', 'aria-label': 'Play' }, icon('play', 26));
  const start = async () => {
    stopSpeech();
    if (audio.currentTime < from || (end() && audio.currentTime >= end() - 0.2)) { if (audio.readyState) audio.currentTime = from; }
    if (!audio.readyState) note.textContent = 'Loading…';
    try { await audio.play(); } catch (e) { if (e.name !== 'AbortError' && !audio.error) note.textContent = 'The sound could not start. Press play again.'; }
  };
  play.addEventListener('click', () => (audio.paused ? start() : audio.pause()));
  const paint = () => {
    const now = Math.max(0, audio.currentTime - from), all = Math.max(0, end() - from);
    if (all) range.value = 1000 * now / all;
    time.textContent = `${clock(now)}${all ? ` / ${clock(all)}` : ''}`;
  };
  const face = () => { fill(play, audio.paused ? icon('play', 26) : pauseIcon()); play.setAttribute('aria-label', audio.paused ? 'Play' : 'Pause'); };
  for (const e of ['play', 'pause', 'ended']) audio.addEventListener(e, face);
  audio.addEventListener('loadedmetadata', () => { if (from) audio.currentTime = from; range.disabled = false; });
  audio.addEventListener('playing', () => { note.textContent = ''; });
  audio.addEventListener('timeupdate', () => {
    if (media.end && audio.currentTime >= media.end && !audio.paused) audio.pause();
    paint();
  });
  audio.addEventListener('error', () => fill(note, navigator.onLine ? 'This recording could not be loaded. ' : 'You are offline, so the recording cannot be loaded. ', page && h('a', { href: page, target: '_blank', rel: 'noopener' }, 'Open its page'), page && '.'));
  const el = h('div', { class: 'card player' }, audio, h('div', { class: 'player-main' }, play, h('div', null, range, time)),
    h('div', { class: 'row' }, btn('Back 5 seconds', () => { if (audio.readyState) { audio.currentTime = Math.max(from, audio.currentTime - 5); start(); } }, { icon: 'left', small: true }),
      speedMenu([0.75, 0.9, 1, 1.1, 1.25], v => { audio.defaultPlaybackRate = audio.playbackRate = v; })), note);
  el.setAttribute('aria-label', title);
  return { el, pause: () => audio.pause() };
}

function tubePlayer(media, title) {
  const from = media.start || 0;
  const id = /^[\w-]{11}$/.test(media.yt) ? media.yt : '';
  const watchUrl = `https://www.youtube.com/watch?v=${id}${from ? `&t=${from}s` : ''}`;
  const screen = h('div', { class: 'screen' }), note = h('p', { class: 'note', role: 'status' });
  let frame = null, answered = false, state = -1, now = from, rate = 1, waited = 0, refused = false;
  const STUCK = 'The video has not started. Press play on the video. If it stays black, use the link below to watch it on YouTube, then come back.';
  const send = (func, ...args) => frame?.contentWindow?.postMessage(JSON.stringify({ event: 'command', func, args }), TUBE);
  const open = () => {
    stopSpeech();
    const q = new URLSearchParams({ autoplay: 1, playsinline: 1, rel: 0, enablejsapi: 1, origin: location.origin, hl: 'en' });
    if (from) q.set('start', Math.floor(from));
    if (media.end) q.set('end', Math.ceil(media.end));
    frame = h('iframe', { src: `${TUBE}/embed/${id}?${q}`, title, allow: 'autoplay; encrypted-media; picture-in-picture; fullscreen', allowfullscreen: true, referrerpolicy: 'strict-origin-when-cross-origin' });
    fill(screen, frame);
    controls.hidden = false;
  };
  // The embedded player reports its state by message, so no YouTube script runs in this app.
  const hear = e => {
    if (e.origin !== TUBE || e.source !== frame?.contentWindow) return;
    let m;
    try { m = JSON.parse(e.data); } catch { return; }
    answered = true;
    if (m.event === 'onError') refused = true, note.textContent = 'YouTube does not play this video here. Use the link below to watch it on YouTube, then come back.';
    if (m.event === 'onReady' && rate !== 1) send('setPlaybackRate', rate);
    if (typeof m.info?.playerState === 'number') state = m.info.playerState;
    if (typeof m.info?.currentTime === 'number') now = m.info.currentTime;
    if (state === 1) { waited = 0; if (note.textContent === STUCK) note.textContent = ''; touch(); if (media.end && now >= media.end) send('pauseVideo'); }
  };
  addEventListener('message', hear);
  onLeave(() => removeEventListener('message', hear));
  const jump = t => { send('seekTo', Math.max(from, t), true); send('playVideo'); };
  const controls = h('div', { class: 'row', hidden: true }, btn('Back 5 seconds', () => jump(now - 5), { icon: 'left', small: true }), btn('From the start', () => jump(from), { small: true }),
    speedMenu([0.75, 1, 1.25], v => { rate = v; send('setPlaybackRate', v); }));
  const poster = h('button', { type: 'button', class: 'poster', onclick: open }, h('span', { class: 'play' }, icon('play', 30)), h('strong', null, 'Play the video'), h('small', null, 'It loads from YouTube when you press.'));
  fill(screen, id ? poster : h('p', null, 'This video is not available.'));
  const el = h('div', { class: 'card player' }, screen, controls, h('p', { class: 'callout' }, h('strong', null, 'Turn captions off. '), 'If you see words on the video, press the CC button on the player. Reading them would do the listening for you.'), note,
    id && h('a', { href: watchUrl, target: '_blank', rel: 'noopener' }, 'Does it not play here? Watch it on YouTube'));
  whileShown(el, () => {
    if (!frame) return;
    if (!answered) frame.contentWindow?.postMessage(JSON.stringify({ event: 'listening', id: 1, channel: 'widget' }), TUBE);
    if (!answered && document.activeElement === frame) touch();
    if (state === -1 || state === 3) { if (++waited === 10 && !refused) note.textContent = STUCK; } else waited = 0;
  }, 1000);
  return { el, pause: () => send('pauseVideo') };
}

/* ------------------------------------------------------------ Lesson flow */

/** Saved progress of one lesson: {at, max, done, marks: {step: [0..1, ...]}} */
export const progress = (page, id) => (pageState(page).items ||= {})[id] || null;
function keep(page, id) {
  const items = (pageState(page).items ||= {});
  return (items[id] ||= { at: 0, max: 0, done: '', marks: {} });
}

/**
 * Walk through a lesson. opts: {page, id, title, chips, media: player or null, finish: () => nodes,
 * steps: [{id, name, media: show the player (true: above the step, 'below': under it), skill: [skill, block], draw: mark => nodes}]}. mark(i, ratio) saves a result.
 */
export function flow(root, { page, id, title, chips = [], media, steps, finish }) {
  const rec = keep(page, id);
  let at = Math.min(rec.at, steps.length - 1);
  const head = h('div', { class: 'stack' }), stage = h('div', { class: 'stack stage' }), foot = h('div', { class: 'sticky' });
  const film = h('div', { hidden: true }, media?.el);
  root.append(h('header', { class: 'stack' }, h('h1', null, title), h('div', { class: 'row' }, chips)), head, film, stage, foot);
  const leave = () => {
    stopSpeech();
    stage.querySelectorAll('.mic.on').forEach(b => b.click());
  };
  onLeave(leave);
  const show = (i, scroll = true) => {
    leave();
    at = i;
    const step = steps[i];
    rec.at = i;
    rec.max = Math.max(rec.max, i);
    savePage(page);
    if (step.skill) track(...step.skill);
    fill(head, h('nav', { class: 'seg steps', 'aria-label': 'Steps' }, steps.map((s, k) => h('button', {
      type: 'button', class: k === i ? 'on' : '', disabled: k > rec.max && !rec.done, 'aria-current': k === i ? 'step' : null, onclick: () => show(k),
    }, `${k + 1}. ${s.name}`))), bar((i + 1) / steps.length, 'Lesson progress'));
    const tab = head.querySelector('.on');
    tab.parentNode.scrollLeft = tab.offsetLeft - tab.parentNode.offsetLeft - 40;
    media?.pause();
    film.hidden = !step.media;
    film.style.order = step.media === 'below' ? 1 : 0; // moving the element itself would reload the video
    foot.style.order = 2;
    fill(stage, step.draw((k, ratio) => { (rec.marks[step.id] ||= [])[k] = Math.round(ratio * 100) / 100; savePage(page); }));
    fill(foot, btn('Back', () => show(at - 1), { icon: 'left', disabled: i === 0 }), btn(i === steps.length - 1 ? 'Finish' : `Next: ${steps[i + 1].name}`, () => (at === steps.length - 1 ? end() : show(at + 1)), { kind: 'primary' }));
    if (scroll) window.scrollTo(0, 0);
  };
  const end = async () => {
    leave();
    media?.pause();
    if (!rec.done) addXp(10);
    Object.assign(rec, { done: dateKey(), at: 0, max: steps.length - 1 });
    savePage(page);
    film.hidden = true;
    fill(head); fill(foot);
    const results = steps.map(s => [s.name, (rec.marks[s.id] || []).filter(n => typeof n === 'number')]).filter(([, m]) => m.length);
    fill(stage, h('section', { class: 'card finish' }, h('h2', null, 'Done'),
      results.length ? h('ul', { class: 'words notes' }, results.map(([name, m]) => h('li', { class: 'row spread' }, h('span', null, name), h('strong', null, `${Math.round(100 * m.reduce((a, b) => a + b, 0) / m.length)}%`)))) : null,
      await finish?.(), h('div', { class: 'row' }, h('a', { class: 'btn primary', href: '#/today' }, 'Back to today'), h('a', { class: 'btn', href: `#/${page}` }, 'All lessons'), btn('Go through it again', () => show(0), { kind: 'quiet' }))));
    window.scrollTo(0, 0);
  };
  show(at, false);
}

/** The list page of a lesson type. opts: {page, items, today: [ids], filters: [[label, x => value, value => name]], group: x => heading, chips: x => nodes, note: x => text, noun} */
export function browse(root, { page, items, today = [], filters, group, chips, note, noun = 'lesson' }) {
  const out = h('div', { class: 'stack' });
  const card = x => {
    const rec = progress(page, x.id);
    return h('a', { class: 'card lesson', href: `#/${page}/${x.id}` }, h('h3', null, x.title), note(x) && h('p', { class: 'muted' }, note(x)),
      h('div', { class: 'row' }, chips(x), rec?.done ? chip('Done', 'good') : rec?.max > 0 && chip('Started', 'warn')));
  };
  const select = (label, options) => h('select', { class: 'field', 'aria-label': label, onchange: () => draw() }, h('option', { value: '' }, label), options.map(([v, n]) => h('option', { value: v }, n)));
  const menus = filters.map(([label, get, name]) => ({ get, el: select(label, [...new Set(items.map(get))].sort().map(v => [v, name(v)])) }));
  const state = select('Done or not', [['no', 'Not done'], ['yes', 'Done']]);
  function draw() {
    const hits = items.filter(x => menus.every(m => !m.el.value || m.get(x) === m.el.value) && (!state.value || !!progress(page, x.id)?.done === (state.value === 'yes')));
    const groups = new Map();
    for (const x of hits) { const g = group?.(x) || ''; groups.set(g, [...(groups.get(g) || []), x]); }
    fill(out, h('p', { class: 'muted', role: 'status' }, `${hits.length} ${noun}${hits.length === 1 ? '' : 's'}`), !hits.length && h('p', null, 'Nothing matches. Clear a filter.'),
      [...groups].map(([name, list]) => h('section', { class: 'stack' }, name && h('h2', null, name), h('div', { class: 'grid' }, list.map(card)))));
  }
  draw();
  const now = items.filter(x => today.includes(x.id));
  root.append(...(now.length ? [h('section', { class: 'stack' }, h('h2', null, 'For today'), h('div', { class: 'grid' }, now.map(card)))] : []),
    h('div', { class: 'media-filters' }, menus.map(m => m.el), state), out);
}

export const soon = (title, text) => emptyCard(title, text, h('a', { class: 'btn primary', href: '#/today' }, 'Back to today'));
export const notHere = page => emptyCard('This lesson is not here yet', 'Its content arrives soon. If you are offline, try again when you are connected.', h('a', { class: 'btn primary', href: `#/${page}` }, 'See all lessons'));

/* ---------------------------------------------------------------- Lessons */

function lesson(root, x) {
  let accent = voiceOf(x.accent);
  const voice = () => accent;
  const chooser = () => accentChip({ value: accent, onchange: a => { accent = a; } });
  const questions = (list, mark) => list.map((q, i) => h('section', { class: 'card' }, ask(q, { lang: x.accent, onDone: good => mark(i, good ? 1 : 0) })));
  const media = player(x.media, { title: x.title, page: x.source?.page });
  const steps = [
    { id: 'prepare', name: 'Prepare', draw: () => [
      h('p', null, 'Learn these words first. You will hear them in the recording.'), wordNotes(x.prepare, accent),
      x.accent_notes?.length && h('div', { class: 'callout' }, h('strong', null, `The accent: ${accentName(x.accent)}`), h('ul', null, x.accent_notes.map(n => h('li', null, n)))),
      x.source && h('p', { class: 'muted' }, 'Source: ', x.source.page ? h('a', { href: x.source.page, target: '_blank', rel: 'noopener' }, x.source.name) : x.source.name, x.source.licence && ` (${x.source.licence})`)] },
    { id: 'listen', name: 'Listen', media: true, draw: () => [
      h('p', { class: 'big' }, 'Listen once without stopping and without reading.'),
      h('p', null, 'Ask yourself: who is speaking, what is it about, and how do they feel? You do not need every word. Then listen a second time and go back where you got lost.')] },
    { id: 'gist', name: 'Main idea', media: true, draw: mark => questions(x.gist || [], mark) },
    { id: 'detail', name: 'Details', media: true, draw: mark => [h('p', null, 'Answer in a few words. Listen again as often as you like.'), questions(x.detail || [], mark)] },
    { id: 'dictation', name: 'Dictation', draw: mark => [h('div', { class: 'row spread' }, h('p', null, 'Listen, then type exactly what you hear.'), chooser()),
      x.dictation.map((s, i) => dictationLine(s, i + 1, { accent: voice, onScore: r => mark(i, r) }))] },
    { id: 'text', name: x.transcript ? 'Transcript' : 'Summary', media: true, draw: () => (x.transcript
      ? [h('p', null, 'Listen again and read along. Tap any word for its meaning.'), h('article', { class: 'card reader' }, prose(x.transcript, x.prepare))]
      : [h('p', null, 'There is no transcript for this one, because the text belongs to its makers. This is our summary.'), h('article', { class: 'card reader' }, prose(x.summary, x.prepare), h('div', null, audioBtn(x.summary, { accent: voice })))]) },
    { id: 'shadow', name: 'Shadow', draw: mark => [h('div', { class: 'row spread' }, h('p', null, 'Listen, then copy the rhythm and the tune.'), chooser()),
      x.shadow.map((s, i) => h('section', { class: 'card' }, shadowLine(s, { accent: voice, onScore: r => mark(i, r) })))] },
    { id: 'speak', name: 'Speak', draw: () => h('section', { class: 'card' }, speakTask({
      task: x.speak, model: x.summary, lang: x.accent, checklist: ['I said the main idea in my first sentence.', 'I gave at least two details from the recording.', 'I used one or two of the new words.', 'I spoke for about a minute without long stops.'] })) },
  ].filter(s => !(['gist', 'detail', 'dictation', 'shadow'].includes(s.id) && !x[s.id]?.length));
  for (const s of steps) s.skill = ['listening'];
  flow(root, {
    page: 'listening', id: x.id, title: x.title, media, steps,
    chips: [chip(accentName(x.accent), 'accent-chip'), chip(x.kind), chip(x.level), chip(`${x.mins} min`)],
    async finish() {
      const ids = (await todayBlock('listening'))?.lessons || [];
      const left = ids.find(i => !progress('listening', i)?.done);
      if (ids.includes(x.id) && !left) doneBlock('listening');
      return ids.includes(x.id) ? h('p', null, left ? h('a', { class: 'test-link', href: `#/listening/${left}` }, 'Go to today’s next lesson') : 'That was the last listening lesson for today.') : null;
    },
  });
}

/* ------------------------------------------------------------ Accent game */

const PAIRS = [ // the same sentence twice, with one word changed in the second
  ['I left the car in the park after dark.', 'I left the card in the park after dark.'], ['Could you pass me a bottle of water?', 'Could you pass me the bottle of water?'],
  ['She can’t dance, but she loves the music.', 'She can dance, but she loves the music.'], ['We need a better letter by Thursday.', 'We need a better letter by Tuesday.'],
  ['He bought thirty new shirts for work.', 'He bought thirteen new shirts for work.'], ['The boat will leave in the morning.', 'The vote will leave in the morning.'],
  ['I’d rather walk than wait for the bus.', 'I’d rather work than wait for the bus.'], ['They live near the hospital, don’t they?', 'They leave near the hospital, don’t they?'],
  ['My brother heard the bird first.', 'My brother hurt the bird first.'], ['Tell me about the last film you saw.', 'Tell me about the best film you saw.'],
  ['The price of rice went up again.', 'The price of ice went up again.'], ['There’s no point in going out tonight.', 'There’s no point in going out late.'],
  ['Actually, the schedule is on the other wall.', 'Actually, the schedule is on the outer wall.'], ['It’s a pretty little city by the river.', 'It’s a pretty little city by a river.'],
  ['We are eating later than usual today.', 'We are meeting later than usual today.'], ['Take the tomatoes out of the fridge.', 'Take the potatoes out of the fridge.'],
];
const CLUES = {
  'en-GB': 'No “r” sound in “car” or “dark”. “Can’t” has a long “ah”.', 'en-US': 'A clear “r” in “car”. The “t” in “water” sounds like a quick “d”.',
  'en-AU': '“Day” moves towards “die”, and “r” is silent at the end.', 'en-IN': 'Even rhythm: each syllable gets similar time. “t” and “d” are heavier.',
  'en-IE': '“r” is clear, and “th” may sound like a soft “t”.', 'en-scotland': '“r” is tapped or rolled, and vowels are short.',
  'en-CA': 'Close to American; listen to “out” and “about”.', 'en-ZA': 'Clipped vowels, and “r” is often silent at the end.', 'en-NZ': '“Fish” sounds near “fush”, and “bed” near “bid”.',
};

/** Accents that this device really has a voice for. */
async function accentsHere() {
  const synth = window.speechSynthesis;
  if (!synth) return [];
  if (!synth.getVoices().length) {
    await new Promise(done => { const t = setTimeout(done, 1500); synth.addEventListener('voiceschanged', () => { clearTimeout(t); done(); }, { once: true }); });
  }
  const all = synth.getVoices();
  return Object.keys(ACCENTS).filter(a => all.some(v => (a === 'en-scotland' ? /^en/i.test(v.lang) && /scot|fiona/i.test(v.name + v.lang) : v.lang.replace('_', '-').toLowerCase() === a.toLowerCase())));
}
const pick = list => list[Math.floor(Math.random() * list.length)];
const mix = list => list.map(v => [Math.random(), v]).sort((a, b) => a[0] - b[0]).map(([, v]) => v);
const GAMES = [['which', 'Which accent?'], ['same', 'Same or different?'], ['type', 'Type it']];

async function ears(root) {
  const have = await accentsHere();
  if (have.length < 2) {
    root.append(emptyCard(have.length ? 'This device has only one English accent' : 'This device has no English voice',
      `${have.length ? `You can hear ${accentName(have[0])} here, and the game needs at least two accents. ` : ''}You can add more English voices in your system’s text-to-speech settings. The lessons use real recordings, so you can train every accent there.`,
      h('a', { class: 'btn primary', href: '#/listening' }, 'Open the lessons')));
    return;
  }
  // The learner's own choice of accents first, at most three at a time.
  const pool = [...have.filter(a => S.profile.accents.includes(a)), ...have.filter(a => !S.profile.accents.includes(a))].slice(0, 3);
  const scores = (pageState('listening').ears ||= {});
  const modes = h('div', { class: 'seg', role: 'group', 'aria-label': 'Game' }), stage = h('section', { class: 'card' }), table = h('section', { class: 'card' });
  let mode = 'which', last = null;
  root.append(h('p', null, `The same sentence, in ${pool.map(accentName).join(', ')}. These are your device’s voices; the lessons have real speakers.`), modes, stage, table);

  const paintScores = () => fill(table, h('h2', null, 'Your ear, accent by accent'), h('div', { class: 'skillbars' }, pool.map(a => {
    const s = scores[a] || { right: 0, total: 0 };
    return h('div', null, h('span', null, accentName(a)), bar(s.total ? s.right / s.total : 0, accentName(a)), h('span', null, s.total ? `${s.right} of ${s.total}` : 'not yet'));
  })));
  const count = (accents, good) => {
    for (const a of accents) { const s = (scores[a] ||= { right: 0, total: 0 }); s.total++; if (good) s.right++; }
    if (good) addXp(3);
    savePage('listening');
    paintScores();
  };
  const again = () => h('div', { class: 'stack' }, h('strong', null, 'Compare'), pool.map(a => h('div', { class: 'ex' }, h('p', null, h('strong', null, `${accentName(a)}: `), CLUES[a]), audioBtn(last[0], { accent: a, label: `Hear it in ${accentName(a)}` }))));

  function round() {
    stopSpeech();
    let pair;
    do pair = pick(PAIRS); while (pair === last);
    last = pair;
    const accent = pick(pool), result = h('div', { class: 'stack', role: 'status' });
    const playBtn = (label, fn) => { const b = btn(label, async () => { b.disabled = true; await fn(); b.disabled = false; }, { kind: 'primary', icon: 'sound' }); return h('div', null, b); };
    const close = (good, accents, ...more) => {
      count(accents, good);
      fill(result, h('p', { class: good ? 'good' : 'bad' }, icon(good ? 'check' : 'close', 18), good ? 'Right.' : 'Not this time.'), more, again(), h('div', null, btn('Next sentence', round, { kind: 'primary' })));
    };
    const choices = (list, right, done) => {
      const box = h('div', { class: 'options' }, list.map(([value, label]) => h('button', { type: 'button', class: 'option', onclick: e => {
        if (box.dataset.done) return;
        box.dataset.done = '1';
        [...box.children][list.findIndex(([v]) => v === right)].classList.add('right');
        if (value !== right) e.currentTarget.classList.add('wrong');
        done(value === right);
      } }, label)));
      return box;
    };
    if (mode === 'which') {
      fill(stage, h('p', { class: 'q' }, 'Which accent is this?'), playBtn('Play the sentence', () => say(pair[0], { accent })),
        choices(pool.map(a => [a, accentName(a)]), accent, good => close(good, [accent], h('p', null, `It was ${accentName(accent)}: “${pair[0]}”`))), result);
    } else if (mode === 'same') {
      const [one, two] = mix(pool), same = Math.random() < 0.5, second = same ? pair[0] : pair[1];
      fill(stage, h('p', { class: 'q' }, 'Two speakers, two accents. Do they say the same words?'), playBtn('Play both', async () => { if ((await say(pair[0], { accent: one })).finished) await say(second, { accent: two }); }),
        choices([['same', 'The same words'], ['different', 'Different words']], same ? 'same' : 'different', good => close(good, [one, two],
          h('p', null, `${accentName(one)}: “${pair[0]}”`), h('p', null, `${accentName(two)}: “${second}”`))), result);
    } else {
      const field = h('input', { type: 'text', class: 'field', placeholder: 'Type what you hear', 'aria-label': 'Type what you hear', autocomplete: 'off', autocapitalize: 'off', spellcheck: 'false', onkeydown: e => { if (e.key === 'Enter' && !e.isComposing) check(); } });
      const checkBtn = btn('Check', () => check());
      const check = () => {
        if (!field.value.trim() || checkBtn.disabled) return;
        checkBtn.disabled = true;
        const r = score(field.value, pair[0]);
        close(r.ratio >= 0.9 && !r.extra.length, [accent], diffView(r), h('p', null, `The accent was ${accentName(accent)}.`));
      };
      fill(stage, h('p', { class: 'q' }, 'Type what you heard.'), playBtn('Play the sentence', () => say(pair[0], { accent })), field, h('div', null, checkBtn), result);
    }
  }
  const setMode = m => { mode = m; fill(modes, GAMES.map(([k, label]) => h('button', { type: 'button', class: k === m ? 'on' : '', 'aria-pressed': String(k === m), onclick: () => setMode(k) }, label))); round(); };
  setMode('which');
  paintScores();
}

export default {
  route: 'listening', title: 'Listening',
  async render(root, [id]) {
    track('listening');
    const all = await data.listening();
    if (id && id !== 'ears') {
      const x = all.find(l => l.id === id);
      root.append(h('a', { href: '#/listening' }, 'All listening lessons'));
      if (x) lesson(root, x); else root.append(notHere('listening'));
      return;
    }
    root.append(h('h1', null, 'Listening'), h('nav', { class: 'seg', 'aria-label': 'Listening' }, [['', 'Lessons'], ['ears', 'Accent game']].map(([k, label]) =>
      h('a', { href: k ? `#/listening/${k}` : '#/listening', class: k === (id || '') ? 'on' : '', 'aria-current': k === (id || '') ? 'page' : null }, label))));
    if (id === 'ears') return void await ears(root);
    if (!all.length) { root.append(soon('Listening lessons: content arrives soon', 'You will hear podcasts, talks and stories in many accents. Until then, try the accent game.')); return; }
    browse(root, {
      page: 'listening', items: all, today: (await todayBlock('listening'))?.lessons,
      filters: [['Any accent', x => x.accent, accentName], ['Any kind', x => x.kind, k => k[0].toUpperCase() + k.slice(1)]],
      chips: x => [chip(accentName(x.accent), 'accent-chip'), chip(x.kind), chip(x.level)], note: x => `${x.source?.name || ''}${x.source?.name ? ', ' : ''}${x.mins} min`,
    });
  },
};
