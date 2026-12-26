import { S, h, fill, icon, btn, ACCENTS, DAYS, setting, profile, applyTheme, dateKey, addDays, dayNumber, exportState, importState, resetState, syncNow, say, sheet, toast, route } from '../core.js';
import { DEFAULT_MODEL, MODELS, gemini, hasKey } from '../ai.js';
import { download } from './progress.js';

const card = (title, ...children) => h('section', { class: 'card' }, h('h2', null, title), ...children);
const field = (label, control, help) => h('label', { class: 'setting' }, h('span', null, label), control, help && h('small', null, help));
const input = attrs => h('input', { class: 'field', autocomplete: 'off', ...attrs });
const select = (value, options, onchange) => h('select', { class: 'field', value, onchange: e => onchange(e.target.value) }, options.map(([v, t]) => h('option', { value: v }, t)));
const link = (href, text) => h('a', { href, target: '_blank', rel: 'noopener noreferrer' }, text);

/** Run an async action from a button and report under it. */
function action(label, run, opts) {
  const note = h('p', { class: 'note', role: 'status' });
  const b = btn(label, async () => {
    b.disabled = true;
    note.textContent = 'Working…';
    try { note.textContent = await run(); } catch (e) { note.textContent = e.message; }
    b.disabled = false;
  }, opts);
  return h('div', { class: 'stack' }, h('div', null, b), note);
}

/** Switching strong language on needs a plain yes. Switching it off does not. */
function adultSwitch(box) {
  if (!box.checked) return setting({ adult: false });
  box.checked = false;
  const ask = sheet('Show strong language?', h('p', null, 'You will see swear words, sexual words, insults and slurs, with their meaning and how strong they are. They are here so that you understand films, songs and people online. The slurs are for recognition only.'),
    h('p', null, 'Only go on if you are 18 or older.'),
    h('div', { class: 'row' }, btn('I am 18 or older, show it', () => { setting({ adult: true }); box.checked = true; ask.close(); }, { kind: 'primary' }), btn('Keep it off', () => ask.close())));
}

export default {
  route: 'settings', title: 'Settings',
  render(root) {
    const { profile: p, settings: s } = S;
    const start = input({ type: 'date', value: p.start, max: dateKey(), onchange: () => { if (start.value) { profile({ start: start.value }); day.value = dayNumber(); } } });
    const day = input({ type: 'number', min: 1, max: DAYS, inputmode: 'numeric', value: dayNumber(), onchange: () => {
      const n = Math.min(DAYS, Math.max(1, Math.round(Number(day.value)) || 1));
      day.value = n;
      profile({ start: addDays(dateKey(), 1 - n) });
      start.value = S.profile.start;
      toast(`Today is now day ${n}.`);
    } });
    const rate = h('output', null, `${p.voiceRate}×`);
    const file = h('input', { type: 'file', accept: 'application/json,.json', hidden: true, onchange: async () => {
      const chosen = file.files[0];
      file.value = '';
      if (!chosen) return;
      try { importState(await chosen.text()); toast('Your progress was imported.'); route(); } catch (e) { toast(e.message, { ms: 7000 }); }
    } });
    const models = h('datalist', { id: 'models' }, MODELS.map(m => h('option', { value: m })));
    const model = input({ value: s.model || DEFAULT_MODEL, list: 'models', spellcheck: 'false', onchange: () => { const v = model.value.trim(); setting({ model: v === DEFAULT_MODEL ? '' : v }); model.value = v || DEFAULT_MODEL; } });

    root.append(h('h1', null, 'Settings'),
      card('Course', field('Start date', start), field('Today is day', day, 'Missed some days? Put the number of the day you want to do today.'),
        field('Your level now', select(p.level, ['B1', 'B2', 'C1'].map(l => [l, l]), level => profile({ level })))),
      card('Voices', field('Accent for reading aloud', select(p.accent, Object.entries(ACCENTS), accent => profile({ accent }))),
        field(h('span', null, 'Speed: ', rate), h('input', { type: 'range', min: 0.6, max: 1.3, step: 0.05, value: p.voiceRate, style: { width: '100%', minHeight: '44px' }, oninput: e => { rate.textContent = `${e.target.value}×`; profile({ voiceRate: Number(e.target.value) }); } })),
        h('div', null, btn('Hear it', () => say('Hello! This is how your lessons will sound.'), { icon: 'sound' })),
        h('div', null, h('strong', null, 'Accents to train'), h('div', { class: 'grid' }, Object.entries(ACCENTS).map(([k, name]) => h('label', { class: 'check' },
          h('input', { type: 'checkbox', checked: p.accents.includes(k), onchange: e => {
            const next = Object.keys(ACCENTS).filter(a => (a === k ? e.target.checked : S.profile.accents.includes(a)));
            if (!next.length) { e.target.checked = true; toast('Keep at least one accent.'); return; }
            profile({ accents: next });
          } }), name))))),
      card('Appearance', field('Theme', select(s.theme, [['light', 'Light'], ['dark', 'Dark'], ['auto', 'Same as my device']], theme => { setting({ theme }); applyTheme(); }))),
      card('Gemini feedback (free, optional)',
        h('p', null, 'With your own free key from ', link('https://aistudio.google.com/apikey', 'Google AI Studio'), ', the app can correct your sentences and act as a speaking partner. Without it, you still get grammar checks and model answers.'),
        field('API key', input({ type: 'password', value: s.geminiKey, placeholder: 'Paste your key', oninput: e => setting({ geminiKey: e.target.value.trim() }) }),
          'Stored on this device only, never exported or synced. Your sentences are sent to Google when you ask for feedback; on the free plan Google may use them to improve its products.'),
        field('Model', model, `Change this only if Google retires the model. Free models today: ${MODELS.join(', ')}.`), models,
        h('div', null, btn('Use the standard model', () => { setting({ model: '' }); model.value = DEFAULT_MODEL; toast(`The model is now ${DEFAULT_MODEL}.`); }, { small: true })),
        action('Test the key', async () => {
          if (!hasKey()) throw new Error('Paste a key first.');
          await gemini('Reply with the single word: ready', { maxTokens: 4096, think: 'low' });
          return 'The key works.';
        })),
      card('Your data', h('p', null, 'Your progress lives in this browser. Export it now and then, or sync it to a private GitHub Gist to use several devices.'),
        h('div', { class: 'row' }, btn('Export to a file', () => download(`fluent180-${dateKey()}.json`, exportState())), btn('Import a file', () => file.click()), file),
        field('GitHub token', input({ type: 'password', value: s.gistToken, placeholder: 'Optional', oninput: e => setting({ gistToken: e.target.value.trim() }) }), h('span', null, 'Make a ', link('https://github.com/settings/tokens/new?scopes=gist&description=Fluent%20180', 'token with only the “gist” permission'), '. It stays on this device.')),
        field('Gist id', input({ value: s.gistId, placeholder: 'Filled in by the first sync', oninput: e => setting({ gistId: e.target.value.trim() }) })),
        action('Sync now', async () => { await syncNow(); applyTheme(); return `Synced at ${new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })}.`; })),
      card('Strong language', h('label', { class: 'check' }, h('input', { type: 'checkbox', checked: s.adult, onchange: e => adultSwitch(e.target) }), h('span', null, 'I am 18 or older. Show strong language.')),
        h('p', { class: 'muted' }, 'This shows the “notorious words” deck and the vulgar or offensive items of the other decks. While it is off, they appear nowhere in the app.')),
      card('Start again', h('p', null, 'This removes all progress, saved words, imported books and keys from this device.'), h('div', null, btn('Reset everything', () => {
        const box = sheet('Reset everything?', h('p', null, 'This cannot be undone. Export your progress first if you may want it back.'),
          h('div', { class: 'row' }, btn('Delete my progress', () => { resetState(); location.reload(); }, { kind: 'danger' }), btn('Keep it', () => box.close(), { kind: 'primary' })));
      }, { kind: 'danger' }))),
      h('a', { class: 'card link', href: '#/about' }, icon('idea', 26), h('div', null, h('h3', null, 'About, credits and limits'), h('p', { class: 'muted' }, 'Where the content comes from, what stays private, and what this app cannot do'))));
  },
};
