import sys,gutenberg_passages as gut
g=sys.argv[1]
for a in sys.argv[2:]:
    n,i,j=a.split(":"); ps=gut.paragraphs(g,n); t=0
    print('#####',n)
    for k in range(int(i),int(j)):
        t+=len(ps[k].split()); print(f"({k})[{t}] {ps[k]}")
