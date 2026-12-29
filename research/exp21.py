"""Adaptive history depth. Only screened development outcomes enter calibration."""

import re, time
from .sweep import *
from .transfer_dev import ROOT as DEV, development, clean, extract
from .preprocessing import content
from .common import benchmark

ROOT = Path("results/exp21/full")
FIX = ["alone", "top1", "top2"]


def features(y, s):
    p = extract(y["question"])
    h = turns(y["history"])
    words = content(p.intended)
    reject = content(p.rejected) - words
    best = select(h, s, 2)
    return dict(
        completeness=-min(len(words) / 6, 1),
        similarity=float(np.mean(np.tanh(np.sort(s)[-2:] / 6))),
        overlap=-sum(bool(content(t) & reject) for t in best) / len(best),
        dependency=int(
            bool(
                re.search(
                    r"\b(it|that|he|she|his|her|they|those|them|there|this|its|same|also|these)\b|^(and|what about|how about)\b",
                    p.intended,
                    re.I,
                )
            )
        ),
    )


def policy(f, limits, omit=None):
    score = sum(v for k, v in f.items() if k != omit)
    return FIX[sum(score >= t for t in limits)]


def run():
    xs = {x["id"]: x for x in development()}
    scores = read(DEV / "turn_scores.json")
    freeze(ROOT, [__file__, "research/transfer_dev.py", DEV / "turn_scores.json"])
    vals = []
    for src in C["sources"]:
        plans = {
            k: queries(clean(x), scores[k]) for k, x in xs.items() if x["source"] == src
        }
        path = ROOT / "development"
        start = time.perf_counter()
        fresh = not (path / src / "bm25.npy").exists()
        search(path, src, {k: {"top1": p["top1"]} for k, p in plans.items()})
        if fresh:
            save(
                path / src / "time.json",
                dict(seconds=time.perf_counter() - start, n=len(plans)),
            )
        ids = [x["doc_id"] for x in corpus(src)]
        one = {(m, k): g for m, k, g in rankings(path, src)}
        for m, k, g in rankings(DEV, src):
            g.update(one[m, k])
            f = features(clean(xs[k]), scores[k])
            vals.append(
                (
                    f,
                    {
                        v: evaluate(a, ids, xs[k])["success"]
                        for v, a in g.items()
                        if v in FIX
                    },
                )
            )
    grid = []
    for a in np.arange(-2, 0.5, 0.25):
        for b in np.arange(a + 0.25, 1.51, 0.25):
            choices = [policy(f, [a, b]) for f, g in vals]
            if set(choices) == set(FIX):
                grid.append(
                    dict(
                        limits=[a, b],
                        hits=sum(g[v] for (_, g), v in zip(vals, choices)),
                        cost=sum(FIX.index(v) for v in choices),
                    )
                )
    best = max(grid, key=lambda r: (r["hits"], -r["cost"]))
    print(best, flush=True)
    guard(ROOT / "frozen", dict(best=best, grid=grid, n=len(vals)))
    save(ROOT / "development/done.json", dict(n=len(xs)))


if __name__ == "__main__":
    run()
