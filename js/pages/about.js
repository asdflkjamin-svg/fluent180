import { h, track } from '../core.js';

const link = (href, text) => h('a', { href, target: '_blank', rel: 'noopener noreferrer' }, text);
const card = (title, ...children) => h('section', { class: 'card' }, h('h2', null, title), ...children);
const rows = list => h('dl', { class: 'pairs credits' }, list.map(([name, ...text]) => h('div', null, h('dt', null, name), h('dd', null, ...text))));
const points = list => h('ul', { class: 'rules' }, list.map(t => h('li', null, ...[].concat(t))));

export default {
  route: 'about', title: 'About',
  render(root) {
    track(null);
    root.append(h('a', { href: '#/settings' }, 'Settings'), h('h1', null, 'About, credits and limits'),
      card('What this is', h('p', null, 'Fluent 180 is a free 180-day English course for Urdu speakers who are at about B2 and want to reach C1. It has no account, no advertising and no tracking.')),
      card('What stays private', points([
        'Your progress, your settings, your Gemini key and the books and subtitles you import stay in this browser, on this device. There is no Fluent 180 server.',
        'Nothing is loaded from other websites until you press something: play, check, look up, refresh or sync.',
        'A grammar check sends that text to LanguageTool. A word lookup sends that word to the Free Dictionary API. With your own Gemini key, feedback and conversations are sent to Google; on the free plan Google may use them to improve its products.',
        'Speech recognition belongs to your browser. Chrome normally sends the sound to Google to turn it into text.',
        'Playing a video connects you to YouTube, and playing a recording connects you to the site that hosts it.',
        'If you turn on sync, your progress goes to a private Gist in your own GitHub account. Keys, tokens and imported books are never exported or synced.'])),
      card('What this app cannot do', points([
        'Speech recognition works best in Chrome, on Android and on a computer. In other browsers you may have to type your answers.',
        'It does not measure single sounds. It shows which words your browser recognised, which is only a hint about your pronunciation.',
        'Conversations with a partner and detailed feedback need your own free Gemini key. Without one you get model answers, checklists and a grammar check.',
        'Artificial intelligence and grammar checkers make mistakes. If a correction looks strange, check it.',
        'Trends cannot refresh by themselves. Reddit usually blocks the app, so you paste titles or phrases that you have seen.',
        'The Urdu has not been checked by a native speaker yet. Some lines may sound stiff or be wrong.',
        'Levels and bands are rough estimates, not exam results.',
        'After the first weeks, some lessons and words come round a second time.',
        'Videos can be removed by their owners or blocked in your country.'])),
      card('Where the content comes from', rows([
        ['Lessons', 'The explanations, examples, exercises, summaries and model answers were written for this project with the help of AI.'],
        ['Pictures', 'Generated for this project.'],
        ['VOA Learning English', 'News recordings and texts, public domain. ', link('https://learningenglish.voanews.com/', 'learningenglish.voanews.com')],
        ['Project Gutenberg', 'Reading passages from classic books that are in the public domain in the USA. ', link('https://www.gutenberg.org/', 'gutenberg.org')],
        ['LibriVox', 'Audiobook recordings by volunteers, public domain, hosted by the Internet Archive. ', link('https://librivox.org/', 'librivox.org')],
        ['YouTube', 'Talks and film clips are not copied. They play in YouTube’s own player from the channels that published them, and belong to their owners. A few short lines are quoted for study.']])),
      card('Services and software', rows([
        ['LanguageTool', 'Grammar checks. ', link('https://languagetool.org/', 'languagetool.org')],
        ['Free Dictionary API', 'Meanings of words that are not in the course, from Wiktionary (CC BY-SA). ', link('https://dictionaryapi.dev/', 'dictionaryapi.dev')],
        ['Google Gemini', 'Optional feedback, with your own key. ', link('https://aistudio.google.com/apikey', 'aistudio.google.com')],
        ['JSZip', 'Opens EPUB books. © Stuart Knightley and others, used under the ', link('vendor/JSZIP-LICENSE.txt', 'MIT licence'), '.'],
        ['Noto Nastaliq Urdu', 'The Urdu typeface. © The Noto Project Authors, ', link('fonts/OFL.txt', 'SIL Open Font Licence 1.1'), '.']]),
      h('p', { class: 'muted' }, 'Fluent 180 is not connected with or approved by any of these organisations, or by IELTS.')));
  },
};
