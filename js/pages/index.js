// The one list of pages. To add a page: add a line here and a file next to this one.
// nav: 'main' = bottom bar and rail, 'practice' = Practice page and rail, 'side' = rail and header, false = no link.
export const PAGES = [
  { route: 'today', title: 'Today', icon: 'today', nav: 'main' },
  { route: 'review', title: 'Review', icon: 'review', nav: 'main' },
  { route: 'vocab', title: 'Vocab', icon: 'vocab', nav: 'main' },
  { route: 'word', title: 'Word', icon: 'vocab', nav: false, file: 'vocab.js' },
  { route: 'grammar', title: 'Grammar', icon: 'grammar', nav: 'practice', desc: 'Rules, what they imply, and drills' },
  { route: 'listening', title: 'Listening', icon: 'listening', nav: 'practice', desc: 'Real accents, dictation and shadowing' },
  { route: 'scenes', title: 'Scenes', icon: 'scenes', nav: 'practice', desc: 'Films, series and books, line by line' },
  { route: 'speaking', title: 'Speaking', icon: 'speaking', nav: 'practice', desc: 'Sounds, role-plays and IELTS talks' },
  { route: 'reading', title: 'Reading', icon: 'reading', nav: 'practice', desc: 'Passages with tap-to-explain words' },
  { route: 'library', title: 'My library', icon: 'library', nav: 'practice', desc: 'Your own books and subtitles' },
  { route: 'writing', title: 'Writing', icon: 'writing', nav: 'practice', desc: 'Write, check, rewrite, compare' },
  { route: 'culture', title: 'Culture', icon: 'culture', nav: 'practice', desc: 'References, slang and social scripts' },
  { route: 'tests', title: 'Tests', icon: 'tests', nav: 'practice', desc: 'Weekly and level tests' },
  { route: 'progress', title: 'Progress', icon: 'progress', nav: 'main' },
  { route: 'settings', title: 'Settings', icon: 'settings', nav: 'side' },
  { route: 'about', title: 'About', icon: 'idea', nav: false },
];
