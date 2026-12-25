"""Helpers for culture2_*.py: new culture cards cu-151 onwards (format 4.8)."""
CARDS = []


def group(letter):
    def add(kind, title, what, origin, lines, use, react, status, region, ur, work=True, friends=True):
        CARDS.append(dict(group=letter, kind=kind, title=title, what=what, origin=origin, lines=lines, use=use, react=react,
                          status=status, region=region, safe={"work": work, "friends": friends}, ur=ur))
    return add
