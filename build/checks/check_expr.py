"""Checks slang.json, abbr.json, notorious.json against SPEC 4.1.  Usage: python build/checks/check_expr.py [files]"""
import sys, json, re, os
from collections import Counter
sys.stdout.reconfigure(encoding='utf8')
BASE = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'data', 'words')
RULES = {'slang': ('sl-', 220), 'abbr': ('ab-', 120), 'notorious': ('no-', 110)}
NEED = ['id', 'word', 'ipa', 'say', 'level', 'register', 'tone', 'senses', 'implied', 'trap', 'ask', 'syn', 'safe', 'status', 'who', 'origin']
REG = {'neutral', 'formal', 'informal', 'slang', 'vulgar', 'offensive', 'literary', 'technical'}
URDU = re.compile(r'[\u0600-\u06FF]')
bad = 0
def err(*a):
    global bad
    bad += 1
    print('  FAIL', *a)
files = sys.argv[1:] or [os.path.join(BASE, d + '.json') for d in RULES]
seen_words = {}
for f in files:
    deck = os.path.splitext(os.path.basename(f))[0]
    pre, least = RULES[deck]
    data = json.load(open(f, encoding='utf8'))
    print(deck, len(data), 'items', sum(len(i['senses']) for i in data), 'senses', dict(Counter(i.get('status') for i in data)))
    if len(data) < least: err('only', len(data), 'items, need', least)
    for k, n in Counter(i['id'] for i in data).items():
        if n > 1: err('duplicate id', k)
    for i in data:
        d = i.get('id', '?')
        if not re.fullmatch(pre + r'[a-z0-9-]+', d): err(d, 'bad id')
        if i['word'].lower() in seen_words: err(d, 'word also in', seen_words[i['word'].lower()])
        seen_words[i['word'].lower()] = d
        for k in NEED:
            if not i.get(k): err(d, 'missing', k)
        if i.get('register') not in REG: err(d, 'register', i.get('register'))
        if i.get('tone') not in {'positive', 'negative', 'neutral', 'mixed'}: err(d, 'tone')
        if i.get('status') not in {'current', 'fading', 'dated'}: err(d, 'status')
        if set(i.get('safe', {})) != {'exam', 'work', 'friends'}: err(d, 'safe')
        exs = [s.get('ex') for s in i['senses']]
        if len(set(exs)) != len(exs): err(d, 'two senses share an example')
        for s in i['senses']:
            for k in ('pos', 'kind', 'gloss', 'def', 'ur', 'ex'):
                if not s.get(k): err(d, 'sense missing', k)
            if s.get('kind') not in {'literal', 'figurative'}: err(d, 'kind')
            if not URDU.search(s.get('ur', '')): err(d, 'ur is not Urdu script')
            if re.search(r'[\u0900-\u097F\u4e00-\u9fff\u0400-\u04FF]', s.get('ur', '')): err(d, 'foreign script in ur')
        for s in i.get('syn', []):
            if not s.get('w') or not s.get('diff'): err(d, 'syn')
        if deck == 'notorious':
            if i.get('strength') not in range(1, 6): err(d, 'strength')
            for k in ('instead', 'offends', 'uk_us', 'heard'):
                if not i.get(k): err(d, 'missing', k)
            if i.get('recognise_only') and any(i['safe'].values()): err(d, 'recognise_only must be unsafe everywhere')
print('OK' if not bad else f'{bad} problems')
sys.exit(bool(bad))
