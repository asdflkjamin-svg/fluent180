import sys
def fix(f, pairs):
    s=open(f,encoding='utf-8').read()
    for a,b in pairs:
        if s.count(a)!=1: print(f, s.count(a), a[:70])
        s=s.replace(a,b)
    open(f,'w',encoding='utf-8').write(s)
