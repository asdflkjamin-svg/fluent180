"""py lifeX_drop.py FILE '@deck#word' ... or 'old=>new'"""
import sys,re
p=sys.argv[1];L=open(p,encoding='utf-8').read().split('\n')
for a in sys.argv[2:]:
    if '=>' in a:
        o,n=a.split('=>');s='\n'.join(L);assert s.count(o)==1,(a,s.count(o));L=s.replace(o,n).split('\n');continue
    d,w=a[1:].split('#');out=[];deck=None;skip=False;n=0
    for l in L:
        if l.startswith('@ '): deck=l[2:].strip();skip=False
        if l.startswith('# '): skip=(deck==d and l[2:].split('|')[0].strip()==w);n+=skip
        if not skip: out.append(l)
    assert n==1,a;L=out
open(p,'w',encoding='utf-8',newline='\n').write('\n'.join(L))
