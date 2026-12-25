// Runs the app's own answer matching over the file given as argument: the wrong sentence of a fix or transform drill
// must not be accepted, options must differ once punctuation is gone, and every answer must be accepted.
import fs from 'node:fs';
const root = new URL('../../', import.meta.url), read = p => fs.readFileSync(new URL(p, root), 'utf8');
const core = read('js/core.js'), page = read('js/pages/grammar.js');
const code = [core.slice(core.indexOf('const SHORT'), core.indexOf('export const isMatch')), page.slice(page.indexOf('const DONE_FORM'), page.indexOf('/** What goes into the list'))].join('\n').replace(/export /g, '');
const { normalise, accepts, quoted } = new Function(`${code}; return { normalise, accepts, quoted };`)();
let bad = 0;
const say = (...a) => { bad++; console.log(...a); };
for (const u of JSON.parse(fs.readFileSync(process.argv[2], 'utf8'))) u.drills.forEach((d, i) => {
  const at = `${u.id} drill ${i}:`;
  if (d.type === 'say') return;
  if (d.type === 'choose') { if (new Set(d.options.map(normalise)).size < d.options.length) say(at, 'options look the same', d.options); return; }
  if (d.type === 'gap' && !/_{3}/.test(quoted(d.prompt))) say(at, 'the gap is not in the first quotation', d.prompt);
  if (d.type === 'fix' && !quoted(d.prompt)) say(at, 'no quoted sentence', d.prompt);
  if (d.type !== 'gap' && quoted(d.prompt) && accepts(d, quoted(d.prompt))) say(at, 'the prompt sentence is accepted', d.prompt);
  for (const a of d.answers) if (!accepts(d, a)) say(at, 'answer refused', a);
});
console.log(bad ? `${bad} matching problems` : 'matching: no problems');
process.exit(bad ? 1 : 0);
