import json,sys,re,os
# stdin: "@slug" then "n prompt" (redo) / "n -" (drop); everything else keep
V={};c=None
for l in sys.stdin.read().splitlines():
    l=l.strip()
    if not l: continue
    if l[0]=='@': c=l[1:];V[c]={};continue
    n,p=l.split(' ',1);assert int(n) not in V[c],(c,n);V[c][int(n)]=p
D="D:/e ap/fluent180/"
for s,v in V.items():
    j=json.load(open(f"{D}build/pic_review/sheets_CD/{s}.json",encoding='utf8'));o={}
    assert max(v,default=0)<=len(j["L"])
    for i,l in enumerate(j["L"],1):
        p=v.get(i)
        o[l[0]]={"v":"keep"} if p is None else {"v":"drop"} if p=='-' else {"v":"redo","prompt":p}
        if p and p!='-' and not 10<=len(p.split())<=22: print("LEN",s,i,len(p.split()),p)
    o["missing"]=j["missing"]
    json.dump(o,open(f"{D}build/pic_review/{s}.json","w",encoding='utf8'),indent=1,ensure_ascii=False)
    c=[x["v"] for k,x in o.items() if k!="missing"];print(s,{k:c.count(k) for k in("keep","redo","drop")},"missing",len(j["missing"]))
