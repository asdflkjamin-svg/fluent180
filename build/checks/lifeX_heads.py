import json,glob,os,sys
fs=sorted(glob.glob('data/words/life-*.json'))
a,b=int(sys.argv[1]),int(sys.argv[2])
for f in fs[a:b]:
  d=json.load(open(f,encoding='utf-8'))
  print(os.path.basename(f)[5:-5]+': '+', '.join(e['word'] for e in d if e['senses'][0]['pos']!='phrase'))
