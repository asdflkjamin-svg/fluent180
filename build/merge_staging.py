"""Merge finished staging files into the live data, then rebuild days. usage: py build/merge_staging.py NAME [NAME ...]   (staging file names without .json; ONLY the named, finished files are merged)
data/staging/<kind>-N.json (listening, scenes, readings, writing, grammar, culture, pron, social) are appended to data/<kind>.json;
data/staging/more-N.json (new words, ids mw-...) become numbered common-/advanced- decks with numeric ids and picture paths."""
import glob, json, os, re, subprocess, sys
os.chdir(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
L = lambda p: json.load(open(p, encoding='utf-8'))
W = lambda p, x: json.dump(x, open(p, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
for f in ['data/staging/%s.json' % a for a in sys.argv[1:]]:
    name = os.path.basename(f)[:-5]
    if name.startswith('merged-'): continue
    kind = name.rsplit('-', 1)[0]
    if name.startswith('lifex-'):                     # extra entries for an existing daily-life deck
        main = 'data/words/life-%s.json' % name[6:]; a = L(main); have = {w['id'] for w in a} | {str(w['word']).lower() for w in a}
        ws = [w for w in L(f) if w['id'] not in have and str(w['word']).lower() not in have]
        for w in ws:
            w['imgs'] = ['img/w/%s_%d.jpg' % (w['id'], k) if s.get('photo') else None for k, s in enumerate(w['senses'])]
        W(main, a + ws); print(name, '+', len(ws))
    elif name.startswith('life-'):                      # one daily-life topic deck: gets picture paths and goes live as it is
        ws = L(f)
        for w in ws:
            w['imgs'] = ['img/w/%s_%d.jpg' % (w['id'], k) if s.get('photo') else None for k, s in enumerate(w['senses'])]
        W('data/words/%s.json' % name, ws); print(name, len(ws))
    elif kind in ('listening', 'scenes', 'readings', 'writing', 'grammar', 'culture', 'pron', 'social'):
        main = 'data/%s.json' % kind; a = L(main); ids = {x['id'] for x in a}; b = [x for x in L(f) if x['id'] not in ids]
        used = {x.get('day') for x in a if x.get('day')}
        for x in b:                                   # a pinned day already taken -> let the day builder place it
            if x.get('day') in used: x.pop('day')
        W(main, a + b); print(kind, len(a), '+', len(b))
    elif kind == 'more':
        decks = {os.path.basename(p)[:-5]: L(p) for p in glob.glob('data/words/*.json')}
        have = {str(w['word']).lower() for ws in decks.values() for w in ws}
        nid = max([w['id'] for ws in decks.values() for w in ws if isinstance(w['id'], int)] + [5000]) + 1
        new = [w for w in L(f) if str(w['word']).lower() not in have]
        for g, ws in (('common', [w for w in new if w.get('level') == 'B2']), ('advanced', [w for w in new if w.get('level') != 'B2'])):
            n = max([int(d.rsplit('-', 1)[1]) for d in decks if re.fullmatch(g + r'-\d+', d)] + [0])
            for i in range(0, len(ws), 55):
                part = ws[i:i + 55]; n += 1
                for w in part:
                    w['id'] = nid; nid += 1
                    w['imgs'] = ['img/w/%d_%d.jpg' % (w['id'], k) if s.get('photo') else None for k, s in enumerate(w['senses'])]
                W('data/words/%s-%d.json' % (g, n), part); print('%s-%d' % (g, n), len(part))
    else:
        print('skipped', name); continue
    os.replace(f, 'data/staging/merged-' + name + '.json')
print(subprocess.run([sys.executable, 'build/make_days.py'], capture_output=True, text=True).stdout.strip().splitlines()[-1])
bad = 0
for f in sorted(glob.glob('data/*.json') + glob.glob('data/words/*.json')):
    out = subprocess.run([sys.executable, 'build/validate.py', f], capture_output=True, text=True, encoding='utf-8').stdout.strip().splitlines()
    if out and not out[-1].startswith('ok'): bad += 1; print(out[-1])
print('files failing validation:', bad)
