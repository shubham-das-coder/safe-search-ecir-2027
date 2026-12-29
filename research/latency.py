"""Serial CPU BM25 query timing including parsing, scoring and sorting."""

import time, random
import numpy as np
from .preprocessing import context, clean, content, turns
from .common import C, json, Path
from .exp17 import population, protected, extract, Search
from .exp16 import selective
from .paper_metrics import table, OUT


def execute(engine, y, w, method):
    q, h = y["question"], y["history"]
    if method == "full":
        return engine.search(context(q, h))[0]
    if method == "selective":
        return selective(engine, q, h, w, "selective")[0]
    p = extract(q)
    if method == "rewrite":
        return engine.search(p.intended)[0]
    terms = content(p.rejected) - content(p.intended)
    short = [pair for pair in h if not content(" ".join(pair)) & terms]
    idx, scores = engine.search(context(p.intended, short))
    if method == "cleaned_intent":
        return idx
    a = engine.local(p.intended, idx)
    b = [engine.local(t, idx) for t in p.topics]
    return idx[protected(scores, a, b, w)]


def run():
    rng = random.Random(42)
    pool = [clean(x) for split, x in population() if split == "test"]
    records = []
    for src in C["sources"]:
        engine = Search(src, "bm25")
        weight = json.loads(
            (Path("results/frozen/bm25") / (src + ".json")).read_text()
        )["weight"]
        methods = ["full", "rewrite", "selective", "cleaned_intent", "combined"]
        data = [y for y in pool if y["source"] == src]
        rng.shuffle(data)
        for i, y in enumerate(data):
            rng.shuffle(methods)
            for method in methods:
                engine.cached.cache_clear()
                start = time.perf_counter_ns()
                idx = execute(engine, y, weight, method)
                ms = (time.perf_counter_ns() - start) / 1e6
                assert len(idx) == 100
                if i >= 3:
                    records.append(dict(source=src, variant=method, ms=ms))
        engine.close()
        print("timed", src, flush=True)
    summary = []
    for src in [*C["sources"], "pooled"]:
        for method in sorted(methods):
            values = [
                r["ms"]
                for r in records
                if r["variant"] == method and src in ["pooled", r["source"]]
            ]
            summary.append(
                dict(
                    source=src,
                    variant=method,
                    n=len(values),
                    p50_ms=np.median(values),
                    p95_ms=np.percentile(values, 95),
                )
            )
    OUT.mkdir(parents=True, exist_ok=True)
    table(OUT / "latency_bm25.csv", summary)


if __name__ == "__main__":
    run()
