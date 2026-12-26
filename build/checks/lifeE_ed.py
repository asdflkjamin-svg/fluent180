def ed(t,pairs):
    p=f'lifeE_{t}.txt'; s=open(p,encoding='utf8').read()
    for a,b in pairs:
        assert s.count(a)==1,(t,a,s.count(a)); s=s.replace(a,b)
    open(p,'w',encoding='utf8',newline='\n').write(s)
