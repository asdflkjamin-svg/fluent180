import json,sys,glob
sys.stdout.reconfigure(encoding='utf-8')
h={}
import os
for p in glob.glob('data/words/life-*.json')+glob.glob('data/staging/life-*.json')+glob.glob('build/checks/life[HIKLM]_work/**/life-*.json',recursive=True):
    for e in json.load(open(p,encoding='utf8')): h.setdefault(e['word'].lower(),set()).add((os.path.basename(p)[5:-5],e['senses'][0]['gloss']))
for w in sys.stdin.read().split(','):
    w=w.strip()
    if w.lower() in h: print(w,'->',sorted(h[w.lower()]))
