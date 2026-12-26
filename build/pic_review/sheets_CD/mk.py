import json,os,sys
from PIL import Image,ImageDraw,ImageFont
D="build/pic_review/sheets_CD/"
F=ImageFont.truetype("arial.ttf",20)
for s in sys.argv[1:]:
    L=[];miss=[]
    for x in json.load(open(f"data/words/life-{s}.json",encoding='utf8')):
        for k,i in enumerate(x.get('imgs') or []):
            if not i: continue
            n=int(i.rsplit('_',1)[1][:-4]); se=x['senses'][n]
            if os.path.exists(i): L.append((i,x['word'],se['gloss'],se.get('photo')))
            else: miss.append(i)
    json.dump({"L":L,"missing":miss},open(D+s+".json","w",encoding='utf8'),ensure_ascii=False)
    print("##",s,len(L),"missing",len(miss))
    for a in range(0,len(L),12):
        im=Image.new("RGB",(1280,1072),"white");d=ImageDraw.Draw(im)
        for j,l in enumerate(L[a:a+12]):
            X,Y=j%4*320,j//4*268+ (j//4)*89*0
            t=Image.open(l[0]).convert("RGB");t.thumbnail((318,240));im.paste(t,(X,Y))
            d.text((X+140,Y+242),str(a+j+1),fill="black",font=F)
        im=im.crop((0,0,1280,804));im.save(f"{D}{s}_{a//12+1}.jpg",quality=88)
    for j,l in enumerate(L): print(f"{j+1} {l[0][9:-4]} | {l[1]} | {l[2]} | {l[3]}")
