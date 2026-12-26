import json,glob,os,sys
q=[x.strip().lower() for x in sys.argv[1].split(',')]
for f in sorted(glob.glob('data/words/life-*.json')):
  for e in json.load(open(f,encoding='utf-8')):
    if e['word'].lower() in q: print('HEAD',e['word'],'|',os.path.basename(f)[5:-5],'|',[s['gloss'] for s in e['senses']])
    for s in e.get('syn',[]):
      if s['w'].lower() in q: print('syn',s['w'],'<-',e['word'],os.path.basename(f)[5:-5])
