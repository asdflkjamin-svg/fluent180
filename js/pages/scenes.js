import { h, paras, fill, btn, chip, bar, track, audioBtn, accentChip, accentName, answerBox, score, tappable, todayBlock, addXp } from '../core.js';
import * as data from '../data.js';
import { settleScene } from './culture.js';
import { player, flow, browse, soon, notHere, progress, part, voiceOf, wordNotes, shadowLine, speakTask, tryIt } from './listening.js';

const KINDS = { film: 'Film', series: 'Series', sitcom: 'Sitcom', book: 'Book', standup: 'Stand-up', speech: 'Speech' };
const kind = k => KINDS[k] || k;

/** The key lines one at a time: literal meaning, implied meaning, note. */
function lineByLine(x, voice) {
  const el = h('div', { class: 'stack' });
  const show = i => {
    const l = x.lines[i];
    fill(el, h('div', { class: 'row spread' }, h('strong', null, `Line ${i + 1} of ${x.lines.length}`), h('span', { class: 'muted' }, l.who)), bar((i + 1) / x.lines.length, 'Lines'),
      h('section', { class: 'card' }, h('div', { class: 'ex' }, h('p', { class: 'big' }, '“', tappable(l.line), '”'), audioBtn(l.line, { accent: voice })),
        part('What the words say', h('p', null, l.means)), h('div', { class: 'callout' }, h('strong', null, 'What is really being said'), h('p', null, l.implies)),
        l.note && part('Notes', h('p', null, l.note)),
        h('div', { class: 'row spread' }, btn('Previous line', () => show(i - 1), { disabled: i === 0, small: true }), btn('Next line', () => show(i + 1), { disabled: i === x.lines.length - 1, small: true }))));
  };
  show(0);
  return el;
}

/** The learner tells what they caught; then the key lines appear with "caught" marks. */
function caught(x, voice, reading) {
  const out = h('div', { class: 'stack' });
  let first = true;
  const compare = text => fill(out, h('h2', null, 'The key lines'), h('ul', { class: 'words notes' }, x.lines.map(l => {
    const got = text && score(text, l.line).ratio >= 0.6;
    return h('li', null, h('div', { class: 'ex' }, h('div', null, h('small', null, l.who), h('p', null, l.line), got && chip('You caught this', 'good')), audioBtn(l.line, { accent: voice })));
  })), h('p', { class: 'muted' }, 'The next step explains them one by one.'));
  return h('section', { class: 'card' }, h('p', { class: 'q' }, reading ? 'What do you think is going on between these people?' : 'What did you catch?'),
    h('p', { class: 'muted' }, reading ? 'Say or type it in your own words.' : 'Say or type any words and lines you remember. Half a line is fine.'),
    answerBox({ rows: 3, long: true, lang: x.accent, button: 'Compare', onAnswer(text) { if (first) { first = false; addXp(5); } compare(text); } }),
    h('div', null, btn('Show me the lines', () => compare(''), { kind: 'quiet' })), out);
}

function scene(root, x) {
  const reading = x.media?.type !== 'youtube';
  let accent = voiceOf(x.accent);
  const voice = () => accent;
  const chooser = () => accentChip({ value: accent, onchange: a => { accent = a; } });
  const watching = ['listening', 'scene'], speaking = ['speaking', 'scene'], study = reading ? ['reading', 'scene'] : watching;
  flow(root, {
    page: 'scenes', id: x.id, title: x.title, media: reading ? null : player(x.media, { title: `${x.work}: ${x.title}` }),
    chips: [chip(x.work), chip(kind(x.kind)), chip(accentName(x.accent), 'accent-chip')],
    steps: [
      { id: 'context', name: 'Context', skill: study, draw: () => [h('section', { class: 'card' }, h('h2', null, 'Before you start'), paras(x.context), h('div', null, audioBtn(x.context, { accent: voice }))),
        x.culture && h('div', { class: 'callout' }, h('strong', null, 'Why people talk about it'), h('p', null, x.culture))] },
      reading
        ? { id: 'watch', name: 'Read', skill: study, draw: () => [h('p', null, 'There is no clip for this scene. Read the lines, then listen to them.'),
          h('section', { class: 'card script' }, x.lines.map(l => h('div', { class: 'ex' }, h('div', null, h('small', { class: 'muted' }, l.who), h('p', null, tappable(l.line))), audioBtn(l.line, { accent: voice }))))] }
        : { id: 'watch', name: 'Watch', media: true, skill: watching, draw: () => [h('p', { class: 'big' }, 'Watch without subtitles.'),
          h('p', null, 'Watch the faces and listen to the tune of the voices. Then watch it once more for the words.'), x.media.channel && h('p', { class: 'muted' }, `Channel: ${x.media.channel}`)] },
      { id: 'catch', name: reading ? 'Your guess' : 'What you caught', media: 'below', skill: speaking, draw: () => caught(x, voice, reading) },
      { id: 'lines', name: 'Line by line', skill: study, draw: () => [h('div', { class: 'row' }, chooser()), lineByLine(x, voice)] },
      { id: 'vocab', name: 'Words', skill: study, draw: () => wordNotes(x.vocab, accent) },
      { id: 'grammar', name: 'Pattern', skill: study, draw: () => h('section', { class: 'card' }, h('h2', null, 'A pattern worth copying'), h('p', null, x.grammar),
        part('Your turn', h('p', null, 'Make a sentence of your own with this pattern.'), tryIt({ task: `Make your own sentence with this pattern: ${x.grammar}`, kind: 'grammar', lang: x.accent, checklist: ['My sentence follows the pattern.', 'It is about my own life or opinion.'] }))) },
      { id: 'shadow', name: 'Shadow', media: 'below', skill: speaking, draw: mark => [h('div', { class: 'row spread' }, h('p', null, 'Say the lines with the same feeling.'), chooser()),
        x.lines.map((l, i) => h('section', { class: 'card' }, shadowLine(l.line, { accent: voice, who: l.who, onScore: r => mark(i, r) })))] },
      { id: 'questions', name: 'Questions', skill: speaking, draw: () => x.questions.map(q => h('section', { class: 'card' }, h('div', { class: 'ex' }, h('p', { class: 'q' }, q), audioBtn(q, { accent: voice })),
        tryIt({ task: `Answer this question about a scene from ${x.work}: ${q}`, lang: x.accent, checklist: ['I answered the question directly.', 'I gave a reason or an example from the scene.'] }))) },
      { id: 'say', name: 'Your way', skill: speaking, draw: () => h('section', { class: 'card' }, speakTask({ task: x.say, lang: x.accent, checklist: ['I used one line or pattern from the scene.', 'My tone fits the situation.', 'I spoke in full sentences.'] })) },
    ],
    async finish() {
      const b = await todayBlock('scene');
      if (b?.scene !== x.id) return null;
      const left = (await settleScene()).filter(([, href]) => href !== `#/scenes/${x.id}`);
      return h('p', null, left.length ? ['Next: ', h('a', { href: left[0][1] }, left[0][0]), '.'] : 'Today’s scene block is done.');
    },
  });
}

export default {
  route: 'scenes', title: 'Scenes',
  async render(root, [id]) {
    track('listening', 'scene');
    const all = await data.scenes();
    if (id) {
      const x = all.find(s => s.id === id);
      root.append(h('a', { href: '#/scenes' }, 'All scenes'));
      if (x) scene(root, x); else root.append(notHere('scenes'));
      return;
    }
    root.append(h('h1', null, 'Scenes'));
    if (!all.length) { root.append(soon('Scenes: content arrives soon', 'You will study short scenes from films, series and books, line by line.')); return; }
    const done = all.filter(x => progress('scenes', x.id)?.done).length;
    root.append(h('p', { class: 'muted' }, `${done} of ${all.length} scenes done. Watch first, then find out what they really meant.`));
    const today = (await todayBlock('scene'))?.scene;
    browse(root, {
      page: 'scenes', noun: 'scene', items: all, today: today ? [today] : [], filters: [['Any work', x => x.work, w => w], ['Any kind', x => x.kind, kind]], group: x => x.work,
      chips: x => [chip(kind(x.kind)), chip(accentName(x.accent), 'accent-chip'), x.media?.type !== 'youtube' && chip('Read')], note: () => '',
    });
  },
};
