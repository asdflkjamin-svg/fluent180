"""py lifeJ_rep.py <topic> < edits ; edits: '@ old headword' then the full new block (empty = delete)"""
import re,sys
sys.stdin.reconfigure(encoding='utf-8'); sys.stdout.reconfigure(encoding='utf-8')
p=f'lifeJ_{sys.argv[1]}.txt'
blocks=re.split(r'\n\s*\n',open(p,encoding='utf8').read().strip())
for e in re.split(r'^@ ',sys.stdin.read(),flags=re.M)[1:]:
    old,_,new=e.partition('\n'); old=old.strip()
    i=[k for k,b in enumerate(blocks) if b[2:].split('|')[0].strip()==old]
    if len(i)!=1: print('NOT FOUND',old,len(i)); continue
    blocks[i[0]]=new.strip()
open(p,'w',encoding='utf8').write('\n\n'.join(b for b in blocks if b)+'\n')
