import { S, h, fill, icon, btn, chip, urdu, bar, track, addXp, doneBlock, srs, wordKey, dueSlips, answerSlip, slipOpen, isMatch, normalise, score, scoreView, audioBtn, answerBox, question, emptyCard, route, showWord } from '../core.js';
import * as data from '../data.js';
import { usesWord } from '../ai.js';
import { anyWord, wordCard } from './vocab.js';

const ROUND = 15;
const KIND = { w: 'Word', x: 'Expression', g: 'Grammar', p: 'Sound', c: 'Culture', slip: 'Your mistake' };
const reps = key => S.srs[key]?.seen || 0;

/** The example with the word hidden, or '' when it cannot be hidden. */
function gapped(w) {
  const ex = w.senses[0]?.ex || '';
  const forms = [w.word, ...(w.family || []).map(f => f.form)].sort((a, b) => b.length - a.length);
  for (const f of forms) {
    const at = ex.toLowerCase().indexOf(f.toLowerCase());
    if (at >= 0) return `${ex.slice(0, at)}_____${ex.slice(at + f.length)}`;
  }
  return '';
}

/** Grade buttons shown after the reveal. suggested: what the check thinks. */
const grade = (suggested, done, spoken) => h('div', { class: 'row grade' },
  btn('I knew it', () => done(true, spoken), { kind: suggested === false ? 'ghost' : 'primary', icon: 'check' }),
  btn('Not yet', () => done(false, spoken), { kind: suggested === false ? 'primary' : 'ghost' }));

/** Meaning -> word. */
function recallWord(w, done) {
  const out = h('div', { class: 'stack' }), s = w.senses[0] || {}, gap = gapped(w);
  const reveal = (good, spoken, said) => {
    ask.hidden = true;
    fill(out, said && h('p', { class: good ? 'good' : 'bad' }, icon(good ? 'check' : 'close', 18), good ? 'Yes.' : `You said “${said}”.`),
      h('div', { class: 'row' }, h('strong', { class: 'big' }, w.word), h('span', { class: 'ipa' }, w.ipa), audioBtn(w.word)),
      s.ex && h('div', { class: 'ex' }, h('q', null, s.ex), audioBtn(s.ex)), w.implied && h('p', { class: 'callout' }, w.implied),
      grade(good, done, spoken), h('details', null, h('summary', null, 'Show the full card'), wordCard(w)));
  };
  const ask = h('div', { class: 'stack' },
    answerBox({ button: 'Check', placeholder: 'Say or type the word', auto: true, onAnswer: (t, { spoken }) => reveal(isMatch(t, w.word) || (normalise(t).split(' ').length > 1 && usesWord(t, w.word)), spoken, t) }),
    h('div', null, btn('Show the answer', () => reveal(false, false, ''), { kind: 'quiet' })));
  return [h('p', { class: 'muted' }, 'Which word is this?'), h('p', { class: 'q' }, s.def || s.gloss), s.ur && urdu(s.ur), gap && h('p', { class: 'muted' }, gap), ask, out];
}

/** Word -> meaning, or a sentence of your own. */
function recallMeaning(w, done) {
  const out = h('div', { class: 'stack' }), only = w.recognise_only;
  const reveal = (good, spoken) => {
    ask.hidden = true;
    fill(out, good !== null && h('p', { class: good ? 'good' : 'bad' }, good ? 'You used it. Does your meaning match?' : `Your sentence does not use “${w.word}”.`),
      w.senses.map(s => h('div', { class: 'sense-mini' }, h('p', null, s.pos && chip(s.pos), ' ', s.def), s.ur && urdu(s.ur), s.ex && h('p', { class: 'ex' }, s.ex))),
      w.implied && h('p', { class: 'callout' }, w.implied), grade(good, done, spoken));
  };
  const ask = h('div', { class: 'stack' },
    !only && answerBox({ rows: 2, button: 'Check', placeholder: 'Say or type a sentence with it', onAnswer: (t, { spoken }) => reveal(usesWord(t, w.word, (w.family || []).map(f => f.form)), spoken) }),
    h('div', null, btn(only ? 'Show the meaning' : 'Show the meaning first', () => reveal(null, false), { kind: only ? 'primary' : 'quiet' })));
  return [h('p', { class: 'muted' }, only ? 'What does this mean, and why should you avoid it?' : 'What does it mean? Use it in a sentence of your own.'),
    h('div', { class: 'row' }, h('strong', { class: 'big' }, w.word), audioBtn(w.word)), ask, out];
}

const nextBtn = fn => btn('Next', fn, { kind: 'primary' });

function drill(unit, key, done) {
  const drills = unit.drills.filter(d => d.type !== 'say' && d.answers?.length);
  if (!drills.length) return null;
  const d = drills[reps(key) % drills.length], foot = h('div');
  return [h('p', { class: 'muted' }, unit.title), question({
    q: d.prompt, why: d.why, options: d.type === 'choose' ? d.options : undefined, answer: d.type === 'choose' ? d.options.findIndex(o => isMatch(o, d.answers)) : undefined, answers: d.answers,
    onDone: (good, _, info) => fill(foot, h('div', { class: 'row' }, nextBtn(() => done(good, info.spoken)), !good && btn('My answer was also right', () => done(true, info.spoken), { kind: 'quiet' }))),
  }), foot];
}

function sound(unit, key, done) {
  const line = unit.sentences[reps(key) % unit.sentences.length], out = h('div', { class: 'stack' });
  return [h('p', { class: 'muted' }, `${unit.title}. Listen, then say it.`), h('div', { class: 'ex' }, h('p', { class: 'q' }, line), audioBtn(line)),
    answerBox({ button: 'Compare', placeholder: 'Say the sentence', auto: true, onAnswer: (t, { spoken }) => { const r = score(t, line); fill(out, scoreView(r), grade(r.ratio >= 0.8, done, spoken)); } }),
    out, h('div', null, btn('Skip this one', () => done(null), { kind: 'quiet' }))];
}

function cultureCard(c, done) {
  const out = h('div', { class: 'stack' });
  const show = btn('Show the answer', () => { show.hidden = true; fill(out, h('p', null, c.what), c.ur && urdu(c.ur), h('p', { class: 'callout' }, h('strong', null, 'How people use it: '), c.use), grade(null, done, false)); }, { kind: 'primary' });
  return [h('p', { class: 'muted' }, 'What is this, and when do people mention it? Say it aloud first.'), h('p', { class: 'q' }, c.title), c.lines?.[0] && h('p', { class: 'muted' }, `“${c.lines[0]}”`), h('div', null, show), out];
}

function slipCard(slip, done) {
  const out = h('div', { class: 'stack' }), foot = h('div');
  return [h('p', { class: 'muted' }, 'You said or wrote this. Put it right.'), h('p', { class: 'q' }, slip.wrong),
    question({ q: slip.rule ? `Hint: ${slip.rule}` : 'Say or type the correct version.', answers: [slip.right], why: slip.why, onDone: (good, _, info) => fill(foot, h('div', { class: 'row' }, nextBtn(() => done(good, info.spoken)), !good && btn('My answer was also right', () => done(true, info.spoken), { kind: 'quiet' }))) }), out, foot];
}

/** Build the screen for one due key, or null when its content is not here. */
async function build(key, done) {
  const kind = key[0], id = key.slice(2);
  if (kind === 'w' || kind === 'x') {
    const w = await anyWord(id);
    if (!w) return null;
    // Words swap direction each time; without a definition only the word itself can be shown.
    const canRecall = !w.recognise_only && w.senses?.some(s => s.def || s.gloss);
    return canRecall && reps(key) % 2 ? recallWord(w, done) : canRecall || w.recognise_only ? recallMeaning(w, done)
      : [h('p', { class: 'muted' }, 'You marked this word as unknown. Look it up, then say what it means.'), h('strong', { class: 'big' }, w.word), h('div', { class: 'row' }, btn('Look it up', () => showWord(w.word), { icon: 'search' })), grade(null, done, false)];
  }
  if (kind === 'g') { const u = await data.find(data.grammar, id); return u && drill(u, key, done); }
  if (kind === 'p') { const u = await data.find(data.pron, id); return u?.sentences?.length ? sound(u, key, done) : null; }
  if (kind === 'c') { const c = await data.find(data.culture, id) || S.pages.culture?.fresh?.find(x => x.id === id); return c && cultureCard(c, done); }
  return null;
}

/** Mix the kinds, so that one round is not fifteen words in a row. */
function mixed(keys) {
  const groups = Object.values(Object.groupBy ? Object.groupBy(keys, k => k[0]) : keys.reduce((o, k) => ((o[k[0]] ||= []).push(k), o), {}));
  const out = [];
  while (groups.some(g => g.length)) for (const g of groups) if (g.length) out.push(g.shift());
  return out;
}

async function run(root, jobs, title) {
  const stage = h('div', { class: 'stack' }), total = jobs.length, retry = [];
  let done = 0, good = 0, gone = 0;
  fill(root, h('h1', null, title), stage);
  const finish = () => {
    if (jobs.some(j => j.key) && !srs.due().length) doneBlock('review');
    const left = srs.due().length + dueSlips().length;
    fill(stage, h('section', { class: 'card' }, h('h2', null, done ? 'Round finished' : 'Nothing could be shown'),
      done ? h('p', null, `You knew ${good} of ${done}. ${left ? `${left} more are waiting.` : 'Nothing else is due today.'}`)
        : h('p', null, 'The content for these items is not on this device. Open the app online and try again.'),
      h('div', { class: 'row' }, left > 0 && done > 0 && btn('Next round', () => route(), { kind: 'primary' }), h('a', { class: `btn ${left && done ? '' : 'primary'}`, href: '#/today' }, 'Back to today'))));
  };
  const step = async i => {
    const again = i >= total, job = again ? retry[i - total] : jobs[i];
    if (!job) return finish();
    let answered = false;
    const next = (ok, spoken = false) => {
      if (answered) return;
      answered = true;
      if (ok !== null && !again) {
        done++;
        if (ok) { good++; addXp(3); } else { addXp(1); retry.push(job); }
        if (job.slip) answerSlip(job.slip, ok); else srs.answer(job.key, ok, { spoken });
      }
      step(i + 1);
    };
    const view = job.slip ? slipCard(job.slip, next) : await build(job.key, next);
    if (!view) { gone++; return step(i + 1); }
    if (!root.isConnected) return;
    fill(stage, h('div', { class: 'row spread' }, h('strong', null, again ? `Once more: ${i - total + 1} of ${retry.length}` : `${i + 1} of ${total}`), chip(KIND[job.slip ? 'slip' : job.key[0]])),
      bar(Math.min(1, i / total), 'Round'), h('section', { class: 'card review-card' }, view));
    window.scrollTo(0, 0);
    if (matchMedia('(pointer: fine)').matches) stage.querySelector('.field')?.focus({ preventScroll: true });
  };
  await step(0);
}

const jobsFor = (keys, slips) => {
  const some = slips.slice(0, 4), jobs = mixed(keys).slice(0, ROUND - some.length).map(key => ({ key }));
  some.forEach((slip, i) => jobs.splice(Math.min(jobs.length, 3 + i * 4), 0, { slip }));
  return jobs;
};

export default {
  route: 'review', title: 'Review',
  async render(root, [mode]) {
    track('review');
    const due = srs.due(), slips = dueSlips(), open = S.slips.filter(slipOpen);
    if (mode === 'round') {
      const jobs = jobsFor(due, slips);
      if (jobs.length) return run(root, jobs, 'Review');
    }
    if (mode === 'slips' && open.length) return run(root, open.slice().sort((a, b) => (a.due || '').localeCompare(b.due || '')).slice(0, ROUND).map(slip => ({ slip })), 'Your mistakes');
    const words = k => due.filter(x => k.includes(x[0])).length;
    root.append(h('h1', null, 'Review'));
    if (due.length + slips.length) {
      root.append(h('section', { class: 'card' }, h('h2', null, `${due.length + slips.length} ${due.length + slips.length === 1 ? 'item is' : 'items are'} due`),
        h('div', { class: 'row' }, [['Words', words('wx')], ['Grammar', words('g')], ['Sounds', words('p')], ['Culture', words('c')], ['Mistakes', slips.length]].filter(([, n]) => n).map(([t, n]) => chip(`${t}: ${n}`))),
        h('p', null, `A round has up to ${ROUND} items. Try to remember first, aloud if you can, then look.`),
        h('div', null, h('a', { class: 'btn primary', href: '#/review/round' }, 'Start a round'))));
    } else {
      root.append(emptyCard('Nothing is due', Object.keys(S.srs).length ? 'You are up to date. The next items come back when you are about to forget them.' : 'Learn today’s words first. They come back here tomorrow.', h('a', { class: 'btn primary', href: '#/vocab' }, 'Go to today’s words')));
    }
    root.append(h('section', { class: 'card' }, h('h2', null, 'Your mistakes'),
      h('p', null, open.length ? `${open.length} to put right. A mistake leaves this list after three good corrections.` : 'Mistakes from your sentences, writing and talks are collected here.'),
      open.length > 0 && h('ul', { class: 'checks' }, open.slice(-5).reverse().map(s => h('li', { class: 'fix' }, h('s', null, s.wrong), ' → ', s.right))),
      open.length > 0 && h('div', null, h('a', { class: 'btn', href: '#/review/slips' }, 'Practise mistakes'))));
  },
};
