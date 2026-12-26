// Tests, built on this device: weekly test, level test every 30 days, placement test on day 1.
// A test in progress lives in the page state, so that a reload or a break does not lose it.
import { S, h, fill, icon, btn, chip, urdu, bar, emptyCard, track, addXp, addSlip, save, doneBlock, srs, wordKey, dateKey, dayNumber, normalise, score, say, stopSpeech, answerBox, todayBlock, pageState, savePage, profile, go, onLeave } from '../core.js';
import * as data from '../data.js';
import { usesWord } from '../ai.js';
import { accepts, slipOf, promptView } from './grammar.js';
import { voiceOf } from './listening.js';
import { talkTask } from './speaking.js';
import { editor, countdown, checker } from './writing.js';
import { meanings, mixed, senseItems } from './culture.js';
import { testName } from './progress.js';

const st = () => pageState('tests');
const keep = () => savePage('tests');
const LEVELS = ['A1', 'A2', 'B1', 'B2', 'C1', 'C2'];
const PARTS = { vocab: ['Vocabulary', 'vocab'], grammar: ['Grammar', 'grammar'], listening: ['Dictation', 'listening'], culture: ['Slang and culture', 'culture'], writing: ['Writing', 'writing'], talk: ['Speaking', 'speaking'] };
const NAMES = { weekly: 'Weekly test', level: 'Level test', placement: 'Placement test' };
const average = l => (l.length ? l.reduce((a, b) => a + b, 0) / l.length : null);
const plural = (n, one, many = `${one}s`) => `${n} ${n === 1 ? one : many}`;
const PLAYS = 3; // times a dictation line may be heard

/* ------------------------------------------------------------ Questions */
// An item: {type: 'choice' | 'word' | 'drill' | 'dictation', q, ex?, ur?, options?, answer?, accept?, right, level?, key?, slip...}

/** Only letters, spaces, hyphens and apostrophes: safe inside a regular expression, too. */
const typeable = w => /^[a-z][a-z' -]*$/i.test(w) && normalise(w).length > 1;
const formsOf = w => [w.word, ...(w.family || []).map(f => f.form)].filter(Boolean);

/** A word's example with the word taken out: {text, form} or null */
function gapOf(w) {
  const ex = w.senses[0]?.ex || '';
  for (const f of formsOf(w).filter(typeable).sort((a, b) => b.length - a.length)) {
    const m = ex.match(new RegExp(`(^|[^\\p{L}])(${f})(?![\\p{L}])`, 'iu'));
    if (m) { const at = m.index + m[1].length; return { form: m[2], text: `${ex.slice(0, at)}_____${ex.slice(at + m[2].length)}` }; }
  }
  return null;
}

const choiceItem = (w, pool, extra) => {
  const s = senseItems(w)[0], m = s && meanings(s, pool);
  return m && { type: 'choice', q: `What does “${w.word}” mean${extra ? ' here' : ''}?`, ex: s.ex, ...m, right: s.gloss, word: w.word, key: wordKey(w.id), why: s.def };
};
const gapItem = w => {
  const g = gapOf(w), s = w.senses[0];
  return g && { type: 'word', q: 'Which word is missing?', ex: g.text, hint: `It means: ${s.gloss}. It starts with “${g.form[0]}”.`, accept: [g.form, ...formsOf(w)], right: g.form, whole: s.ex, key: wordKey(w.id), why: s.def };
};
const urduItem = w => {
  const s = w.senses[0];
  return typeable(w.word) && s.ur && { type: 'word', q: 'Say or type this in English.', ur: s.ur, hint: `${s.pos ? `${s.pos[0].toUpperCase()}${s.pos.slice(1)}, it` : 'It'} starts with “${w.word[0]}”.`, accept: formsOf(w), right: w.word, whole: gapOf(w) ? s.ex : '', key: wordKey(w.id), why: s.def };
};
const drillItem = (u, d) => ({ type: 'drill', unit: u.title, level: u.level || '', drill: { type: d.type, prompt: d.prompt, answers: d.answers, options: d.options, why: d.why || '' } });
const usable = u => (u?.drills || []).filter(d => d.type !== 'say' && d.answers?.length && (d.type !== 'choose' || d.options?.length));

/** Take n items, each made by make(x); x that cannot be used are skipped. */
function take(list, n, make) {
  const out = [];
  while (out.length < n && list.length) { const item = make(list.shift()); if (item) out.push(item); }
  return out;
}

/** Drills from as many different units as possible. */
function grammarItems(units, n) {
  const stacks = mixed(units).map(u => [u, mixed(usable(u))]).filter(([, d]) => d.length), out = [];
  while (out.length < n && stacks.some(([, d]) => d.length)) for (const [u, d] of stacks) if (d.length && out.length < n) out.push(drillItem(u, d.pop()));
  return out;
}
function dictationItems(lessons, spare, n) {
  const fit = s => { const words = s.split(/\s+/).length; return words >= 4 && words <= 22; };
  const lines = mixed(lessons).map(l => mixed((l.dictation || []).filter(fit)).map(text => ({ type: 'dictation', text, accent: voiceOf(l.accent) || '' }))), out = [];
  while (out.length < n && lines.some(l => l.length)) for (const l of lines) if (l.length && out.length < n) out.push(l.pop());
  // Before the lessons arrive, example sentences of the words do the job.
  for (const text of mixed(spare.filter(fit))) { if (out.length >= n) break; out.push({ type: 'dictation', text, accent: '' }); }
  return out;
}

/* ---------------------------------------------------------------- Build */

/** Days covered by the weekly test: the last finished week, or the days so far in week 1. */
function weekDays(now = dayNumber()) {
  const end = now % 7 === 0 ? now : Math.floor(now / 7) * 7 || now, from = Math.max(1, end - 6);
  return Array.from({ length: end - from + 1 }, (_, i) => from + i);
}

async function buildWeekly() {
  const days = weekDays(), plans = (await Promise.all(days.map(data.day))).filter(Boolean);
  if (!plans.length) return null;
  const all = (id, get) => [...new Set(plans.flatMap(p => { const b = p.blocks.find(x => x.id === id); return (b && get(b)) || []; }))];
  const safe = l => l.filter(w => !data.isAdult(w.id));
  const [words, expr, light, grammar, lessons, culture] = await Promise.all([data.words(all('vocab', b => [...(b.words || []), ...(b.life || [])])), data.words(all('vocab', b => b.expr)), data.wordIndex(), data.grammar(), data.listening(), data.culture()]);
  const pool = safe([...words, ...expr]), glosses = [...pool.flatMap(senseItems), ...mixed(safe(light)).slice(0, 80)];
  const slang = mixed(safe(expr).filter(w => w.safe || w.register === 'slang')), order = mixed(safe(words).concat(safe(expr).filter(w => !slang.includes(w))));
  const units = all('grammar', b => b.unit).map(id => grammar.find(u => u.id === id)).filter(Boolean);
  const mine = all('listening', b => b.lessons).map(id => lessons.find(l => l.id === id)).filter(Boolean);
  const cards = all('scene', b => b.culture).map(id => culture.find(c => c.id === id)).filter(c => c?.lines?.length);
  const topics = all('speaking', b => b.talk), use = mixed(safe(words).filter(w => typeable(w.word))).slice(0, 4).map(w => w.word);
  const known = c => {
    const inTitle = l => normalise(l).split(' ').filter(w => w.length > 3 && normalise(c.title).includes(w)).length;
    const line = [...c.lines].sort((a, b) => inTitle(a) - inTitle(b))[0], others = mixed([...cards, ...culture].filter(x => x.id !== c.id && x.kind === c.kind)).concat(mixed(culture.filter(x => x.id !== c.id)));
    const options = mixed([c.title, ...[...new Set(others.map(x => x.title))].slice(0, 3)]);
    return options.length === 4 && { type: 'choice', q: 'Someone says this. What is it about?', ex: line, options, answer: options.indexOf(c.title), right: c.title, word: line, key: `c:${c.id}`, why: c.what };
  };
  const theme = plans.at(-1).theme;
  return {
    kind: 'weekly', day: days.at(-1), from: days[0],
    parts: [
      { id: 'vocab', items: [...take(order, 8, w => choiceItem(w, glosses, true)), ...take(order, 6, gapItem), ...take(order, 6, urduItem)] },
      { id: 'grammar', items: grammarItems(units, 8) },
      { id: 'listening', items: dictationItems(mine.length ? mine : lessons, pool.map(w => w.senses[0]?.ex || ''), 5) },
      { id: 'culture', items: [...take(slang, 5, w => choiceItem(w, glosses, true)), ...take(mixed(cards), 3, known)] },
      { id: 'writing', mins: 10, min: 80, prompt: `Write a message of about 80 words to a friend about something that happened to you this week. Theme: ${theme.toLowerCase()}.${use.length ? `\nTry to use two of these words: ${use.join(', ')}.` : ''}` },
      { id: 'talk', secs: 60, prompt: topics.length ? mixed(topics)[0] : 'The best moment of your week' },
    ].filter(p => !p.items || p.items.length),
  };
}

const ESSAYS = ['Some people say that students learn better alone. Others believe that learning in a group is better. Discuss both views and give your own opinion.', 'Many people now work from home. What are the advantages and disadvantages for workers and for companies?',
  'Social media has made people less sociable. How far do you agree?', 'In many countries, young people are leaving villages for big cities. Why is this happening, and is it a good thing?',
  'Some people think governments should spend more on public transport than on roads. Do you agree?', 'Is it better to follow a plan in life or to take chances as they come? Give reasons and examples.'];
const CUES = ['Describe a person who has taught you something important. Say who they are, what they taught you, and why it still matters.', 'Describe a place that has changed a lot. Say where it is, what it was like before, what changed, and how you feel about it.',
  'Describe a difficult decision you made. Say what the choice was, what you did, and whether you would do the same again.', 'Describe a skill you learnt as an adult. Say how you learnt it, what was hard, and how you use it.',
  'Describe a time when you disagreed with someone. Say what it was about, how you handled it, and what you learnt.', 'Describe something you hope to do in the next five years. Say what it is, why it matters, and what could stop you.'];

async function buildLevel(kind) {
  const small = kind === 'placement', [light, grammar, lessons] = await Promise.all([data.wordIndex(), data.grammar(), data.listening()]);
  if (!light.length) return null;
  const words = light.filter(w => !data.isAdult(w.id) && w.gloss && typeable(w.word.split(' / ')[0])), size = {}, vocab = [];
  // A1 and A2 have few cards, so they count as one group.
  const groups = { A2: ['A1', 'A2'], B1: ['B1'], B2: ['B2'], C1: ['C1'], C2: ['C2'] }, counts = small ? [5, 6, 7, 7, 5] : [8, 10, 12, 12, 10];
  Object.entries(groups).forEach(([level, from], i) => {
    const here = mixed(words.filter(w => from.includes(w.level)));
    size[level] = here.length;
    vocab.push(...take(here, counts[i], w => { const m = meanings(w, words); return m && { type: 'choice', q: `What does “${w.word}” mean?`, ...m, right: w.gloss, word: w.word, level }; }));
  });
  const units = {}, drills = [], most = small ? 8 : 15;
  for (const u of grammar) if (usable(u).length) (units[u.level || ''] ||= []).push(u);
  const levels = Object.keys(units).sort();
  levels.forEach((l, i) => drills.push(...grammarItems(units[l], Math.floor(most / levels.length) + (i < most % levels.length ? 1 : 0))));
  const n = Math.round(dayNumber() / 30) % ESSAYS.length;
  return {
    kind, day: dayNumber(), size,
    parts: [
      { id: 'vocab', items: vocab }, { id: 'grammar', items: drills }, { id: 'listening', items: dictationItems(lessons, [], small ? 3 : 6) },
      ...(small ? [] : [{ id: 'writing', mins: 25, min: 150, prompt: `${ESSAYS[n]}\nWrite at least 150 words.` }, { id: 'talk', secs: 120, prompt: CUES[n] }]),
    ].filter(p => !p.items || p.items.length),
  };
}

/* -------------------------------------------------------------- Scoring */

/** Is this answer right? Dictation gives a part of a point. */
function pointsOf(x, given) {
  if (x.type === 'choice') return given === x.answer ? 1 : 0;
  if (!given) return 0;
  if (x.type === 'dictation') { const r = score(given, x.text); return Math.max(0, r.ratio - 0.05 * r.extra.length); }
  if (x.type === 'drill') return accepts(x.drill, given) ? 1 : 0;
  const said = normalise(given);
  return x.accept.some(a => normalise(a) === said) || (x.whole && normalise(x.whole) === said) || (said.includes(' ') && usesWord(given, x.right)) ? 1 : 0;
}

/** Wrong answer → what is shown, and what goes to "Your mistakes" (always a whole clause). */
function missOf(x, given) {
  const yours = x.type === 'choice' ? x.options[given] || '' : given || '';
  if (x.type === 'drill') { const s = slipOf(x.drill, yours); return { q: x.drill.prompt, yours, right: s.right, why: x.drill.why, slip: yours && { kind: 'grammar', rule: x.unit, ...s } }; }
  if (x.type === 'dictation') return { q: 'Dictation', yours, right: x.text, why: '', slip: yours && { kind: 'listening', rule: 'Dictation', wrong: yours, right: x.text } };
  if (x.type === 'choice') return { q: x.word, yours, right: x.right, why: x.why || '', slip: yours && !x.key?.startsWith('c:') && { kind: 'vocab', rule: 'Word meaning', wrong: `${x.word} means ${yours}`, right: `${x.word} means ${x.right}` } };
  const swap = x.whole && x.whole.replace(new RegExp(x.right, 'i'), yours);
  return { q: x.ex || x.ur, ur: !x.ex, yours, right: x.right, why: x.why, slip: yours && { kind: 'vocab', rule: 'Word choice', wrong: swap || yours, right: x.whole || x.right } };
}

/** Straight lines between points: [[input, level number]] */
function along(points, v) {
  if (v <= points[0][0]) return points[0][1];
  for (let i = 1; i < points.length; i++) if (v <= points[i][0]) { const [a, x] = points[i - 1], [b, y] = points[i]; return x + (y - x) * (v - a) / (b - a); }
  return points.at(-1)[1];
}
const levelName = n => LEVELS[Math.min(5, Math.max(0, Math.round(n) - 1))];
const numberOf = level => LEVELS.indexOf(level) + 1;

/** Work out all totals of a result again from its counts. Level numbers: A1 = 1 … C2 = 6. */
function settle(t) {
  for (const p of t.parts) {
    if (p.how) { p.level = p.num ? levelName(p.num) : ''; continue; }
    p.ratio = p.total ? p.points / p.total : null;
    if (t.kind === 'weekly' || p.ratio === null) continue;
    // Four options: one wrong guess in three takes a point away again. "I don't know" costs nothing.
    const known = ([right, wrong, all]) => (all ? Math.max(0, right - wrong / 3) / all : 0);
    if (p.id === 'vocab') {
      p.share = Object.fromEntries(Object.entries(p.by).map(([l, c]) => [l, known(c)]));
      t.known = Math.round(Object.entries(t.size).reduce((n, [l, size]) => n + size * (p.share[l] || 0), 0));
      p.num = 1 + Object.values(p.share).reduce((a, b) => a + b, 0);
    } else if (p.id === 'grammar') p.num = 2 + 3 * average(Object.values(p.by).map(([right, , all]) => right / all)); // the units go from B1 to C1
    else p.num = along([[0.3, 1], [0.5, 2], [0.7, 3], [0.85, 4], [0.97, 5], [1, 5.2]], p.ratio);
    p.level = levelName(p.num);
  }
  // Your own ratings are shown, but they do not count.
  const real = t.parts.filter(p => p.how !== 'self');
  if (t.kind === 'weekly') t.ratio = average(real.filter(p => p.ratio !== null && !p.how).map(p => p.ratio));
  else {
    const n = average(real.filter(p => p.num).map(p => p.num));
    t.level = n ? levelName(n) : '';
    t.ratio = n ? (n - 1) / 5 : null;
  }
  t.u = Date.now();
}

async function finish(live) {
  const t = { id: live.id, t: Date.now(), kind: live.kind, day: live.day, from: live.from, size: live.size, parts: [], missed: [] };
  let right = 0;
  for (const p of live.parts) {
    if (p.items) {
      if (p.skipped) { t.parts.push({ id: p.id, points: 0, total: 0, by: {} }); continue; }
      const out = { id: p.id, points: 0, total: 0, by: {} };
      p.items.forEach((x, i) => {
        const given = p.answers?.[i], points = pointsOf(x, given), good = points >= (x.type === 'dictation' ? 0.95 : 1);
        const c = (out.by[x.level || ''] ||= [0, 0, 0]);
        out.points += points; out.total++; c[2]++;
        if (good) { c[0]++; right++; } else {
          if (given !== undefined && given !== null && given !== '') c[1]++;
          const { slip, ...m } = missOf(x, given);
          if (slip) addSlip({ why: m.why, ...slip });
          t.missed.push({ ...m, part: p.id, level: x.level || '', typed: x.type === 'word' || x.type === 'drill' && !x.drill.options?.length, slip: slip ? `${normalise(slip.wrong)}>${normalise(slip.right)}` : '' });
        }
        // Words of the week: a miss comes back tomorrow, a good answer counts when the word was due.
        if (live.kind === 'weekly' && x.key) { if (!good) srs.answer(x.key, false); else if (srs.get(x.key)?.due <= dateKey()) srs.answer(x.key, true); }
      });
      t.parts.push(out);
    } else if (p.num) t.parts.push({ id: p.id, how: p.how, num: p.num, ratio: null, band: p.band || 0, text: (p.id === 'talk' ? p.talk?.text : p.w?.text) || '' });
  }
  settle(t);
  st().live = null;
  keep();
  if (t.ratio === null && !t.parts.some(p => p.how)) return null;
  t.ratio ??= 0;
  addXp(2 * right + 10);
  for (const old of S.tests.slice(0, -5)) if (old.missed) { old.missed = []; old.u = Date.now(); } // the lists live on in "Your mistakes"
  S.tests.push(t);
  save();
  const b = await todayBlock('test');
  if (b?.kind === live.kind && live.day === dayNumber()) doneBlock('test');
  return t;
}

/* -------------------------------------------------------------- Running */

const CAN = {
  writing: ['Short, simple sentences about things I know.', 'A simple text that hangs together. I often search for words.', 'A clear, detailed text. Some mistakes, but the meaning is always clear.', 'Well organised, in the right tone, with few mistakes.', 'Precise and natural, like an educated native writer.'],
  talk: ['Short phrases with many stops.', 'Simple sentences. I could go on, with pauses to look for words.', 'Fluent enough. I explained my ideas with some mistakes.', 'Flowing and well organised. I rarely searched for words.', 'Effortless and exact, with fine shades of meaning.'],
};

function run(root, live) {
  const head = h('div', { class: 'stack' }), stage = h('div', { class: 'stack stage' });
  fill(root, head, stage);
  let moving = 0;
  onLeave(() => { moving++; });
  const next = () => {
    const p = live.parts[live.at[0]];
    live.at = p.items && !p.skipped && live.at[1] < p.items.length - 1 ? [live.at[0], live.at[1] + 1] : [live.at[0] + 1, 0];
    show();
  };
  const back = () => {
    const [i, k] = live.at;
    live.at = k ? [i, k - 1] : i ? [i - 1, Math.max(0, (live.parts[i - 1].items?.length || 1) - 1)] : live.at;
    show();
  };
  async function show() {
    const me = ++moving;
    stopSpeech();
    stage.querySelectorAll('.mic.on').forEach(b => b.click());
    keep();
    const p = live.parts[live.at[0]];
    window.scrollTo(0, 0);
    if (!p) {
      const t = await finish(live);
      if (me !== moving) return;
      if (t) go(`#/tests/result/${t.id}`); else { fill(head); fill(stage, emptyCard('No result', 'You did not answer anything, so nothing was saved.', h('a', { class: 'btn primary', href: '#/tests' }, 'All tests'))); }
      return;
    }
    const [name, skill] = PARTS[p.id], total = p.items?.length || 1;
    track(skill, 'test');
    fill(head, h('div', { class: 'row spread' }, h('strong', null, `Part ${live.at[0] + 1} of ${live.parts.length}: ${name}`), p.items && h('span', { class: 'muted' }, `${live.at[1] + 1} of ${total}`)), bar((live.at[0] + live.at[1] / total) / live.parts.length, 'Test'));
    if (p.items) fill(stage, item(p, live.at[1])); else fill(stage, p.id === 'writing' ? writing(p) : talk(p));
    if (matchMedia('(pointer: fine)').matches) stage.querySelector('.field')?.focus({ preventScroll: true });
  }

  const foot = (...more) => h('div', { class: 'row spread' }, btn('Back', back, { icon: 'left', small: true, disabled: !live.at[0] && !live.at[1] }), more);
  const skip = (p, text = 'Skip this part') => btn(text, () => { p.skipped = true; live.at = [live.at[0] + 1, 0]; show(); }, { kind: 'quiet', small: true });

  function item(p, i) {
    const x = p.items[i], answers = (p.answers ||= []);
    p.skipped = false;
    const set = value => { answers[i] = value; next(); };
    const choice = (options, value) => h('div', { class: 'options' }, options.map((o, k) => h('button', { type: 'button', class: `option ${answers[i] === value(k) ? 'on' : ''}`, onclick: () => set(value(k)) }, o)));
    const typed = (button = 'Next') => { const box = answerBox({ button, onAnswer: text => set(text) }); box.field.value = answers[i] || ''; return box; };
    const dontKnow = btn('I don’t know', () => set(x.type === 'choice' ? null : ''), { kind: 'quiet', small: true });
    if (x.type === 'dictation') return dictation(p, x, i, set);
    if (x.type === 'drill') {
      const d = x.drill;
      return h('section', { class: 'card test-item' }, promptView(d.prompt), d.type === 'choose' ? choice(d.options, k => d.options[k]) : typed(), foot(dontKnow));
    }
    return h('section', { class: 'card test-item' }, x.ex && h('div', { class: 'callout' }, h('p', { class: 'big' }, x.ex)), h('p', { class: 'q' }, x.q), x.ur && urdu(x.ur), x.hint && h('p', { class: 'muted' }, x.hint),
      x.type === 'choice' ? choice(x.options, k => k) : typed(), foot(dontKnow));
  }

  function dictation(p, x, i, set) {
    const heard = (p.heard ||= []), note = h('p', { class: 'note', role: 'status' });
    const face = () => { const left = PLAYS - (heard[i] || 0); play.disabled = left <= 0; note.textContent = left < PLAYS ? `You can hear it ${left > 0 ? plural(left, 'more time') : 'no more'}.` : `You can hear it ${PLAYS} times.`; };
    const play = btn('Play the sentence', async () => {
      play.disabled = true;
      const r = await say(x.text, { accent: x.accent || undefined });
      if (!r.accent) { note.textContent = 'This device has no English voice, so this part cannot run here. Skip it: it will not count.'; return; }
      heard[i] = (heard[i] || 0) + 1;
      keep();
      face();
    }, { kind: 'primary', icon: 'sound' });
    const field = h('textarea', { class: 'field', rows: 3, value: p.answers[i] || '', placeholder: 'Type what you hear', 'aria-label': 'Type what you hear', autocomplete: 'off', autocapitalize: 'off', spellcheck: 'false', oninput: () => { p.answers[i] = field.value; keep(); } });
    face();
    return h('section', { class: 'card test-item' }, h('p', { class: 'q' }, 'Listen, then type exactly what you hear.'), h('div', null, play), note, field,
      h('div', null, btn('Next', () => { if (!field.value.trim() && !heard[i]) { note.textContent = 'Play the sentence first.'; return; } set(field.value.trim()); }, { kind: 'primary' })), foot(skip(p, 'I can’t listen now: skip this part')));
  }

  /** The learner's own rating, used when Gemini did not give one. */
  function rating(p, onChange) {
    const el = h('section', { class: 'card' });
    const draw = () => fill(el, h('h2', null, 'How was it?'), p.how === 'gemini' ? h('p', null, `Gemini puts this at about ${levelName(p.num)}.`)
      : [h('p', null, 'Which line describes it best? Be honest: this is your own rating, so it is shown in the result but does not count.'),
        h('div', { class: 'options' }, CAN[p.id].map((text, k) => h('button', { type: 'button', class: `option ${p.num === k + 2 ? 'on' : ''}`, 'aria-pressed': String(p.num === k + 2), onclick: () => { p.num = k + 2; p.how = 'self'; keep(); draw(); onChange(); } }, text)))]);
    draw();
    return Object.assign(el, { draw });
  }
  const onward = p => {
    const last = live.at[0] === live.parts.length - 1, b = btn(last ? 'Finish the test' : 'Next part', () => { if (!p.num) { note.textContent = 'Rate yourself first, or skip this part.'; return; } next(); }, { kind: 'primary' }), note = h('p', { class: 'note', role: 'status' });
    return h('div', { class: 'stack' }, h('div', null, b), note, foot(btn('Skip this part', () => { p.num = 0; p.how = ''; next(); }, { kind: 'quiet', small: true })));
  };

  function writing(p) {
    const w = (p.w ||= { text: '' }), clock = countdown(w, p.mins), rate = rating(p, () => {}), last = () => w.rep && { text: w.checked, rep: w.rep };
    const ed = editor({ value: w.text, min: p.min, label: 'Your text', set: t => { w.text = t; keep(); }, onType: () => clock.start() });
    return [h('section', { class: 'card' }, h('h2', null, 'Your task'), h('p', { class: 'written' }, p.prompt)), clock.el, ed, h('p', { class: 'note' }, 'Check your text only when you have finished.'),
      checker({ label: 'I have finished: check it', text: () => w.text, task: p.prompt, last, onReport(text, rep) {
        Object.assign(w, { checked: text, rep });
        // IELTS bands and CEFR levels, as the exam boards match them.
        if (rep.gem?.band) Object.assign(p, { how: 'gemini', band: rep.gem.band, num: along([[2, 1], [3, 2], [4.5, 3], [6, 4], [7.5, 5], [9, 6]], rep.gem.band) });
        keep();
        rate.draw();
      } }), rate, onward(p)];
  }
  function talk(p) {
    const d = (p.talk ||= { stage: 'plan', notes: '', text: '', secs: 0 }), rate = rating(p, () => {});
    return [talkTask({ topic: p.prompt, task: `A talk of ${p.secs} seconds: ${p.prompt}`, saved: d, store: keep, limit: p.secs, onReport(text, secs, r) {
      if (r.source === 'gemini' && numberOf(r.level)) Object.assign(p, { how: 'gemini', num: numberOf(r.level) });
      keep();
      rate.draw();
    } }), rate, onward(p)];
  }
  show();
}

/* --------------------------------------------------------------- Result */

function result(root, t) {
  const box = h('div', { class: 'stack stage' });
  const paint = () => {
    const level = t.kind !== 'weekly', pct = r => `${Math.round(r * 100)}%`, parts = t.parts || [], own = parts.some(p => p.how === 'self'), vocab = parts.find(p => p.id === 'vocab' && p.share);
    const value = p => (p.how ? `${p.band ? `Band ${p.band.toFixed(1)}, ` : ''}${p.level}${p.how === 'self' ? ', your rating' : ''}` : p.ratio === null ? 'skipped' : level ? `${p.level} (${pct(p.ratio)})` : pct(p.ratio));
    const missed = t.missed || [];
    fill(box, h('h1', null, testName(t)), h('p', { class: 'muted' }, new Date(t.t).toLocaleDateString('en-GB', { weekday: 'long', day: 'numeric', month: 'long', year: 'numeric' })),
      h('section', { class: 'card' }, level
        ? (t.level ? [h('p', { class: 'muted' }, 'Your English is about'), h('p', { class: 'band' }, t.level), h('div', { class: 'callout' }, h('strong', null, 'This is a rough estimate. '), 'It comes from a short sample and simple rules, not from an official exam, and it can be wrong by a whole level. Use it to compare yourself with your own next test.')]
          : h('p', null, 'There is not enough to estimate a level. Your own ratings are below.'))
        : [h('p', { class: 'band' }, pct(t.ratio)), h('p', null, t.ratio >= 0.85 ? 'This week is yours. Keep going.' : t.ratio >= 0.6 ? 'Most of it has stuck. The rest comes back in Review.' : 'A lot was new this week. Go through your mistakes below, then take the test again in a few days.')]),
      h('section', { class: 'card' }, h('h2', null, 'Skill by skill'), h('div', { class: 'result-parts' }, parts.map(p => h('div', null, h('div', { class: 'row spread' }, h('span', null, PARTS[p.id]?.[0] || p.id), h('strong', null, value(p))),
        bar(p.how || level ? (p.num || 0) / 6 : p.ratio || 0, PARTS[p.id]?.[0])))), own && h('p', { class: 'note' }, 'Your own ratings are not part of the total. With a free Gemini key, writing and speaking are judged too.')),
      vocab && h('section', { class: 'card' }, h('h2', null, 'Your vocabulary'), h('p', null, `You probably know about ${t.known} of the ${Object.values(t.size).reduce((a, b) => a + b, 0)} words and phrases in this course.`), h('div', { class: 'skillbars' }, Object.entries(vocab.share).map(([l, r]) => h('div', null, h('span', null, l === 'A2' ? 'A1–A2' : l), bar(r, l), h('span', null, pct(r))))),
        h('p', { class: 'note' }, 'Counted from a small sample of each level. It does not include words that are not in this course.')),
      t.kind === 'placement' && t.level && h('section', { class: 'card' }, h('h2', null, 'Set your level'), h('p', null, `Your level in Settings is ${S.profile.level}.`), h('div', null, btn(`Set it to ${suggested(t.level)}`, e => { profile({ level: suggested(t.level) }); e.currentTarget.disabled = true; fill(e.currentTarget, icon('check', 18), h('span', null, 'Saved')); }))),
      parts.filter(p => p.text).map(p => h('details', { class: 'card' }, h('summary', null, p.id === 'talk' ? 'What you said' : 'What you wrote'), h('p', { class: 'written' }, p.text))),
      missed.length > 0 && h('section', { class: 'card' }, h('h2', null, `To look at again: ${missed.length}`), missed.map(m => h('div', { class: 'fix' }, m.ur ? urdu(m.q) : m.part === 'grammar' ? promptView(m.q) : h('p', { class: 'muted' }, m.q), h('p', null, m.yours ? [h('s', null, m.yours), ' → '] : null, h('strong', null, m.right)), m.why && h('p', { class: 'muted' }, m.why),
        m.typed && m.yours && h('div', null, btn('My answer was also right', () => {
          const p = parts.find(x => x.id === m.part), c = p.by[m.level], slip = S.slips.find(s => s.id === m.slip);
          p.points++; c[0]++; c[1]--;
          missed.splice(missed.indexOf(m), 1);
          if (slip) Object.assign(slip, { box: 3, u: Date.now() });
          settle(t);
          save();
          paint();
        }, { kind: 'quiet', small: true }))))),
      h('div', { class: 'row' }, h('a', { class: 'btn primary', href: '#/today' }, 'Back to today'), h('a', { class: 'btn', href: '#/tests' }, 'All tests')));
  };
  paint();
  root.append(box);
}
const suggested = level => (numberOf(level) <= 3 ? 'B1' : numberOf(level) >= 5 ? 'C1' : 'B2');

/* ---------------------------------------------------------------- Pages */

// The minutes must match the test blocks in build/make_days.py.
const ABOUT = {
  weekly: { mins: 40, text: 'Words, grammar, dictation and slang from your week, then a short message and a one-minute talk.' },
  level: { mins: 70, text: 'A sample of words from every level, grammar, dictation, a timed text of 150 words and a two-minute talk. It gives a rough CEFR level for each skill.' },
  placement: { mins: 15, text: 'The short version of the level test: words, grammar and dictation. No writing and no talk.' },
};
const same = (live, kind) => live?.kind === kind && live.parts?.length;

async function start(root, kind) {
  const live = st().live, mine = same(live, kind);
  const begin = async e => {
    e.currentTarget.disabled = true;
    const t = await (kind === 'weekly' ? buildWeekly() : buildLevel(kind));
    if (!t?.parts.some(p => p.items)) { fill(root, emptyCard('The test could not be built', 'Its words and lessons are not on this device yet. Try again when you are online.', h('a', { class: 'btn primary', href: '#/today' }, 'Back to today'))); return; }
    st().live = { id: `t-${Date.now()}`, at: [0, 0], ...t };
    keep();
    run(root, st().live);
  };
  const days = weekDays(), name = kind === 'weekly' ? `Weekly test, days ${days[0]} to ${days.at(-1)}` : NAMES[kind];
  root.append(h('a', { href: '#/tests' }, 'All tests'), h('h1', null, mine && live.kind === 'weekly' ? `Weekly test, days ${live.from} to ${live.day}` : name),
    h('section', { class: 'card' }, h('p', null, ABOUT[kind].text), h('ul', { class: 'rules' }, h('li', null, `It takes about ${ABOUT[kind].mins} minutes. You can stop and go on later.`), h('li', null, 'Do not use a dictionary. “I don’t know” is a good answer: guessing hides what you need to learn.'), h('li', null, 'You see the right answers at the end. Your mistakes go to Review.')),
      live && !mine && h('p', { class: 'callout warn' }, `You have an unfinished ${NAMES[live.kind].toLowerCase()}. Starting this one deletes it.`),
      h('div', { class: 'row' }, mine && btn('Go on', () => run(root, live), { kind: 'primary' }), btn(mine ? 'Start again' : 'Start the test', begin, { kind: mine ? 'ghost' : 'primary' }))));
}

function hub(root) {
  const n = dayNumber(), days = weekDays(), nextLevel = Math.ceil(n / 30) * 30, live = st().live;
  const card = (kind, title, text) => h('a', { class: 'card link', href: `#/tests/${kind}` }, icon('tests', 26), h('div', null, h('h3', null, title), h('p', { class: 'muted' }, text)));
  root.append(h('h1', null, 'Tests'), live?.parts?.length ? h('section', { class: 'card' }, h('h2', null, `Unfinished: ${NAMES[live.kind].toLowerCase()}`), h('div', null, h('a', { class: 'btn primary', href: `#/tests/${live.kind}` }, 'Go on'))) : '',
    h('div', { class: 'stack' }, card('weekly', `Weekly test, days ${days[0]} to ${days.at(-1)}`, n < 7 ? 'Your first real one is on day 7. You can already test the days so far.' : ABOUT.weekly.text),
      card('level', 'Level test', `${ABOUT.level.text} ${n % 30 === 0 ? 'It is due today.' : `The next one is on day ${nextLevel}.`}`), card('placement', 'Placement test', ABOUT.placement.text)));
  const list = [...S.tests].sort((a, b) => b.t - a.t);
  root.append(h('section', { class: 'card' }, h('h2', null, 'Results'), list.length ? h('ul', { class: 'words' }, list.map(t => h('li', null, h('a', { class: 'plain-row', href: `#/tests/result/${t.id}` }, h('span', null, h('strong', null, testName(t)), h('small', null, dateKey(new Date(t.t)))), chip(t.level ? `about ${t.level}` : `${Math.round((t.ratio || 0) * 100)}%`, 'accent-chip'))))) : h('p', { class: 'muted' }, 'No results yet.')));
}

export default {
  route: 'tests', title: 'Tests',
  async render(root, [kind, id]) {
    if (kind === 'result') {
      const t = S.tests.find(x => String(x.id) === id);
      root.append(h('a', { href: '#/tests' }, 'All tests'));
      if (t) result(root, t); else root.append(emptyCard('This result is not here', 'It may be on another device. Sync in Settings to see it.'));
      return;
    }
    if (NAMES[kind]) return void await start(root, kind);
    hub(root);
  },
};
