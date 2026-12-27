"""Explicit rejection, deletion and length-matched control."""
from .extraction import neutral


def variants(run, q, p):
    yield run(1, "explicit")
    yield run(1, "implicit", p.intended)
    u = neutral(q, p)
    if u:
        yield run(1, "neutral", u)
