"""Independent final check of data/staging/more-3.json and more-4.json."""
import json, glob, os, re, collections, random
R = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
def load(p):
    d = json.load(open(p, encoding='utf-8'))
    if isinstance(d, dict):
        d = d.get('words') or d.get('entries') or d.get('items') or next(v for v in d.values() if isinstance(v, list))
    return d
mine = [e for n in (3, 4) for e in load(f'{R}/data/staging/more-{n}.json')]
hw = lambda e: (e.get('word') or e.get('w') or e.get('en') or '').lower() if isinstance(e, dict) else str(e).lower()
print('ids ok', [e['id'] for e in mine] == [f'mw-{i:04d}' for i in range(501, 1001)])
c = collections.Counter(map(hw, mine)); print('internal dups', [w for w, n in c.items() if n > 1])
files = glob.glob(f'{R}/data/words/*.json') + [f'{R}/data/core3000.json'] + [p for p in glob.glob(f'{R}/data/staging/*more*.json') if not re.search(r'more-[34]\.json$', p)]
for p in files:
    try: other = set(map(hw, load(p)))
    except Exception as x: print('unread', p, x); continue
    hit = sorted(set(c) & other)
    if hit or not other - {''}: print(os.path.basename(p), len(other), 'overlap', hit)
print('files compared', len(files))
print('keys', collections.Counter(k for e in mine for k in e))
random.seed(4)
for e in random.sample(mine, 3): print(json.dumps(e, ensure_ascii=False, indent=1))
