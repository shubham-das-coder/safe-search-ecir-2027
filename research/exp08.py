"""Compare persistent exclusion with topic reactivation."""
import time

from .preprocessing import context
from .reranking import react


def variants(engine, q, h, weight):
    tic = time.perf_counter()
    for name, idx, s, meta in react(engine, q, h, context(q, h), weight):
        yield 8, name, q, h, idx, s, meta, 1000 * (time.perf_counter() - tic)
