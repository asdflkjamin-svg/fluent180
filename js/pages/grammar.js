// Grammar units: rule, what it implies, examples, drills one at a time, then the learner's own sentences.
import { S, h, paras, fill, icon, btn, chip, urdu, bar, track, addXp, addSlip, save, doneBlock, srs, dateKey, normalise, isMatch, audioBtn, accentChip, answerBox, todayBlock } from '../core.js';
import * as data from '../data.js';
import { flow, browse, soon, notHere, tryIt } from './listening.js';

const PASS = 0.7;
const keyOf = id => `g:${id}`;
const average = list => (list.length ? list.reduce((a, b) => a + b, 0) / list.length : 0);

/* ------------------------------------------------------------- Matching */

const DONE_FORM = /^(been|got|had|gone|done|seen|made|taken|given|come|become|known|left|lost|met|read|said|told|sent|spent|written|eaten|broken|bought|brought|built|caught|chosen|cut|driven|fallen|felt|forgotten|found|grown|heard|held|kept|learnt|lived|paid|put|run|sold|spoken|stolen|stood|taught|thought|understood|won|worn|[a-z]{2,}ed)$/;
const BETWEEN = '((?: (?:not|never|already|just|also|always|really|ever|only|recently|probably))*)(?: ([a-z]+))?';
const DIGITS = 'zero one two three four five six seven eight nine ten eleven twelve'.split(' ');

/** Every way to read a text once its short forms are opened. "'s" and "'d" have two meanings, so the next word decides. */
function readings(text, given) {
  const t = String(text).toLowerCase().replace(/[’‘`´]/g, "'").replace(/\s+/g, ' ')
    .replace(/\b(do|does|did|is|are|was|were|has|have|had|wo|ca|could|should|would|must)nt\b/g, "$1n't").replace(/\bim\b/g, "i'm").replace(/\bive\b/g, "i've")
    .replace(/\blet's\b/g, 'let us').replace(/\b\d+\b/g, n => DIGITS[n] || n);
  const open = pick => normalise(t.replace(new RegExp(`'(s|d)\\b(?=${BETWEEN})`, 'g'), (_, end, between, next = '') => pick(end, next)));
  const usual = (end, next) => (end === 's' ? (/^(been|got|had)$/.test(next) ? ' has' : ' is') : next === 'better' || DONE_FORM.test(next) ? ' had' : ' would');
  const other = (end, next) => (DONE_FORM.test(next) ? (end === 's' ? ' has' : ' would') : usual(end, next));
  return [open(end => ` short${end}`), open(usual), ...(given ? [open(other)] : [])];
}
const same = (given, answer) => { const want = readings(answer); return !!normalise(given) && readings(given, true).some(r => want.includes(r)); };

const GAP = /_{2,}|…{2,}|\.{4,}/;
/** The quoted sentence of a prompt, or '' */
const quoted = prompt => (prompt.match(/“([^”]{3,})”/) || prompt.match(/"([^"]{3,})"/) || [])[1] || '';
/** The gap sentence with a word put in. */
function filled(prompt, word) {
  const s = GAP.test(quoted(prompt)) ? quoted(prompt) : prompt;
  return GAP.test(s) ? s.replace(GAP, word) : '';
}
/** Is this answer accepted? In a gap drill both the missing word and the whole sentence count. */
export function accepts(d, given) {
  const answers = d.answers || [];
  if (answers.some(a => same(given, a))) return true;
  if (!GAP.test(d.prompt)) return false;
  return answers.some(a => same(filled(d.prompt, given), a) || same(given, filled(d.prompt, a)));
}

/** What goes into the list of mistakes: whole sentences, so that they make sense in review. */
export function slipOf(d, given) {
  const count = t => normalise(t).split(' ').filter(Boolean).length;
  const whole = GAP.test(d.prompt) && count(d.answers[0]) <= 3;
  const right = whole ? filled(d.prompt, d.answers[0]) : d.answers[0];
  let wrong = given;
  if (count(given) * 2 < count(right)) wrong = (given && filled(d.prompt, given)) || quoted(d.prompt) || d.prompt;
  return { wrong, right };
}

/* --------------------------------------------------------------- Drills */

const NAMES = { fix: 'Find the mistake', gap: 'Fill the gap', transform: 'Change the sentence', choose: 'Choose', say: 'Say it', translate: 'Say it in English' };

/** A prompt; an Urdu sentence inside « » gets its own line in Urdu type. */
export function promptView(text) {
  const m = text.match(/^(.*?)«([^»]*[\u0600-\u06ff][^»]*)»(.*)$/s);
  return m ? [h('p', { class: 'q' }, m[1].trim()), urdu(m[2]), m[3].trim() && h('p', null, m[3].trim())] : h('p', { class: 'q' }, text);
}

function drillCard(unit, d, { onDone, next, nextLabel }) {
  const result = h('div', { class: 'result', role: 'status' }), hint = h('div');
  const forward = kind => btn(nextLabel, next, { kind });
  if (d.type === 'say' && !d.answers?.length) {
    const foot = h('div', null, btn('Skip', next, { kind: 'quiet' }));
    let done = false;
    return [promptView(d.prompt), tryIt({ task: `${d.prompt} (Grammar: ${unit.title})`, kind: 'grammar', model: unit.examples?.[0], checklist: ['I used the pattern of this unit.', d.why].filter(Boolean),
      onDone(_, { spoken }) { if (!done) { done = true; onDone(true, spoken); } fill(foot, forward('primary')); } }), foot];
  }
  const answer = d.answers[0];
  let settled = false;
  const finish = (good, given, spoken) => {
    if (settled) return;
    settled = true;
    hint.hidden = true;
    const slip = slipOf(d, given), full = slip.right;
    const right = () => fill(result, h('p', { class: 'good' }, icon('check', 18), 'Right.'), h('div', { class: 'ex' }, h('p', null, full), audioBtn(full)), d.why && h('p', null, d.why), h('div', null, forward('primary')));
    onDone(good, spoken);
    if (good) { addXp(3); right(); return; }
    addSlip({ kind: 'grammar', ...slip, why: d.why || '', rule: unit.title });
    fill(result, h('p', { class: 'bad' }, icon('close', 18), given ? 'Not yet.' : 'Here is the answer.'), h('div', { class: 'ex' }, h('p', null, h('strong', null, full)), audioBtn(full)), d.why && h('p', null, d.why),
      h('div', { class: 'row' }, forward('primary'), given && d.type !== 'choose' && btn('My answer was also right', () => {
        const id = `${normalise(slip.wrong)}>${normalise(slip.right)}`, saved = S.slips.find(s => s.id === id);
        if (saved) { Object.assign(saved, { box: 3, u: Date.now() }); save(); }
        addXp(3); onDone(true, spoken); right();
      }, { kind: 'quiet' })));
  };
  if (d.type === 'choose' && d.options?.length) {
    const at = d.options.findIndex(o => isMatch(o, d.answers));
    return [promptView(d.prompt), h('div', { class: 'options' }, d.options.map((o, i) => h('button', { type: 'button', class: 'option', onclick: e => {
      if (settled) return;
      e.currentTarget.classList.add(i === at ? 'right' : 'wrong');
      e.currentTarget.parentNode.children[at]?.classList.add('right');
      finish(i === at, o, false);
    } }, o))), result];
  }
  const box = answerBox({ onAnswer: (text, { spoken }) => { finish(accepts(d, text), text, spoken); box.field.readOnly = true; box.lastChild.previousSibling.hidden = true; } });
  fill(hint, h('div', { class: 'row' }, d.hint && btn('Hint', e => { e.currentTarget.replaceWith(h('p', { class: 'muted' }, `Hint: ${d.hint}`)); }, { kind: 'quiet', small: true }),
    btn('Show the answer', () => { box.hidden = true; finish(false, '', false); }, { kind: 'quiet', small: true })));
  return [promptView(d.prompt), box, hint, result];
}

/** All drills of a unit, one at a time. mark(i, 0 or 1) saves a result; `marks` are the saved ones. */
function drills(unit, marks, mark, { onSpoken }) {
  const all = unit.drills || [], el = h('div', { class: 'stack' });
  let list = all.map((_, i) => i), results = [...marks];
  const summary = () => {
    const wrong = all.map((_, i) => i).filter(i => results[i] === 0), good = all.filter((_, i) => results[i] === 1).length;
    fill(el, h('section', { class: 'card' }, h('h2', null, `${good} of ${all.length} right`), bar(good / all.length, 'Drills right'),
      h('p', null, wrong.length ? 'The ones you missed are saved in Your mistakes and come back in Review.' : 'Now use the pattern in sentences of your own.'),
      h('div', { class: 'row' }, wrong.length > 0 && btn('Try the missed ones again', () => { list = wrong; show(0); }, { kind: 'primary' }), btn('Do all of them again', () => { list = all.map((_, i) => i); show(0); }))));
  };
  const show = at => {
    const i = list[at], d = all[i];
    fill(el, h('div', { class: 'row spread' }, h('strong', null, `Drill ${at + 1} of ${list.length}`), chip(NAMES[d.type] || d.type)), bar(at / list.length, 'Drills'),
      h('section', { class: 'card drill' }, drillCard(unit, d, {
        onDone(good, spoken) { results[i] = good ? 1 : 0; mark(i, results[i]); if (good && spoken) onSpoken(); },
        next: () => (at < list.length - 1 ? show(at + 1) : summary()), nextLabel: at < list.length - 1 ? 'Next drill' : 'See the result',
      })));
  };
  const first = all.findIndex((_, i) => typeof marks[i] !== 'number');
  if (!all.length) fill(el, h('p', null, 'This unit has no drills yet.')); else if (first < 0) summary(); else show(first);
  return el;
}

/* ----------------------------------------------------------------- Unit */

const rules = list => (list.length === 1 ? h('p', null, list[0]) : h('ul', { class: 'rules' }, list.map(r => h('li', null, r))));

function unitPage(root, u) {
  const list = v => (Array.isArray(v) ? v : v ? [v] : []);
  const key = keyOf(u.id), marks = () => S.pages.grammar?.items?.[u.id]?.marks?.drills || [];
  const own = (n, write) => [1, 2].slice(0, n).map(i => h('section', { class: 'card' }, h('h2', null, `Sentence ${i}`), tryIt({
    task: `${write ? 'Write' : 'Say'} a true sentence of your own that uses this grammar point: ${u.title}. Rule: ${list(u.rule).join(' ')}`, kind: 'grammar', rows: write ? 3 : 2,
    model: list(u.examples)[i - 1], placeholder: write ? 'Write here, or speak' : 'Speak, or type here',
    checklist: [`My sentence uses “${u.title}”.`, 'It is true for me, not copied from the examples.', 'I checked it against the trap in step 1.'],
    onDone: (_, { spoken }) => { if (spoken) srs.spoke(key); },
  })));
  flow(root, {
    page: 'grammar', id: u.id, title: u.title, chips: [u.level && chip(u.level, 'accent-chip'), u.group && chip(u.group)],
    steps: [
      { id: 'rule', name: 'Rule', draw: () => [
        h('section', { class: 'card' }, h('h2', null, 'The rule'), rules(list(u.rule))),
        list(u.implies).length > 0 && h('section', { class: 'callout' }, h('strong', null, 'What it implies'), rules(list(u.implies))),
        list(u.examples).length > 0 && h('section', { class: 'card' }, h('div', { class: 'row spread' }, h('h2', null, 'Examples'), accentChip()), list(u.examples).map(e => h('div', { class: 'ex' }, h('p', null, e), audioBtn(e)))),
        u.trap && h('section', { class: 'callout warn' }, h('strong', null, 'Trap for Urdu speakers'), paras(u.trap)),
        u.ur && h('section', { class: 'card' }, h('h2', null, 'In Urdu'), urdu(u.ur))] },
      { id: 'drills', name: 'Drills', draw: mark => drills(u, marks(), mark, { onSpoken: () => srs.spoke(key) }) },
      { id: 'say', name: 'Say two', draw: () => [h('p', null, 'Say two sentences of your own with this pattern. Make them true for you.'), own(2, false)] },
      { id: 'write', name: 'Write two', draw: () => [h('p', null, 'Now write two more. Try a longer sentence this time.'), own(2, true)] },
    ].map(s => ({ ...s, skill: ['grammar'] })),
    async finish() {
      const results = marks().filter(n => typeof n === 'number'), before = srs.get(key);
      if (before && before.last !== dateKey() && before.due <= dateKey() && results.length) srs.answer(key, average(results) >= PASS); else srs.see(key);
      const missed = (u.drills?.length || 0) - results.length;
      const planned = (await todayBlock('grammar'))?.unit === u.id;
      if (planned) doneBlock('grammar');
      return [h('p', null, `This unit comes back in Review on ${new Date(`${srs.get(key).due}T12:00`).toLocaleDateString('en-GB', { weekday: 'long', day: 'numeric', month: 'long' })}.`),
        missed > 0 && h('p', { class: 'muted' }, `You left out ${missed} ${missed === 1 ? 'drill' : 'drills'}. You can do them at any time.`), planned && h('p', null, 'Today’s grammar block is done.')];
    },
  });
}

/** Learnt units show their review state. */
function reviewChip(id) {
  const it = srs.get(keyOf(id));
  if (!it) return null;
  return it.due <= dateKey() ? chip('Review due', 'warn') : it.state !== 'seen' && chip(it.state, 'good');
}

export default {
  route: 'grammar', title: 'Grammar',
  async render(root, [id]) {
    track('grammar');
    const all = await data.grammar();
    if (id) {
      const u = all.find(x => x.id === id);
      root.append(h('a', { href: '#/grammar' }, 'All grammar units'));
      if (u) unitPage(root, u); else root.append(notHere('grammar'));
      return;
    }
    root.append(h('h1', null, 'Grammar'));
    if (!all.length) { root.append(soon('Grammar units: content arrives soon', 'You will learn each rule, what it implies, and practise it with drills.')); return; }
    const met = all.filter(u => srs.get(keyOf(u.id))).length;
    root.append(h('p', { class: 'muted' }, `${met} of ${all.length} units started. Each one comes back in Review.`), bar(met / all.length, 'Grammar units'));
    const today = (await todayBlock('grammar'))?.unit;
    const filters = [['Any topic', u => u.group, g => g]];
    if (all.every(u => u.level)) filters.push(['Any level', u => u.level, l => l]);
    browse(root, { page: 'grammar', noun: 'unit', items: all, today: today ? [today] : [], filters, group: u => u.group, chips: u => [u.level && chip(u.level, 'accent-chip'), reviewChip(u.id)], note: () => '' });
  },
};
