"""Turns the compact text sources for grammar, phrasal verbs and idioms into data files (adds or replaces by id) and checks them.

    py build/checks/text_to_data.py grammar-add|grammar-new|phrasal|idioms <source.txt> [more]
    py build/checks/text_to_data.py check          quality checks beyond build/validate.py
"""
import json
import re
import sys
from collections import Counter
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "data"

# Sounds of verbs and particles: word -> (IPA, respelling). British, linking r not shown.
VERBS = {}
PARTS = {}


def table(text, into):
    for row in text.strip().splitlines():
        for cell in row.split(","):
            w, ipa, say = cell.split()
            into[w] = (ipa, say)


table("""
act ækt akt,add æd ad,ask ɑːsk ahsk,back bæk bak,bear beə bair,blow bləʊ bloh,break breɪk brayk,bring brɪŋ bring,brush brʌʃ brush,build bɪld bild
bump bʌmp bump,burn bɜːn burn,call kɔːl kawl,calm kɑːm kahm,care keə kair,carry ˈkæri KA-ree,catch kætʃ katch,check tʃek chek,cheer tʃɪə cheer,chip tʃɪp chip
clean kliːn kleen,clear klɪə kleer,close kləʊz klohz,come kʌm kum,count kaʊnt kownt,cross krɒs kros,crack kræk krak,cut kʌt kut,deal diːl deel,die daɪ dy
do duː doo,drag dræɡ drag,draw drɔː draw,dress dres dres,drift drɪft drift,drop drɒp drop,eat iːt eet,end end end,face feɪs fayss,fall fɔːl fawl
figure ˈfɪɡə FIG-uh,fill fɪl fil,find faɪnd fynd,fit fɪt fit,follow ˈfɒləʊ FOL-oh,get ɡet get,give ɡɪv giv,go ɡəʊ goh,grow ɡrəʊ groh,hand hænd hand,hang hæŋ hang
head hed hed,hold həʊld hohld,iron ˈaɪən EYE-un,join dʒɔɪn joyn,keep kiːp keep,kick kɪk kik,knock nɒk nok,lay leɪ lay,lead liːd leed,leave liːv leev,let let let
live lɪv liv,log lɒɡ log,look lʊk luuk,make meɪk mayk,meet miːt meet,miss mɪs mis,mix mɪks miks,move muːv moov,narrow ˈnærəʊ NA-roh,nod nɒd nod,open ˈəʊpən OH-pun
own əʊn ohn,pass pɑːs pahss,pay peɪ pay,phase feɪz fayz,pick pɪk pik,play pleɪ play,point pɔɪnt poynt,pop pɒp pop,pull pʊl puul,put pʊt puut,rely rɪˈlaɪ ri-LY
rule ruːl rool,run rʌn run,see siː see,sell sel sel,send send send,set set set,settle ˈsetl SET-ul,show ʃəʊ shoh,shut ʃʌt shut,sign saɪn syn,sink sɪŋk sink,sit sɪt sit
sleep sliːp sleep,slip slɪp slip,slow sləʊ sloh,sort sɔːt sawt,speak spiːk speek,speed spiːd speed,split splɪt split,stand stænd stand,start stɑːt staht,stay steɪ stay
step step step,stick stɪk stik,stress stres stres,sum sʌm sum,switch swɪtʃ switch,take teɪk tayk,talk tɔːk tawk,team tiːm teem,tell tel tel,think θɪŋk think
throw θrəʊ throh,tidy ˈtaɪdi TY-dee,tire ˈtaɪə TY-uh,top tɒp top,touch tʌtʃ tuch,track træk trak,try traɪ try,turn tɜːn turn,use juːz yooz,wake weɪk wayk,walk wɔːk wawk
warm wɔːm wawm,wash wɒʃ wosh,watch wɒtʃ wotch,wear weə wair,weigh weɪ way,wind waɪnd wynd,wipe waɪp wyp,work wɜːk wurk,wrap ræp rap,write raɪt ryt,zoom zuːm zoom
""", VERBS)
table("""
up ʌp up,down daʊn down,off ɒf off,on ɒn on,in ɪn in,out aʊt owt,over ˈəʊvə OH-vuh,away əˈweɪ uh-WAY,back bæk bak,across əˈkrɒs uh-KROS,after ˈɑːftə AHF-tuh
for fɔː for,with wɪð with,into ˈɪntuː IN-too,through θruː throo,around əˈraʊnd uh-ROWND,about əˈbaʊt uh-BOWT,along əˈlɒŋ uh-LONG,together təˈɡeðə tuh-GEDH-uh
apart əˈpɑːt uh-PAHT,behind bɪˈhaɪnd bi-HYND,ahead əˈhed uh-HED,forward ˈfɔːwəd FOR-wud,aside əˈsaɪd uh-SYD,by baɪ by,to tuː too,at æt at,of ɒv ov,without wɪˈðaʊt wi-DHOWT,round raʊnd rownd,from frɒm from
""", PARTS)
WEAK = {"for": ("fə", "fuh"), "to": ("tə", "tuh"), "of": ("əv", "uv"), "at": ("ət", "ut"), "from": ("frəm", "frum")}


def sounds(phrase, verb_stress):
    verb, *parts = phrase.split()
    vi, vs = VERBS[verb]
    if verb_stress:
        ipa, said = [vi if "ˈ" in vi else "ˈ" + vi], [vs if "-" in vs else vs.upper()]
    else:
        ipa, said = [vi.replace("ˈ", "ˌ") if "ˈ" in vi else "ˌ" + vi], [vs.lower()]
    for n, p in enumerate(parts):
        pi, ps = PARTS[p]
        if n == 0 and not verb_stress:
            ipa.append(pi if "ˈ" in pi else "ˈ" + pi)
            said.append(ps if "-" in ps else ps.upper())
        else:
            pi, ps = WEAK.get(p, (pi.replace("ˈ", ""), ps.lower()))
            ipa.append(pi)
            said.append(ps)
    return "/" + " ".join(ipa) + "/", " ".join(said)


def cells(text, n=None):
    out = [c.strip() for c in text.split("|")]
    if n and len(out) != n:
        raise SystemExit(f"expected {n} cells, got {len(out)}: {text}")
    return out


def items(text):
    return [c.strip() for c in text.split(";") if c.strip()]


def slug(prefix, word):
    return prefix + re.sub(r"[^a-z0-9]+", "-", re.sub(r"['’]", "", word.lower())).strip("-")


def blocks(path):
    """Blocks start with @; other lines are `key text`."""
    block = None
    for n, line in enumerate(Path(path).read_text(encoding="utf-8").splitlines(), 1):
        line = line.strip()
        if not line:
            continue
        if line[0] == "@":
            if block:
                yield block
            block = (line[1:], [])
        else:
            key, _, rest = line.partition(" ")
            if len(key) != 1 or not rest or block is None:
                raise SystemExit(f"{path}:{n}: cannot read {line!r}")
            block[1].append((key, rest.strip()))
    if block:
        yield block


NUMBERS = ["one", "two", "three", "four", "five", "six"]
ORDINALS = ["first", "second", "third", "fourth", "fifth", "sixth"]


def literal_first(senses, late):
    """Literal senses before figurative ones; mentions such as “sense two” in the other fields follow their sense."""
    order = sorted(range(len(senses)), key=lambda i: senses[i]["kind"] != "literal")
    new = {old: at for at, old in enumerate(order)}

    def follow(x):
        if isinstance(x, list):
            return [follow(v) for v in x]
        if isinstance(x, dict):
            return {k: follow(v) for k, v in x.items()}
        for before, words, after in ((r"(?<=ense )", NUMBERS, ""), ("", ORDINALS, r"(?= (?:sense|use|meaning)\b)")):
            x = re.sub(before + r"\b(" + "|".join(words) + r")\b" + after, lambda m: words[new.get(words.index(m[1]), words.index(m[1]))], x)
        return x
    return [senses[i] for i in order], follow(late)


def expression(deck, head, lines):
    if deck == "phrasal":
        w, level, register, tone = cells(head, 4)
        stress = w.startswith("*")
        w = w.lstrip("*")
        ipa, said = sounds(w, stress)
        item = {"id": slug("ph-", w), "word": w}
    else:
        w, ipa, said, level, register, tone, status, safe = cells(head, 8)
        ipa = f"/{ipa}/"
        item = {"id": slug("id-", w), "word": w}
    item |= {"ipa": ipa, "say": said, "level": level, "register": register, "tone": tone, "senses": []}
    late = {}
    one = {"i": "implied", "p": "pattern", "t": "trap", "k": "hook", "q": "ask", "n": "link", "w": "who", "r": "origin"}
    for key, text in lines:
        if key == "s":
            pos, kind, gloss, definition, ur, ex = cells(text, 6)
            pos = {"i": "phrasal verb (no object)", "t": "phrasal verb (with object)", "b": "phrasal verb (with or without object)"}.get(pos, pos)
            item["senses"].append({"pos": pos, "kind": {"L": "literal", "F": "figurative"}[kind], "gloss": gloss, "def": definition, "ur": ur, "ex": ex})
        elif key == "f":
            late["family"] = [dict(zip(("form", "pos", "ex"), cells(x, 3))) for x in items(text)]
        elif key == "y":
            late["syn"] = [dict(zip(("w", "diff"), cells(x, 2))) for x in items(text)]
        elif key in "co":
            late[{"c": "colls", "o": "opp"}[key]] = items(text)
        else:
            if one[key] in late:
                raise SystemExit(f"{w}: two `{key}` lines")
            late[one[key]] = text
    if deck == "phrasal":
        item["senses"], late = literal_first(item["senses"], late)
    for name in ("implied", "family", "colls", "pattern", "trap", "hook", "ask", "syn", "opp", "link"):
        item[name] = late.get(name, [] if name in ("family", "colls", "syn", "opp") else "")
    if deck == "idioms":
        item["safe"] = {"exam": "e" in safe, "work": "w" in safe, "friends": "f" in safe}
        item["status"] = {"c": "current", "f": "fading", "d": "dated"}[status]
        item |= {n: late[n] for n in ("who", "origin") if n in late}
    return item


def unit(head, lines, old=None):
    u = dict(old) if old else {}
    if old:
        level = cells(head, 2)[1]
        rows = {}
    else:
        ident, group, cat, level, title = cells(head, 5)
        rows = {"id": ident, "group": group, "cat": cat, "title": title}
    rows["level"] = level
    lists = {"R": "rule", "I": "implies", "E": "examples"}
    drills = []
    for key, text in lines:
        if key in lists:
            rows.setdefault(lists[key], []).append(text)
        elif key in "TU":
            rows[{"T": "trap", "U": "ur"}[key]] = text
        elif key == "D":
            kind, prompt, answers, why, *more = cells(text)
            d = {"type": kind, "prompt": prompt}
            if answers:
                d["answers"] = items(answers)
            if kind == "choose":
                d["options"] = items(more.pop(0))
            d |= {"why": why, "hint": more[0] if more else ""}
            drills.append(d)
        else:
            raise SystemExit(f"{head}: unknown key {key}")
    if old:
        clash = [k for k in rows if k in old and k not in ("level", "implies", "ur")]
        if clash:
            raise SystemExit(f"{head}: would overwrite {clash}")
        have = {d["prompt"] for d in old["drills"]}
        drills = old["drills"] + [d for d in drills if d["prompt"] not in have]
    u |= rows
    u["drills"] = drills
    order = ["id", "group", "cat", "level", "title", "rule", "implies", "examples", "trap", "ur", "drills"]
    return {k: u[k] for k in order if k in u} | {k: v for k, v in u.items() if k not in order}


def save(path, data):
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(data, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    tmp.replace(path)


def build(kind, sources):
    path = DATA / "grammar.json" if kind.startswith("grammar") else DATA / "words" / f"{kind}.json"
    data = json.loads(path.read_text(encoding="utf-8")) if path.exists() else []
    at = {x["id"]: i for i, x in enumerate(data)}
    fresh = {}
    for source in sources:
        for head, lines in blocks(source):
            if kind == "grammar-add":
                ident = cells(head)[0]
                new = unit(head, lines, data[at[ident]])
            elif kind == "grammar-new":
                new = unit(head, lines)
            else:
                new = expression(kind, head, lines)
            if new["id"] in fresh:
                print("written twice in the sources:", new["id"], "in", fresh[new["id"]], "and", source)
            fresh[new["id"]] = source
            if new["id"] in at:
                data[at[new["id"]]] = new
            else:
                at[new["id"]] = len(data)
                data.append(new)
    save(path, data)
    print(f"{path.name}: {len(data)} entries ({len(fresh)} written now)")


# ---------------------------------------------------------------- checks

STRAY = re.compile(r"[\u0900-\u097f\u4e00-\u9fff\u0400-\u04ff\ufffd]")


def strings(x):
    if isinstance(x, str):
        yield x
    elif isinstance(x, dict):
        for v in x.values():
            yield from strings(v)
    elif isinstance(x, list):
        for v in x:
            yield from strings(v)


def check():
    bad = []
    for deck in ("phrasal", "idioms"):
        path = DATA / "words" / f"{deck}.json"
        if not path.exists():
            continue
        data = json.loads(path.read_text(encoding="utf-8"))
        n = Counter(len(w["senses"]) for w in data)
        print(f"{deck}: {len(data)} items, {sum(k * v for k, v in n.items())} senses, by number of senses {dict(sorted(n.items()))}")
        if deck == "idioms":
            print("   status", dict(Counter(w["status"] for w in data)))
        for field in ("ex", "hook", "ask", "link", "trap"):
            for text, k in Counter(t for w in data for t in ([s["ex"] for s in w["senses"]] if field == "ex" else [w[field]]) if t).items():
                if k > 1:
                    bad.append(f"{deck}: the same `{field}` {k} times: {text}")
        for w in data:
            need = ["implied", "trap", "hook", "ask", "syn", "colls", "pattern"] + (["link"] if len(w["senses"]) > 1 and deck == "phrasal" else [])
            bad += [f"{w['id']}: empty `{k}`" for k in need if not w.get(k)]
            bad += [f"{w['id']}: stray script in {t!r}" for t in strings(w) if STRAY.search(t)]
            bad += [f"{w['id']}: Latin letters in Urdu {s['ur']!r}" for s in w["senses"] if re.search(r"[A-Za-z]", s["ur"])]
            if deck == "phrasal":
                particles = w["word"].split()[1:]
                for s in w["senses"]:
                    if any(not re.search(rf"\b{p}\b", s["ex"], re.I) for p in particles):
                        bad.append(f"{w['id']}: the example does not show it: {s['ex']}")
    for u in json.loads((DATA / "grammar.json").read_text(encoding="utf-8")):
        bad += [f"{u['id']}: stray script in {t!r}" for t in strings(u) if STRAY.search(t)]
        prompts = Counter(d["prompt"] for d in u["drills"])
        bad += [f"{u['id']}: drill twice: {p}" for p, k in prompts.items() if k > 1]
        if not 3 <= len(u.get("implies", [])) <= 5:
            bad.append(f"{u['id']}: needs 3 to 5 `implies`")
        for d in u["drills"]:
            if d["type"] == "gap" and "___" not in d["prompt"]:
                bad.append(f"{u['id']}: gap without ___: {d['prompt']}")
            if d["type"] == "choose" and not set(d["answers"]) <= set(d["options"]):
                bad.append(f"{u['id']}: answer not among the options: {d['prompt']}")
    print("\n".join(bad) or "no problems")
    return bool(bad)


if __name__ == "__main__":
    if sys.argv[1:] == ["check"]:
        sys.exit(check())
    if len(sys.argv) < 3 or sys.argv[1] not in ("grammar-add", "grammar-new", "phrasal", "idioms"):
        sys.exit(__doc__)
    build(sys.argv[1], sys.argv[2:])
