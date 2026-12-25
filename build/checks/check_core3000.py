"""Checks data/core3000.json (common-word sweep).  Usage: python build/checks/check_core3000.py
Fails on: duplicates, words already in a deck, missing fields, non-Urdu `ur`, long notes, uneven bands.
Warns when an example does not seem to contain its word."""
import sys, json, re, glob, os
from collections import Counter
sys.stdout.reconfigure(encoding='utf8')
DATA = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'data')
NEED = ['w', 'pos', 'meaning', 'ur', 'ex']
POS = {'verb', 'noun', 'adjective', 'adverb', 'phrase', 'preposition', 'conjunction', 'exclamation', 'determiner', 'modal verb', 'pronoun'}
bad = 0


def err(*a):
    global bad
    bad += 1
    print('  FAIL', *a)


items = json.load(open(os.path.join(DATA, 'core3000.json'), encoding='utf8'))
decks = {}
for f in glob.glob(os.path.join(DATA, 'words', '*.json')):
    for x in json.load(open(f, encoding='utf8')):
        decks[x['word'].lower()] = os.path.basename(f)
if len(items) < 3000: err('only', len(items), 'items')
for w, n in Counter(x['w'].lower() for x in items).items():
    if n > 1: err(w, 'appears', n, 'times')
last = 1
for x in items:
    w = x.get('w', '?')
    for k in NEED:
        if not isinstance(x.get(k), str) or not x[k].strip(): err(w, 'empty', k)
    if set(x) - set(NEED) - {'band', 'note'}: err(w, 'unknown fields', set(x) - set(NEED) - {'band', 'note'})
    if x.get('pos') not in POS: err(w, 'pos', x.get('pos'))
    if w.lower() in decks: err(w, 'is already in', decks[w.lower()])
    if not re.search('[\u0600-\u06ff]', x.get('ur', '')) or re.search('[A-Za-z\u0900-\u097f\u064a\u0643]', x.get('ur', '')): err(w, 'ur is not clean Urdu:', x.get('ur'))
    if 'note' in x and (not x['note'].strip() or len(x['note'].split()) >= 15): err(w, 'note is empty or 15+ words')
    if x.get('band') not in range(1, 7) or x['band'] < last: err(w, 'band', x.get('band'))
    last = x.get('band', last)
    stems = [t.lower()[:3] for t in re.findall(r"[A-Za-z']+", w) if t.lower() not in {'be', 'someone', 'something', 'your', 'a', 'the'}]
    text = x.get('ex', '').lower()
    if '-v' in sys.argv and not all(s in text for s in stems): print('  look:', w, '|', x['ex'])
bands = Counter(x['band'] for x in items)
for b in range(1, 6):
    if bands[b] != 500: err('band', b, 'has', bands[b])
print(len(items), 'items; bands', dict(sorted(bands.items())), ';', sum('note' in x for x in items), 'notes;', sum(x['pos'] == 'phrase' for x in items), 'phrases;', bad, 'problems')
sys.exit(bool(bad))
