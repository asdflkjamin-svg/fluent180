// Lazy JSON loaders. Each file is fetched once, when first needed, and kept in memory.
const cache = new Map();

/** Load a JSON file under the site root. Resolves to null when it is missing or cannot be reached. */
export function load(path) {
  if (!cache.has(path)) {
    cache.set(path, fetch(path)
      .then(r => {
        if (r.status === 404) return null;
        if (!r.ok) throw new Error(`HTTP ${r.status}`);
        return r.json();
      })
      .catch(err => {
        cache.delete(path); // try again next time: probably offline
        console.warn(`Could not load ${path}: ${err.message}`);
        return null;
      }));
  }
  return cache.get(path);
}

const list = name => async () => (await load(`data/${name}.json`)) || [];
export async function index() {
  const info = await load('data/index.json');
  for (const id of info?.adult || []) adultIds.add(String(id));
  return info;
}
export const day = n => load(`data/days/${String(n).padStart(3, '0')}.json`);
export const grammar = list('grammar');
export const pron = list('pron');
export const listening = list('listening');
export const scenes = list('scenes');
export const readings = list('readings');
export const writing = list('writing');
export const culture = list('culture');
export const social = list('social');
export const core3000 = list('core3000');

/* 18+ gate: vulgar and offensive items stay out of everything below until the learner switches them on. */
const adultIds = new Set(); // filled from index.json, which the app loads first
let adultOn = () => false;
export const setGate = fn => { adultOn = fn; };
/** Is this a vulgar or offensive item (or one of the notorious deck)? */
export const isAdult = id => /^no-/.test(String(id)) || adultIds.has(String(id));
/** Is it switched off at the moment? */
export const hidden = id => isAdult(id) && !adultOn();

/** The words of one deck, without hidden items. */
export async function deck(id) {
  const all = (await load(`data/words/${id}.json`)) || [];
  if (adultOn()) return all;
  return id === 'notorious' ? [] : all.filter(w => w.register !== 'vulgar' && w.register !== 'offensive');
}

/** Find one item by id in a list loaded above: await find(grammar, 'articles-1') */
export const find = async (loader, id) => (await loader()).find(x => String(x.id) === String(id)) || null;

/** Every word in every deck that is switched on, light: [{id, word, deck, gloss, level, forms}] */
let lightWords;
export async function wordIndex() {
  if (!lightWords) {
    const [rows] = await Promise.all([load('data/word-index.json'), index()]);
    if (!rows) return [];
    lightWords = rows.map(([id, word, deckId, gloss, level, forms]) => ({ id, word, deck: deckId, gloss, level, forms }));
  }
  return lightWords.filter(w => !hidden(w.id));
}

/** Full words for a list of ids, in the same order. Unknown ids are left out. */
export async function words(ids) {
  const where = new Map((await wordIndex()).map(w => [String(w.id), w.deck]));
  const decks = [...new Set(ids.map(id => where.get(String(id))).filter(Boolean))];
  const found = new Map();
  await Promise.all(decks.map(async d => {
    for (const w of await deck(d)) found.set(String(w.id), w);
  }));
  return ids.map(id => found.get(String(id))).filter(Boolean);
}
export const word = async id => (await words([id]))[0] || null;

/** Dictionary forms a word might come from: "tried" -> try, "running" -> run. */
export function baseForms(raw) {
  const w = raw.toLowerCase().replace(/[’‘]/g, "'").replace(/^[^a-z0-9]+|[^a-z0-9]+$/g, '').replace(/'s$/, '');
  const out = [w];
  const add = (end, ...swaps) => {
    if (w.endsWith(end) && w.length > end.length + 1) for (const s of swaps) out.push(w.slice(0, -end.length) + s);
  };
  add('ies', 'y'); add('es', '', 'e'); add('s', '');
  add('ied', 'y'); add('ed', '', 'e'); add('ing', '', 'e');
  add('ier', 'y'); add('iest', 'y'); add('er', '', 'e'); add('est', '', 'e'); add('ly', '', 'le');
  const double = w.match(/^(.*([bdgklmnprt]))\2(ed|ing|er|est)$/);
  if (double) out.push(double[1]);
  return [...new Set(out)].filter(Boolean);
}

/** Look for a word or phrase in the local decks. */
export async function findLocal(raw) {
  const all = await wordIndex();
  for (const form of baseForms(raw)) {
    const hit = all.find(w => w.word.toLowerCase() === form) || all.find(w => w.forms.some(f => f.toLowerCase() === form));
    if (hit) return word(hit.id);
  }
  return null;
}
