"""Lists queue.json words that are in no deck and not in core3000 -> <out.txt>.   py build/checks/more_pool.py <out.txt>"""
import json, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]


def existing():
    have = set()
    for p in (ROOT / "data" / "words").glob("*.json"):
        have |= {w["word"].lower().strip() for w in json.loads(p.read_text(encoding="utf-8"))}
    core = json.loads((ROOT / "data" / "core3000.json").read_text(encoding="utf-8"))
    return have | {(x if isinstance(x, str) else x["w"]).lower().strip() for x in core}


def pool():
    return [w["word"].strip() for w in json.loads((ROOT.parent / "fluent-speak/data/queue.json").read_text(encoding="utf-8"))]


if __name__ == "__main__":
    have = existing()
    left = sorted({w.lower() for w in pool()} - have)
    Path(sys.argv[1]).write_text("\n".join(left), encoding="utf-8")
    print(len(have), len(left), sum(" " in w for w in left))
