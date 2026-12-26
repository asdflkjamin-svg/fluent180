"""Apply picture-review verdicts (build/pic_review/<slug>.json): drop -> no picture; redo -> the sense gets the reviewer's
description and its picture is deleted, so gen_pictures.py makes a new one. Applied files are renamed applied-<slug>.json.
usage: py build/pic_apply.py"""
import glob, json, os
os.chdir(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
redone = open('build/pic_review/redone.txt', 'a', encoding='utf-8')
tot = {'keep': 0, 'redo': 0, 'drop': 0}
for f in sorted(glob.glob('build/pic_review/*.json')):
    slug = os.path.basename(f)[:-5]
    if slug.startswith('applied-'): continue
    deck = 'data/words/life-%s.json' % slug
    if not os.path.exists(deck): continue
    v = json.load(open(f, encoding='utf-8')); ws = json.load(open(deck, encoding='utf-8'))
    for w in ws:
        for k, p in enumerate(w.get('imgs') or []):
            r = v.get(p) if p else None
            if not isinstance(r, dict): continue
            tot[r['v']] = tot.get(r['v'], 0) + 1
            if r['v'] == 'drop':
                w['imgs'][k] = None
                if os.path.exists(p): os.remove(p)
            elif r['v'] == 'redo' and r.get('prompt'):
                w['senses'][k]['photo'] = r['prompt']
                if os.path.exists(p): os.remove(p)
                redone.write(p + '\n')
    json.dump(ws, open(deck, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
    os.replace(f, 'build/pic_review/applied-%s.json' % slug)
print(tot)
