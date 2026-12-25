import { h, paras, fill, btn, chip, track, doneBlock, addXp, audioBtn, todayBlock, pageState, savePage } from '../core.js';
import * as data from '../data.js';
import { flow, browse, soon, notHere, part, prose, wordNotes, ask, tryIt, speakTask, whileShown } from './listening.js';

const speeds = () => (pageState('reading').speeds ||= []);
const average = list => Math.round(list.reduce((t, s) => t + s.wpm, 0) / list.length);

/** The passage. The first reading is timed: the clock stops while a word sheet is open or the page is hidden. */
function passage(x) {
  const el = h('div', { class: 'stack' });
  const count = x.text.trim().split(/\s+/).length;
  const text = () => h('article', { class: 'card reader' }, prose(x.text, x.glossary));
  const listen = () => h('div', { class: 'row' }, audioBtn(x.text.replace(/_/g, ''), { label: 'Listen to the passage' }), h('span', { class: 'muted' }, 'Listen to the passage'));
  const lead = () => x.context && h('section', { class: 'callout' }, h('strong', null, 'Before you read'), paras(x.context));
  const source = x.source && h('p', { class: 'muted' }, 'Source: ', x.source.page ? h('a', { href: x.source.page, target: '_blank', rel: 'noopener' }, x.source.name) : x.source.name, ` (${x.source.licence === 'about' ? 'our own text about the work' : x.source.licence})`);
  const last = () => speeds().filter(s => s.id === x.id).pop();
  const start = () => {
    let secs = 0;
    whileShown(el, () => { if (!document.hidden && !document.querySelector('dialog[open]')) secs += 0.25; }, 250);
    let over = false;
    fill(el, h('p', { class: 'muted' }, 'Read at a natural speed. Tap any word you do not know: the clock waits for you.'), lead(), text(),
      btn('I have finished reading', () => {
        if (over) return;
        over = true;
        const wpm = Math.round(count / Math.max(secs, 1) * 60);
        if (wpm > 700) return rest('That was too fast to be a real reading, so the speed was not saved.');
        speeds().push({ t: Date.now(), id: x.id, wpm });
        if (speeds().length > 200) speeds().shift();
        savePage('reading');
        addXp(5);
        rest();
      }, { kind: 'primary', class: 'wide' }));
    window.scrollTo(0, 0);
  };
  const rest = note => {
    const s = last();
    fill(el, note ? h('p', { class: 'callout warn', role: 'status' }, note) : h('div', { class: 'callout', role: 'status' }, h('strong', null, `${s.wpm} words a minute`),
      h('p', null, `Your average is ${average(speeds())}. Educated native speakers read about 200 to 300 words a minute.`)),
    h('div', { class: 'row spread' }, listen(), btn('Read it again, timed', start, { small: true })), lead(), text(), source);
  };
  if (last()) rest();
  else {
    fill(el, h('section', { class: 'card' }, h('h2', null, x.work || x.title), h('p', null, `${x.author}. ${count} words, about ${Math.max(1, Math.round(count / 180))} min.`),
      lead(), h('p', null, 'We measure your reading speed. Read for the meaning, not for every word.'), h('div', null, btn('Start reading', start, { kind: 'primary' }))), source);
  }
  return el;
}

function lesson(root, x) {
  const skill = ['reading'];
  const lookBack = () => h('details', { class: 'card' }, h('summary', null, 'Look back at the passage'), h('div', { class: 'reader' }, prose(x.text, x.glossary)));
  flow(root, {
    page: 'reading', id: x.id, title: x.title, chips: [chip(x.author), chip(x.level, 'accent-chip'), chip(`${x.words} words`)],
    steps: [
      { id: 'read', name: 'Read', skill, draw: () => passage(x) },
      { id: 'words', name: 'Words', skill, draw: () => [h('p', null, 'Words from the passage. Can you find each one again in the text?'), wordNotes(x.glossary), lookBack()] },
      { id: 'questions', name: 'Questions', skill, draw: mark => [lookBack(), x.questions.map((q, i) => h('section', { class: 'card' }, ask(q, { onDone: good => mark(i, good ? 1 : 0) })))] },
      { id: 'grammar', name: 'Grammar spot', skill, draw: () => h('section', { class: 'card' }, h('h2', null, 'Grammar spot'), paras(x.grammar),
        part('Your turn', h('p', null, 'Write or say one sentence of your own with this pattern.'), tryIt({ task: `Make your own sentence with this pattern: ${x.grammar}`, kind: 'grammar', checklist: ['My sentence follows the pattern.', 'I would really say this.'] }))) },
      { id: 'retell', name: 'Retell', skill, draw: () => h('section', { class: 'card' }, speakTask({ task: x.retell, checklist: ['I told it in my own words.', 'I kept the events in order.', 'I used two words from the passage.', 'I kept to one tense.'] })) },
    ],
    async finish() {
      if ((await todayBlock('reading'))?.reading !== x.id) return null;
      doneBlock('reading');
      return h('p', null, 'Today’s reading is done.');
    },
  });
}

export default {
  route: 'reading', title: 'Reading',
  async render(root, [id]) {
    track('reading');
    const all = await data.readings();
    if (id) {
      const x = all.find(r => r.id === id);
      root.append(h('a', { href: '#/reading' }, 'All readings'));
      if (x) lesson(root, x); else root.append(notHere('reading'));
      return;
    }
    root.append(h('h1', null, 'Reading'), h('div', { class: 'row' }, h('a', { class: 'btn', href: '#/library' }, 'My own books and subtitles')));
    if (!all.length) { root.append(soon('Readings: content arrives soon', 'You will read passages from books and tap any word for its meaning. You can already open your own books in My library.')); return; }
    const list = speeds();
    if (list.length) root.append(h('p', { class: 'muted' }, `Your reading speed: ${average(list.slice(-5))} words a minute (average of the last ${Math.min(5, list.length)}).`));
    const today = (await todayBlock('reading'))?.reading;
    browse(root, {
      page: 'reading', noun: 'passage', items: all, today: today ? [today] : [], filters: [['Any author', x => x.author, a => a], ['Any level', x => x.level, l => l]],
      chips: x => [chip(x.level, 'accent-chip'), chip(`${x.words} words`)], note: x => x.author,
    });
  },
};
