"""Compare follow-ups with and without an earlier rejection."""
from .extraction import extract


def variants(run, q, h):
    yield run(4, "all")
    for i in reversed(range(len(h))):
        parsed = extract(h[i][0])
        if parsed.topics:
            alt = [t.copy() for t in h]
            alt[i][0] = parsed.intended
            for name, hist in [("explicit", h), ("implicit", alt)]:
                yield run(4, name, q, hist, lag=len(h) - i, topics=parsed.topics)
            break
