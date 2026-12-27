"""Separate lexical history overlap from history length."""

from .extraction import extract
from .preprocessing import content


def variants(x):
    q, h = x["question"], x["history"]
    p = extract(q)
    if not p.topics or not h:
        return
    terms = content(p.rejected) - content(p.intended)
    overlap = [bool(content(" ".join(t)) & terms) for t in h]
    cleaned = [t for t, hit in zip(h, overlap) if not hit]
    cases = {
        "full": h,
        "none": [],
        "user": [[u, ""] for u, a in h],
        "assistant": [["", a] for u, a in h],
        "cleaned": cleaned,
        "recent": h[-2:],
        "summary": [[p.intended, ""]],
    }
    # Remove the same number of words from nonmatching turns when possible.
    budget = sum(len(" ".join(t).split()) for t, hit in zip(h, overlap) if hit)
    remaining = budget
    control = []
    for turn, hit in zip(h, overlap):
        pair = []
        for line in turn:
            words = line.split()
            n = 0 if hit else min(remaining, len(words))
            remaining -= n
            pair.append(" ".join(words[n:]))
        if any(pair):
            control.append(pair)
    if not remaining:
        cases["matched"] = control
    for name, past in cases.items():
        yield name, q, past, dict(removed_words=budget, matched=not remaining)
