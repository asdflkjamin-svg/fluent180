import { S, h, icon, btn, bar, chip, DAYS, dayNumber, todayPlan, blockState, doneBlock, daySecs, streak, dateKey, duration, profile, srs, dueSlips, route, accentName, emptyCard } from '../core.js';
import * as data from '../data.js';

const INFO = {
  review: ['Review', 'review'], vocab: ['Vocabulary', 'vocab'], grammar: ['Grammar', 'grammar'], listening: ['Listening', 'listening'],
  scene: ['Scene and culture', 'scenes'], speaking: ['Speaking', 'speaking'], reading: ['Reading', 'reading'], writing: ['Writing', 'writing'], test: ['Test', 'tests'],
};

/** What a block contains: {start: address or null when empty, text, links: [[label, address]]} */
async function contents(b) {
  // The day file carries the titles of what it links to; the big content files load only as a fallback.
  const known = (await todayPlan())?.titles || {};
  const title = async (loader, id) => known[id] || (await data.find(loader, id))?.title || id;
  const links = [];
  switch (b.id) {
    case 'review': {
      const n = srs.due().length + dueSlips().length;
      return { start: '#/review', text: n ? `${n} ${n === 1 ? 'item is' : 'items are'} waiting.` : 'Nothing is due. New items come back tomorrow.' };
    }
    case 'vocab':
      if (!b.words?.length) return {};
      return { start: '#/vocab', text: `${b.words.length} words${b.life?.length ? `, ${b.life.length} daily-life words` : ''}${b.expr?.length ? ` and ${b.expr.length} everyday expressions` : ''}${b.again ? '. Many of them come round a second time' : ''}.` };
    case 'grammar':
      return b.unit ? { start: `#/grammar/${b.unit}`, text: await title(data.grammar, b.unit) } : {};
    case 'listening':
      for (const id of b.lessons || []) links.push([await title(data.listening, id), `#/listening/${id}`]);
      break;
    case 'scene':
      if (b.scene) links.push([await title(data.scenes, b.scene), `#/scenes/${b.scene}`]);
      for (const id of b.culture || []) links.push([await title(data.culture, id), `#/culture/${id}`]);
      break;
    case 'speaking':
      if (b.pron) links.push([`Sound: ${await title(data.pron, b.pron)}`, `#/speaking/pron/${b.pron}`]);
      if (b.social) links.push([`${/^gc-/.test(b.social) ? 'Group chat' : /^ielts/.test(b.social) ? 'IELTS talk' : 'Role-play'}: ${await title(data.social, b.social)}`, `#/speaking/social/${b.social}`]);
      if (b.talk) links.push([`Two-minute talk: ${b.talk}`, '#/speaking/talk']);
      break;
    case 'reading':
      return b.reading ? { start: `#/reading/${b.reading}`, text: await title(data.readings, b.reading) } : {};
    case 'writing':
      return b.task ? { start: `#/writing/${b.task}`, text: await title(data.writing, b.task) } : {};
    case 'test':
      return { start: `#/tests/${b.kind}`, text: b.kind === 'level' ? 'Level test: see how far you have come.' : 'Weekly test: this week’s words, grammar, listening and slang.' };
  }
  return links.length ? { start: links[0][1], links } : {};
}

async function card(b, next) {
  const [name, ic] = INFO[b.id];
  const { start, text, links } = await contents(b);
  const st = blockState(b.id);
  const mins = Math.floor(st.secs / 60);
  return h('section', { class: `card block ${st.done ? 'done' : ''} ${next ? 'next' : ''}`, dataset: { block: b.id } },
    h('div', { class: 'block-head' }, icon(ic, 26), h('h2', null, name), st.done ? chip('Done', 'good') : h('span', { class: 'muted' }, `${mins} of ${b.mins} min`)),
    bar(st.done ? 1 : mins / b.mins, `${name}: minutes done`),
    links ? h('ul', { class: 'block-links' }, links.map(([label, href]) => h('li', null, h('a', { href }, label))))
      : h('p', { class: start ? '' : 'muted' }, start ? text : 'Content for this block arrives soon.'),
    h('div', { class: 'row' },
      start && h('a', { class: `btn ${next ? 'primary' : ''}`, href: start }, st.secs > 30 ? 'Continue' : 'Start'),
      (start || st.done) && btn(st.done ? 'Not done yet' : 'Mark as done', () => { doneBlock(b.id, !st.done); route(); }, { kind: 'quiet' })));
}

export default {
  route: 'today', title: 'Today',
  async render(root) {
    const n = dayNumber(), plan = await todayPlan(), secs = daySecs();
    const xp = S.log[dateKey()]?.xp || 0, days = streak();
    root.append(h('div', { class: 'hello' }, h('h1', null, `Day ${n} of ${DAYS}`),
      plan && h('p', { class: 'muted' }, `Week ${plan.week}: ${plan.theme}. Today’s accent: ${accentName(plan.accent)}.`)));
    if (!S.profile.start) {
      root.append(h('section', { class: 'card' }, h('h2', null, 'Ready to begin?'),
        h('p', null, 'You will study eight blocks a day. Every block shows its minutes, and you can take them in any order. Your progress stays on this device.'),
        h('div', { class: 'row' }, btn('Start day 1 today', () => { profile({ start: dateKey() }); route(); }, { kind: 'primary' }), h('a', { class: 'btn quiet', href: '#/settings' }, 'Settings first'))));
    }
    root.append(h('div', { class: 'stats' },
      h('div', { class: 'stat' }, h('strong', null, duration(secs)), h('span', null, 'today')),
      h('div', { class: 'stat' }, h('strong', null, String(days)), h('span', null, 'day streak')),
      h('div', { class: 'stat' }, h('strong', null, String(xp)), h('span', null, 'points today'))));
    if (n === 1 && !S.tests.some(t => t.kind === 'placement')) {
      root.append(h('section', { class: 'card', dataset: { placement: '' } }, h('h2', null, 'Where do you start?'),
        h('p', null, 'A placement test of about 15 minutes shows your level today. On day 30 you can see how far you have come.'),
        h('div', null, h('a', { class: 'btn', href: '#/tests/placement' }, 'Take the placement test'))));
    }
    if (!plan) {
      root.append(emptyCard('Today’s plan is not here yet', navigator.onLine ? 'The plan for this day has not been published. You can still study from the Practice page.' : 'You are offline and this day is not saved on this device yet.',
        h('a', { class: 'btn primary', href: '#/practice' }, 'Open Practice')));
      return;
    }
    const finished = plan.blocks.filter(b => blockState(b.id).done).length;
    root.append(h('div', { class: 'stack' }, h('p', null, h('strong', null, `${finished} of ${plan.blocks.length} blocks done`)), bar(finished / plan.blocks.length, 'Blocks done')));
    const nextUp = plan.blocks.find(b => !blockState(b.id).done && (b.id !== 'review' || srs.due().length + dueSlips().length) && contentsKnown(b));
    root.append(h('div', { class: 'blocks' }, await Promise.all(plan.blocks.map(b => card(b, b === nextUp)))));
  },
};

/** Does the plan name anything for this block? */
const contentsKnown = b => !!(b.id === 'review' || b.id === 'test' || b.words?.length || b.unit || b.lessons?.length || b.scene || b.culture?.length || b.talk || b.reading || b.task);
