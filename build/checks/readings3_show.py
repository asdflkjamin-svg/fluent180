"""Show passages by word budget: py readings3_show.py <folder> <budget> "<ebook>|<start words>" ..."""
import sys
import gutenberg_passages as gut
folder, budget = sys.argv[1], int(sys.argv[2])
for a in sys.argv[3:]:
    n, s = a.split("|", 1)
    ps = gut.paragraphs(folder, n)
    hits = [i for i, p in enumerate(ps) if s in p]
    print(f"##### {n} {s!r} hits {hits[:6]}")
    if hits:
        t = 0
        for p in ps[hits[-1] if s.startswith("^") else hits[0]:]:
            t += len(p.split())
            print(f"[{t}] {p}")
            if t > budget:
                break
