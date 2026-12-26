import json,re,sys
from pathlib import Path
R=Path(__file__).resolve().parents[2]
C=R/"build/checks"
J="""nervous flyer;altitude;bellboy;house special;walk in;kick scooter;horse-drawn;unicycle;tandem;quad bike;mudguard;bodywork;demister;alternator;say grace;heavenly;clubcard;trolley token;petrol points;household goods;static;line rental;top-up card;ache all over;sweats;private healthcare;flexitime;cufflinks;brooch;hostage;hexagon;marsh;canyon;change money;try before you buy;half board;welcome;dog barking;come home;go to work;have breakfast;window shop;airmail;chat up;crown;action point;strengths;panel;small world;asylum;biometric;raft;gas bottle;cagoule;windbreak;hemisphere;equator;kingdom;delivery slot;valet parking;clutch control;eyesight test;book a test;passport wallet;laundry bag;rice cake;coaster;pawnshop;dust mask;barrel;flash sale;villa;screen door;caravan park;cold snap;woodlouse;skip hire;cash job;scarecrow;merger;shareholder;show home;foetus;blab;exaggeration;committee;tripod;firewall;aerial;slapstick;receiver;switchboard;crossed line;directory;provoke;autopsy;packing;stretch marks;kick;parking;notice period;law;tax;police;bank;status;sums;smell;time;hear;stare;key;attendant;shop;flood warning;casualty;gun;bomb;spoon;fork;door;certain;issue;strongly;soul;poor""".split(";")
J={x.strip() for x in J}
KEEP={"kitchen":["spoon","fork"],"rooms-furniture":["door"],"house-parts":[],"doors-locks":["door","key"],"emergencies":["police"],"senses":["hear","smell","stare"],"city-places":["shop","bank"],"shopping":["shop"],"money-bank":["bank"],"gym":[],"car-outside":["door"],"law-crime":["police"],"mealtimes":["spoon","fork"]}
gaps=[]
for f in ("lifeN_gaps.txt","lifeN_gaps2.txt"):
    for l in (C/f).read_text(encoding="utf-8").splitlines():
        m=re.match(r"- \*\*(.+?)\*\*.*?: (.*)$",l)
        if not m: continue
        w=[x for x in m[2].split(", ") if x not in J or x in KEEP.get(m[1],[])]
        gaps.append((m[1],w[:15]))
topics=json.loads((R/"build/life_topics.json").read_text(encoding="utf-8"))
order=[(b,s,t) for b,v in topics.items() for s,t in v]
g=dict(gaps)
print("missing from audit:",[s for _,s,_ in order if s not in g],"unknown:",[s for s in g if s not in {x[1] for x in order}])
O=[("parents-school","School from the parent's side","parents' evening|head teacher's letter|school report|PE kit|packed lunch box|permission slip|catch up at school|settle in at school"),
("caring-disability","Disability, older relatives and care","carer's allowance|hearing aid|walking frame|step-free access|guide dog|dementia|sign language|respite care"),
("public-services","Benefits, the council and public services","job centre|universal credit|claim benefits|disability benefit|housing list|caseworker|means-tested|sign on"),
("honesty-promises","Truth, lies, trust and promises","lie|white lie|truth|make up an excuse|keep your word|break your word|cover up|come clean"),
("past-regrets","The past: used to, back then and regrets","used to|back in the day|if only|in hindsight|old-fashioned|childhood memories|the good old days|times have changed"),
("change-trends","Change: getting better, getting worse","gradually|deteriorate|turn into|go downhill|on the rise|level off|for the better|sudden"),
("smoking-habits","Smoking, addiction and breaking habits","smoker|vape|chain-smoke|cigarette end|quit|cold turkey|relapse|passive smoking"),
("sewing-crafts","Sewing, knitting and making things","sewing machine|thread|knitting needles|crochet|embroidery|pattern|stitch|glue gun"),
("stage-dance","Theatre, dance and performing","rehearsal|dance|costume|stage fright|choreography|understudy|curtain call|perform"),
("war-history","War, peace and history","war|army|soldier|peace|invade|troops|empire|independence movement"),
("equality-identity","Equality, race, gender and discrimination","inclusive|treat differently|equal opportunities|minority|stand up to|gender|diversity|mixed-race"),
("timing","Timing: soon, ages ago, about to","ages ago|about to|in a minute|the other week|by the time|at the last minute|on and off|sooner or later")]
n=lambda s:re.sub(r"[^a-z0-9 ]","",s.lower().replace("-"," ")).strip()
have={}
for d in("words","staging"):
    for p in (R/"data"/d).glob("life-*.json"):
        for w in json.loads(p.read_text(encoding="utf-8")): have.setdefault(n(w["word"]),set()).add(p.stem[5:])
for s,_,w in O:
    for x in w.split("|"):
        if n(x) in have: print("O dup",s,x,have[n(x)])
if "--write" in sys.argv:
    exec((C/"lifeN_mdtext.py").read_text(encoding="utf-8"))
