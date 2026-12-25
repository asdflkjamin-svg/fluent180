import { S, h, svg, bar, btn, chip, SKILLS, daySecs, dateKey, addDays, duration, streak, srs, exportState, emptyCard, dayNumber, slipOpen } from '../core.js';
import * as data from '../data.js';

const NAMES = { vocab: 'Vocabulary', grammar: 'Grammar', listening: 'Listening', speaking: 'Speaking', pron: 'Sounds', reading: 'Reading', writing: 'Writing', culture: 'Culture', review: 'Review' };
const GOAL = 8 * 3600;
const card = (title, ...children) => h('section', { class: 'card' }, h('h2', null, title), ...children);

/** Column chart of hours. rows: [{label, long, secs}]; goal in seconds, optional. */
function columns(rows, goal) {
  const W = innerWidth < 640 ? 340 : 640, H = 220, left = W < 640 ? 24 : 34, base = 188, top = 12;
  const most = Math.max(3600, goal || 0, ...rows.map(r => r.secs)), hours = Math.ceil(most / 3600), step = Math.max(1, Math.ceil(hours / 4));
  const y = secs => base - (secs / (hours * 3600)) * (base - top), slot = (W - left) / rows.length, wide = Math.min(36, slot * 0.62);
  const lines = [];
  for (let k = 0; k <= hours; k += step) lines.push(svg('text', { x: left - 8, y: y(k * 3600) + 4, 'text-anchor': 'end' }, `${k}`), svg('rect', { class: 'track', x: left, y: y(k * 3600), width: W - left, height: 1 }));
  return svg('svg', { class: 'chart', viewBox: `0 0 ${W} ${H}`, role: 'img', 'aria-label': `Hours: ${rows.map(r => `${r.long} ${duration(r.secs)}`).join(', ')}` }, lines,
    goal && svg('line', { class: 'goal', x1: left, x2: W, y1: y(goal), y2: y(goal) }),
    rows.map((r, i) => {
      const x = left + slot * i + (slot - wide) / 2, tall = r.secs ? Math.max(3, base - y(r.secs)) : 0;
      return svg('g', null, svg('title', null, `${r.long}: ${duration(r.secs)}`), svg('rect', { x: left + slot * i, y: top, width: slot, height: base - top, fill: 'transparent' }),
        svg('rect', { class: 'mark', x, y: base - tall, width: wide, height: tall, rx: Math.min(4, tall / 2) }), svg('text', { x: x + wide / 2, y: H - 12, 'text-anchor': 'middle' }, r.label));
    }));
}

const bars = rows => {
  const most = Math.max(1, ...rows.map(r => r[1]));
  return h('div', { class: 'skillbars' }, rows.map(([label, n, text]) => h('div', null, h('span', null, label), bar(n / most, label), h('span', null, text))));
};

function calendar() {
  const today = dateKey(), weekday = (new Date().getDay() + 6) % 7, cells = [];
  for (let i = -(28 + weekday); i <= 6 - weekday; i++) {
    const key = addDays(today, i), secs = daySecs(key), xp = S.log[key]?.xp || 0;
    const level = secs >= GOAL / 2 ? 'l2' : secs >= 600 || xp >= 50 ? 'l1' : '';
    cells.push(h('span', { class: `${level} ${i === 0 ? 'today' : ''}`, title: `${key}: ${duration(secs)}`, style: i > 0 ? { opacity: 0.4 } : null }, String(Number(key.slice(8)))));
  }
  return h('div', { class: 'calendar' }, ['M', 'T', 'W', 'T', 'F', 'S', 'S'].map(d => h('span', { class: 'h' }, d)), cells);
}

export const testName = t => `${{ level: 'Level test', placement: 'Placement test' }[t.kind] || 'Weekly test'}${t.day ? ` (day ${t.day})` : ''}`;

export function download(name, text) {
  const url = URL.createObjectURL(new Blob([text], { type: 'application/json' }));
  h('a', { href: url, download: name }).click();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
}

export default {
  route: 'progress', title: 'Progress',
  async render(root) {
    const today = dateKey(), [index, grammar] = await Promise.all([data.index(), data.grammar()]);
    const dates = Object.keys(S.log), total = dates.reduce((t, k) => t + daySecs(k), 0);
    const perDay = Array.from({ length: 14 }, (_, i) => addDays(today, i - 13)).map(k => ({ label: String(Number(k.slice(8))), long: k, secs: daySecs(k) }));
    const weekday = (new Date().getDay() + 6) % 7;
    const perWeek = Array.from({ length: 8 }, (_, i) => addDays(today, -weekday - 7 * (7 - i))).map(k => ({
      label: `${Number(k.slice(8))}/${Number(k.slice(5, 7))}`, long: `Week from ${k}`, secs: Array.from({ length: 7 }, (_, d) => daySecs(addDays(k, d))).reduce((a, b) => a + b, 0),
    }));
    const since = addDays(today, -6);
    const skills = SKILLS.map(s => [NAMES[s], dates.filter(k => k >= since).reduce((t, k) => t + (S.log[k][s] || 0), 0)]).sort((a, b) => b[1] - a[1]);
    const words = Object.keys(S.srs).filter(k => /^[wx]:/.test(k)), count = s => words.filter(k => srs.state(k) === s).length;
    const units = Object.keys(S.srs).filter(k => k.startsWith('g:'));
    const rules = Object.entries(S.slips.filter(slipOpen).reduce((o, s) => { const r = s.rule || s.kind || 'Other'; o[r] = (o[r] || 0) + (s.times || 1); return o; }, {})).sort((a, b) => b[1] - a[1]).slice(0, 8);

    root.append(h('h1', null, 'Progress'),
      h('div', { class: 'stats' }, h('div', { class: 'stat' }, h('strong', null, `${Math.floor(total / 3600)} h`), h('span', null, 'in total')),
        h('div', { class: 'stat' }, h('strong', null, String(streak())), h('span', null, 'day streak')), h('div', { class: 'stat' }, h('strong', null, `${dayNumber()}`), h('span', null, 'of 180 days'))),
      card('Hours each day', h('p', { class: 'muted' }, 'Last 14 days. The dashed line is 8 hours.'), columns(perDay, GOAL)),
      card('Hours each week', columns(perWeek)),
      card('Last 7 days by skill', skills.some(s => s[1]) ? bars(skills.map(([n, s]) => [n, s, duration(s)])) : h('p', { class: 'muted' }, 'Time appears here as you study.')),
      card('Study days', calendar(), h('p', { class: 'muted' }, 'Pale: at least 10 minutes. Full colour: 4 hours or more.')),
      card('Words', bars([['Seen', count('seen')], ['Understood', count('understood')], ['Spoken', count('spoken')], ['Owned', count('owned')]].map(([n, c]) => [n, c, String(c)])),
        h('p', { class: 'muted' }, `${words.length} met${index ? `, out of ${index.counts.words}` : ''}. A word is owned when you have said it and still remember it after two months.`)),
      card('Grammar units', bar(grammar.length ? units.length / grammar.length : 0, 'Grammar units started'), h('p', null, `${units.length} of ${grammar.length} started, ${units.filter(k => S.srs[k].box >= 3).length} secure.`)),
      card('Mistakes by rule', rules.length ? bars(rules.map(([r, n]) => [r, n, String(n)])) : h('p', { class: 'muted' }, 'No open mistakes. They are collected when your sentences are checked.')),
      card('Tests', S.tests.length ? h('table', null, h('thead', null, h('tr', null, h('th', null, 'Date'), h('th', null, 'Test'), h('th', { class: 'n' }, 'Result'))),
        h('tbody', null, S.tests.slice().sort((a, b) => b.t - a.t).map(t => h('tr', null, h('td', null, dateKey(new Date(t.t))), h('td', null, t.parts ? h('a', { class: 'test-link', href: `#/tests/result/${t.id}` }, testName(t)) : testName(t)), h('td', { class: 'n' }, t.level ? `about ${t.level}` : `${Math.round((t.ratio || 0) * 100)}%`)))))
        : h('p', { class: 'muted' }, 'Your first weekly test is on day 7.'), h('div', null, h('a', { class: 'btn', href: '#/tests' }, 'All tests'))),
      h('div', { class: 'row' }, btn('Export my progress', () => download(`fluent180-${today}.json`, exportState()), { kind: 'primary' }), h('a', { class: 'btn quiet', href: '#/settings' }, 'Import or sync')));
  },
};
