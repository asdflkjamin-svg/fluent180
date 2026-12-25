import sys,re,gutenberg_passages as gut
g=sys.argv[1]
for a in sys.argv[2:]:
    n,s=a.split("|",1)
    try: ps=gut.paragraphs(g,n)
    except Exception as e: print(n,'missing'); continue
    for i,p in enumerate(ps):
        m=re.search(s,p)
        if m: print(n,i,p[max(0,m.start()-80):m.end()+120])
