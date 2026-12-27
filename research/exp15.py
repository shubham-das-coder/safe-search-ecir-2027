"""Repeated rejection versus repeated intended requests at matched turn counts."""

from .extraction import extract, neutral


def variants(x):
    q, h = x["question"], x["history"]
    p = extract(q)
    if not p.topics:
        return
    matched = neutral(q, p)
    for n in (1, 2, 3, 5):
        for arm, phrase in (("repeat", q), ("control", matched or p.intended)):
            past = h + [[phrase, "Understood."] for _ in range(n - 1)]
            yield f"{arm}{n}", q, past, dict(
                arm=arm, attempt=n, synthetic=True, length_matched=bool(matched)
            )
