"""Tiny helper for scenes3_build.py: turns compact text into scene records (SPEC 4.5)."""


def scene(n, work, kind, title, accent, yt, channel, context, lines, vocab, grammar, culture, questions, say, start=0, end=0):
    """`lines`: one per row, five fields split by |. `vocab`: rows of word | meaning | Urdu. `questions`: one per row."""
    def rows(text, size):
        out = [[f.strip() for f in r.split("|")] for r in text.strip().splitlines()]
        assert all(len(r) == size and all(r) for r in out), (n, [r for r in out if len(r) != size or not all(r)])
        return out
    return {
        "id": f"sc-{n:03d}", "work": work, "kind": kind, "title": title, "accent": accent,
        "media": {"type": "youtube", "yt": yt, "start": start, "end": end, "channel": channel} if yt else {"type": "none"},
        "context": context,
        "lines": [dict(zip(("who", "line", "means", "implies", "note"), r)) for r in rows(lines, 5)],
        "vocab": [dict(zip(("w", "meaning", "ur"), r)) for r in rows(vocab, 3)],
        "grammar": grammar, "culture": culture,
        "questions": [r[0] for r in rows(questions, 1)], "say": say, "day": n,
    }
