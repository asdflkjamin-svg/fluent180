import { S, h, paras, fill, icon, btn, chip, urdu, bar, toast, emptyCard, track, addXp, doneBlock, save, srs, wordKey, say, audioBtn, accentChip, answerBox, addMine, dropMine, showWord, todayBlock, dayNumber, normalise, go, onLeave, pageState, savePage } from '../core.js';
import * as data from '../data.js';
import { judge, feedback, usesWord } from '../ai.js';

/* ------------------------------------------------------------- Word card */

const part = (title, ...children) => h('section', { class: 'part' }, h('h3', null, title), ...children);

function picture(src, idea, word) {
  if (!src) return null; // slang, idioms and the like have no pictures: the text takes the whole width
  const box = h('figure', { class: 'pic' });
  const none = () => { box.classList.add('none'); box.title = idea || word; fill(box, icon('picture', 34)); };
  box.append(h('img', { src, alt: idea || word, loading: 'lazy', width: 512, height: 384, onerror: none }));
  return box;
}

function safety(w) {
  if (!w.safe) return null;
  const names = { exam: 'IELTS', work: 'work', friends: 'friends' };
  return h('div', { class: 'row' }, Object.entries(names).filter(([k]) => k in w.safe)
    .map(([k, name]) => chip(w.safe[k] ? `Fine with ${name}`.replace('with IELTS', 'in IELTS').replace('with work', 'at work') : `Avoid ${name === 'IELTS' ? 'in IELTS' : name === 'work' ? 'at work' : 'with friends'}`, w.safe[k] ? 'good' : 'bad')));
}

const POWER = ['', 'Mild', 'Rude', 'Strong', 'Very strong', 'The strongest'];
const strength = n => h('div', { class: 'strength', role: 'img', 'aria-label': `Strength ${n} of 5: ${POWER[n]}` },
  h('span', { class: 'meter' }, [1, 2, 3, 4, 5].map(i => h('i', { class: i <= n ? 'on' : '' }))), h('span', null, h('strong', null, `${n} of 5. `), POWER[n]));
const sentence = t => t[0].toUpperCase() + t.slice(1);

/** Say or type a sentence with the word, then get feedback. */
export function ownSentence(w) {
  const out = h('div');
  let busy = false;
  const box = answerBox({
    rows: 2, button: 'Check my sentence', placeholder: `Your own sentence with “${w.word}”`,
    async onAnswer(text, { spoken }) {
      if (busy) return;
      busy = true;
      fill(out, h('p', { class: 'note', role: 'status' }, 'Checking…'));
      const used = usesWord(text, w.word, (w.family || []).map(f => f.form));
      const r = await judge(text, { task: `Answer in your own words: ${w.ask || `use “${w.word}” in a sentence`}`, use: w.word, kind: 'vocab', spoken });
      busy = false;
      const key = wordKey(w.id);
      srs.see(key);
      if (used && (r.ok || r.source === 'none')) { if (spoken) srs.spoke(key); addXp(5); }
      fill(out, !used && h('p', { class: 'bad' }, `Your sentence does not use “${w.word}” yet. Try to put it in.`), feedback(r, {
        model: w.senses[0]?.ex,
        checklist: [`I used “${w.word}” with the right meaning.`, w.pattern && `It follows the pattern: ${w.pattern}`, 'The tone fits the situation.'].filter(Boolean),
      }));
    },
  });
  return h('div', { class: 'stack' }, box, out);
}

/** The full card of a word or expression. Used here and on any page that shows a word. */
export function wordCard(w) {
  const mine = String(w.id).startsWith('mine-');
  const state = srs.state(wordKey(w.id));
  const list = v => (Array.isArray(v) ? v : []);
  return h('article', { class: 'card word-card', dataset: { word: w.id } },
    h('header', { class: 'word-head' },
      h('div', null, h('h1', { lang: 'en' }, w.word), h('p', { class: 'ipa' }, [w.ipa, w.say && `say “${w.say}”`].filter(Boolean).join('  ·  '))),
      audioBtn(w.word),
      h('div', { class: 'row' }, w.level && chip(w.level, 'accent-chip'), w.register && chip(w.register, /^(vulgar|offensive)$/.test(w.register) ? 'bad' : ''), w.tone && w.tone !== 'neutral' && chip(`${w.tone} tone`, w.tone),
        w.status && chip(w.status, w.status === 'current' ? 'good' : 'warn'), state !== 'new' && chip(state, 'good'), accentChip())),
    w.recognise_only && h('p', { class: 'callout warn' }, h('strong', null, 'Recognise only. '), 'Know what it means when you hear it. Do not say it.'),
    safety(w),
    w.strength && strength(w.strength),
    w.instead && h('div', { class: 'callout' }, h('strong', null, 'Say this instead'), h('p', null, w.instead)),
    list(w.senses).map((s, i) => h('section', { class: `sense ${w.imgs?.[i] ? '' : 'plain'}` }, picture(w.imgs?.[i], s.photo, w.word),
      h('div', { class: 'stack' },
        h('div', { class: 'row' }, w.senses.length > 1 && h('strong', null, `${i + 1}.`), s.pos && chip(s.pos), s.kind && chip(s.kind, s.kind)),
        s.gloss && h('h2', null, s.gloss), h('p', { class: 'def' }, s.def), s.ur && urdu(s.ur),
        s.ex && h('div', { class: 'ex' }, h('q', null, s.ex), audioBtn(s.ex))))),
    w.note && h('div', { class: 'callout' }, h('strong', null, 'Good to know'), h('p', null, w.note)),
    w.implied && h('div', { class: 'callout' }, h('strong', null, 'What it implies'), paras(w.implied)),
    w.trap && h('div', { class: 'callout warn' }, h('strong', null, 'Trap'), h('p', null, w.trap)),
    w.heard ? part('Where you hear it', h('p', null, sentence(w.heard))) : w.who && part('Who says it', h('p', null, w.who)),
    w.offends && part('Who it can hurt', h('p', null, sentence(w.offends))),
    w.uk_us && part('Britain and America', h('p', null, w.uk_us)),
    w.origin && part('Where it came from', h('p', null, w.origin)),
    w.ielts && part('In the IELTS exam', paras(w.ielts)),
    w.pattern && part('Pattern', h('p', null, w.pattern)),
    list(w.colls).length > 0 && part('Goes with (tap to hear)', h('div', { class: 'row' }, w.colls.map(c => h('button', { type: 'button', class: 'tapchip', onclick: () => say(c) }, c)))),
    list(w.family).length > 0 && part('Word family', h('div', { class: 'stack' }, w.family.map(f => h('div', { class: 'ex' }, h('div', null, h('strong', null, f.form), ' ', chip(f.pos), h('p', { class: 'muted' }, f.ex)), audioBtn(f.ex || f.form))))),
    list(w.syn).length > 0 && part('Close words, and how they differ', h('dl', { class: 'pairs' }, w.syn.map(s => h('div', null, h('dt', null, s.w), h('dd', null, s.diff))))),
    list(w.opp).length > 0 && part('Opposites', h('p', null, w.opp.join(', '))),
    w.link && part('All the meanings in one sentence', h('div', { class: 'ex' }, h('p', null, w.link), audioBtn(w.link))),
    w.hook && part('Remember it', h('p', null, w.hook)),
    !w.recognise_only && part('Say your own sentence', w.ask && h('div', { class: 'ex' }, h('p', null, w.ask), audioBtn(w.ask)), ownSentence(w)),
    mine && !w.senses.length && h('div', null, btn('Look it up online', () => showWord(w.word), { kind: 'primary', icon: 'search' })),
    mine && btn('Remove from my words', () => {
      dropMine(w.word);
      go('#/vocab/mine');
    }, { kind: 'quiet' }));
}

/** A word from the decks or from the learner's own list. */
export const anyWord = async id => S.mine.words.find(w => w.id === id && !w.gone) || data.word(id);

/* ----------------------------------------------------------- Today's words */

async function today(root) {
  const block = await todayBlock('vocab');
  const list = block ? await data.words([...(block.words || []), ...(block.life || []), ...(block.expr || [])]) : [];
  if (!list.length) {
    root.append(emptyCard('Today’s words are not here yet', 'You can still browse every deck and learn any word you like.', h('a', { class: 'btn primary', href: '#/vocab/decks' }, 'Open the decks')));
    return;
  }
  // Remember the place, so that a reload or a break does not send the learner back to word 1.
  const place = pageState('vocab');
  let at = place.day === dayNumber() ? Math.min(place.at || 0, list.length - 1) : 0;
  const head = h('div', { class: 'stack' }), stage = h('div'), foot = h('div', { class: 'sticky' });
  root.append(head, stage, foot);
  const show = i => {
    at = i;
    Object.assign(place, { day: dayNumber(), at });
    savePage('vocab');
    const met = list.filter(w => srs.get(wordKey(w.id))).length;
    fill(head, h('div', { class: 'row spread' }, h('strong', null, `Word ${at + 1} of ${list.length}`), h('span', { class: 'muted' }, `${met} learnt`)), bar((at + 1) / list.length, 'Words today'));
    fill(stage, wordCard(list[at]));
    fill(foot, btn('Back', () => show(at - 1), { icon: 'left', disabled: at === 0 }),
      btn(at === list.length - 1 ? 'Finish' : 'Next word', next, { kind: 'primary' }));
    window.scrollTo(0, 0);
  };
  const next = () => {
    if (srs.see(wordKey(list[at].id))) addXp(2);
    if (at < list.length - 1) return show(at + 1);
    doneBlock('vocab');
    place.at = 0;
    savePage('vocab');
    fill(head); fill(foot);
    fill(stage, h('section', { class: 'card' }, h('h2', null, 'Today’s words are done'),
      h('p', null, `You met ${list.length} words and expressions. They come back in Review tomorrow, then at growing intervals.`),
      h('div', { class: 'row' }, h('a', { class: 'btn primary', href: '#/today' }, 'Back to today'), btn('Go through them again', () => show(0)))));
    window.scrollTo(0, 0);
  };
  const keys = e => {
    if (e.target.closest('input, textarea, select, button, a, dialog') || e.altKey || e.ctrlKey || e.metaKey) return;
    if (e.key === 'ArrowRight' && foot.childElementCount) next();
    if (e.key === 'ArrowLeft' && foot.childElementCount && at > 0) show(at - 1);
  };
  document.addEventListener('keydown', keys);
  onLeave(() => document.removeEventListener('keydown', keys));
  show(at);
}

/* ------------------------------------------------------------ Deck browser */

const STATES = ['new', 'seen', 'understood', 'spoken', 'owned'];
const row = w => h('li', null, h('a', { href: `#/word/${w.id}` }, h('span', { class: `dot ${srs.state(wordKey(w.id))}`, title: srs.state(wordKey(w.id)) }),
  h('span', null, h('strong', null, w.word), h('small', null, w.gloss)), w.level && chip(w.level)));


function wordList(all, { register = null } = {}) {
  const STEP = 60;
  let shown = STEP;
  const out = h('div', { class: 'stack' });
  const select = (label, options) => h('select', { class: 'field', 'aria-label': label, onchange: () => { shown = STEP; draw(); } }, h('option', { value: '' }, label), options.map(o => h('option', { value: o }, o)));
  const search = h('input', { class: 'field', type: 'search', placeholder: 'Search a word or meaning', 'aria-label': 'Search a word or meaning', oninput: () => { shown = STEP; draw(); } });
  const level = select('Any level', ['A1', 'A2', 'B1', 'B2', 'C1', 'C2']), state = select('Any state', STATES);
  const style = register && select('Any style', [...new Set(register.values())].sort());
  function draw() {
    const q = normalise(search.value);
    const hits = all.filter(w => (!q || normalise(w.word).includes(q) || normalise(w.gloss).includes(q) || w.forms.some(f => normalise(f).startsWith(q)))
      && (!level.value || w.level === level.value) && (!state.value || srs.state(wordKey(w.id)) === state.value) && (!style?.value || register.get(w.id) === style.value));
    if (q) hits.sort((a, b) => normalise(b.word).startsWith(q) - normalise(a.word).startsWith(q));
    fill(out, h('p', { class: 'muted', role: 'status' }, `${hits.length} ${hits.length === 1 ? 'word' : 'words'}`),
      hits.length ? h('ul', { class: 'words' }, hits.slice(0, shown).map(row)) : h('p', null, 'No word matches. Try fewer letters or clear a filter.'),
      hits.length > shown && btn('Show more', () => { shown += STEP; draw(); }));
  }
  draw();
  return [h('div', { class: 'filters' }, search, level, state, style), out];
}

async function decks(root) {
  const [info, all] = [await data.index(), await data.wordIndex()];
  if (!info) { root.append(emptyCard('The decks could not be loaded', 'Check your connection and open this page again.')); return; }
  const results = h('div', { class: 'stack' });
  const tile = d => {
    const own = all.filter(w => w.deck === d.id), met = own.filter(w => srs.get(wordKey(w.id))).length;
    return h('a', { class: 'card', href: `#/vocab/deck/${d.id}`, style: { color: 'inherit', textDecoration: 'none' } },
      h('div', { class: 'row spread' }, h('h3', null, d.title), h('span', { class: 'muted' }, `${met} of ${own.length}`)), bar(met / (own.length || 1), d.title));
  };
  const open = info.decks.filter(d => d.id !== 'notorious' || S.settings.adult);
  const GROUPS = [['life', 'Daily life', 'The words and ready-made sentences for places and activities: the airport, the market, the car, the kitchen, the doctor.'],
    ['course', 'Course words', 'The main course, from basic to advanced.'], ['extra', 'Expressions, slang and exam words', '']];
  const list = h('div', { class: 'stack deck-groups' }, GROUPS.map(([id, name, about]) => {
    const own = open.filter(d => (d.group || 'course') === id);
    return own.length ? h('section', { class: 'stack', dataset: { group: id } }, h('h2', null, name), about ? h('p', { class: 'note' }, about) : null, h('div', { class: 'grid decks' }, own.map(tile))) : null;
  }));
  const search = h('input', {
    class: 'field', type: 'search', placeholder: `Search all ${all.length} words`, 'aria-label': 'Search all words',
    oninput: () => {
      const q = normalise(search.value);
      list.hidden = !!q;
      if (!q) return fill(results);
      const hits = all.filter(w => normalise(w.word).includes(q) || w.forms.some(f => normalise(f) === q) || normalise(w.gloss).includes(q))
        .sort((a, b) => normalise(b.word).startsWith(q) - normalise(a.word).startsWith(q)).slice(0, 60);
      fill(results, hits.length ? h('ul', { class: 'words' }, hits.map(row)) : h('p', null, 'No word matches in the decks.'));
    },
  });
  root.append(search, results, list);
}

/** Shown in place of anything behind the 18+ switch. */
export const lockedCard = () => emptyCard('Strong language is switched off', 'This part contains strong language for adults (18+). You can turn it on in Settings.', h('a', { class: 'btn', href: '#/settings' }, 'Settings'));

async function deck(root, id) {
  if (id === 'notorious' && !S.settings.adult) { root.append(lockedCard()); return; }
  const [info, full, all] = await Promise.all([data.index(), data.deck(id), data.wordIndex()]);
  root.append(h('a', { href: '#/vocab/decks' }, 'All decks'), h('h2', null, info?.decks.find(d => d.id === id)?.title || id));
  if (!full.length) { root.append(emptyCard('This deck is not here yet', 'Its words arrive soon.')); return; }
  const light = new Map(all.map(w => [w.id, w]));
  root.append(...wordList(full.map(w => light.get(w.id) || { id: w.id, word: w.word, deck: id, gloss: w.senses[0].gloss, level: w.level, forms: [] }), { register: new Map(full.map(w => [w.id, w.register])) }));
}

function mineList(root) {
  const words = S.mine.words.filter(w => !w.gone).sort((a, b) => b.u - a.u);
  if (!words.length) {
    root.append(emptyCard('No saved words yet', 'Tap a word while reading and choose “Add to my words”. Words you mark “don’t know” in the word check also land here.'));
    return;
  }
  root.append(...wordList(words.map(w => ({ id: w.id, word: w.word, gloss: w.senses[0]?.def || '', level: '', forms: [] }))));
}

/* ------------------------------------------------------- Common-word sweep */

const PAGE = 50;
const ANSWERS = [['know', 'Know'], ['unsure', 'Not sure'], ['no', 'Don’t know']];

async function sweep(root) {
  const items = (await data.core3000()).map(x => (typeof x === 'string' ? { w: x } : x));
  if (!items.length) {
    root.append(emptyCard('The word check arrives soon', 'You will tick through the most common English words, 50 at a time, and find the ones you missed.'));
    return;
  }
  const pages = Math.ceil(items.length / PAGE);
  const done = p => items.slice(p * PAGE, (p + 1) * PAGE).every(x => S.sweep[x.w]);
  let page = Math.max(0, Array.from({ length: pages }, (_, p) => p).findIndex(p => !done(p)));
  const top = h('div', { class: 'stack' }), body = h('div', { class: 'stack' });
  root.append(top, body);

  async function mark(x, answer) {
    const before = S.sweep[x.w]?.[0];
    S.sweep[x.w] = [answer, Date.now()];
    save();
    if (answer === 'know') {
      if (before && before !== 'know') dropMine(x.w); // a slip of the finger: take it back
      return;
    }
    // Unknown words go to review: the full card when a deck has one, otherwise the learner's own list.
    const known = await data.findLocal(x.w);
    if (known && normalise(known.word) === normalise(x.w)) srs.see(wordKey(known.id));
    else addMine({ word: x.w, senses: x.meaning || x.ur ? [{ pos: x.pos || '', def: x.meaning || '', ur: x.ur || '', ex: x.ex || '' }] : [], note: x.note || '' });
  }
  const summary = () => {
    const seen = items.filter(x => S.sweep[x.w]), know = seen.filter(x => S.sweep[x.w][0] === 'know').length;
    fill(top, h('p', null, 'Do you know these common words well enough to use them? Be honest: the others go into your review.'),
      h('div', { class: 'row spread' }, h('strong', null, `Set ${page + 1} of ${pages}`), h('span', { class: 'muted' }, `${seen.length} of ${items.length} checked, ${know} known`)), bar(seen.length / items.length, 'Words checked'));
  };
  const show = p => {
    page = p;
    summary();
    const set = items.slice(p * PAGE, (p + 1) * PAGE);
    fill(body, h('ul', { class: 'words sweep' }, set.map(x => {
      // The meaning appears only after an answer, so that the check stays honest.
      const more = h('div', { class: 'sweep-more', role: 'status' });
      const reveal = () => fill(more, x.meaning && h('p', null, x.meaning), x.ur && urdu(x.ur), x.ex && h('div', { class: 'ex' }, h('q', null, x.ex), audioBtn(x.ex)), x.note && h('p', { class: 'note' }, x.note));
      if (S.sweep[x.w]) reveal();
      const buttons = h('div', { class: 'trio', role: 'group', 'aria-label': x.w }, ANSWERS.map(([k, label]) => h('button', {
        type: 'button', class: S.sweep[x.w]?.[0] === k ? 'on' : '', 'aria-pressed': String(S.sweep[x.w]?.[0] === k),
        onclick: e => {
          for (const b of buttons.children) { b.classList.toggle('on', b === e.currentTarget); b.setAttribute('aria-pressed', String(b === e.currentTarget)); }
          mark(x, k);
          reveal();
          summary();
        },
      }, label)));
      return h('li', null, h('div', null, h('strong', null, x.w), x.pos && h('small', null, x.pos)), buttons, more);
    })),
    h('div', { class: 'row' },
      btn('Back', () => { show(page - 1); window.scrollTo(0, 0); }, { disabled: page === 0 }),
      btn('I know all the others', () => { for (const x of set) if (!S.sweep[x.w]) mark(x, 'know'); addXp(5); if (page < pages - 1) show(page + 1); else { show(page); toast('That was the last set.'); } window.scrollTo(0, 0); }, { kind: 'primary' }),
      page < pages - 1 && btn('Skip', () => { show(page + 1); window.scrollTo(0, 0); }, { kind: 'quiet' })));
  };
  show(page);
}

/* ------------------------------------------------------------------ Pages */

async function wordPage(root, [id]) {
  if (data.hidden(id)) { root.append(lockedCard()); return; }
  const w = await anyWord(id);
  if (!w) { root.append(emptyCard('Word not found', 'This word is not in the decks on this device.', h('a', { class: 'btn primary', href: '#/vocab/decks' }, 'Open the decks'))); return; }
  const at = (await data.wordIndex()).find(x => String(x.id) === id);
  root.append(h('a', { href: at ? `#/vocab/deck/${at.deck}` : '#/vocab/mine' }, at ? 'Back to the deck' : 'Back to my words'), wordCard(w));
  if (!srs.get(wordKey(w.id))) {
    const learn = btn('Add to my reviews', () => { srs.see(wordKey(w.id)); addXp(2); learn.disabled = true; fill(learn, icon('check', 18), 'It comes back tomorrow'); }, { kind: 'primary' });
    root.append(h('div', { class: 'sticky' }, learn));
  }
}

const TABS = [['', 'Today’s words'], ['decks', 'Decks'], ['sweep', 'Common-word check'], ['mine', 'My words']];

export default {
  route: 'vocab', title: 'Vocab',
  async render(root, params, name) {
    track('vocab');
    if (name === 'word') return wordPage(root, params);
    const [tab = '', id] = params, current = tab === 'deck' ? 'decks' : tab;
    root.append(h('h1', null, 'Vocabulary'), h('nav', { class: 'seg', 'aria-label': 'Vocabulary' }, TABS.map(([k, label]) =>
      h('a', { href: k ? `#/vocab/${k}` : '#/vocab', class: k === current ? 'on' : '', 'aria-current': k === current ? 'page' : null }, label))));
    root.querySelector('.seg .on')?.scrollIntoView({ block: 'nearest', inline: 'center' });
    if (tab === 'decks') await decks(root);
    else if (tab === 'deck') await deck(root, id);
    else if (tab === 'sweep') await sweep(root);
    else if (tab === 'mine') mineList(root);
    else await today(root);
  },
};
