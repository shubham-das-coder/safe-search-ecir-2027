"""Evaluate history-aware exclusion and its baselines."""
import time

from .reranking import rerank


def variants(run, engine, q, h, p, weight):
    yield run(7, "removal_end", p.intended)
    tic = time.perf_counter()
    for name, idx, s, meta in rerank(engine, q, h, weight):
        yield 7, name, (
            p.intended if name not in ["original", "esens_rules"] else q
        ), h, idx, s, dict(**meta, rejected=p.topics), 1000 * (
            time.perf_counter() - tic
        )
