"""Dispatch per-question runs. Experiment 6 shares completed rankings."""
from . import exp01, exp02, exp03, exp04, exp05, exp07, exp08
from .preprocessing import context, extract


def variants(x, experiments, engine, weight):
    q, h = x["question"], x["history"]
    tier = x["tier"]
    p = extract(q)

    def run(e, name, u=q, hist=h, **extra):
        idx, s = engine.search(context(u, hist))
        return e, name, u, hist, idx, s, extra, engine.last_ms

    if tier == "Correction" and p.topics:
        if 1 in experiments:
            yield from exp01.variants(run, q, p)
        if 2 in experiments:
            yield from exp02.variants(run, q, p)
        if 3 in experiments:
            yield from exp03.variants(run, q, h, p)
    if 4 in experiments and tier == "Follow-up":
        yield from exp04.variants(run, q, h)
    if 5 in experiments:
        yield from exp05.variants(run, tier)
    if 7 in experiments and tier == "Correction":
        yield from exp07.variants(run, engine, q, h, p, weight)
    if 8 in experiments and tier.startswith("Return"):
        yield from exp08.variants(engine, q, h, weight)
