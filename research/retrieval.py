from .indexing import *
import re
from functools import lru_cache


def norm(a):
    a = np.asarray(a, float)
    return (a - a.min()) / np.ptp(a) if np.ptp(a) > 0 else np.zeros_like(a)


def rank(a):
    return np.argsort(-np.asarray(a), kind="stable")


def top(a):
    k = min(len(a), C["depth"])
    cutoff = np.partition(a, len(a) - k)[len(a) - k]
    above = np.flatnonzero(a > cutoff)
    idx = np.r_[above, np.flatnonzero(a == cutoff)[: k - len(above)]]
    return idx[np.lexsort((idx, -a[idx]))]


def fuse(lists):
    scores = Counter()
    for ids in lists:
        for i, j in enumerate(ids, 1):
            scores[int(j)] += 1 / (C["rrf"] + i)
    idx = sorted(scores, key=lambda j: (-scores[j], j))[: C["depth"]]
    return np.array(idx), np.array([scores[i] for i in idx])


def local_rrf(a, b):
    return sum(np.where(s > 0, 1 / (C["rrf"] + rank(rank(s)) + 1), 0) for s in [a, b])


class Search:
    def __init__(self, src, m):
        self.m = m
        self.src = src
        self.ids = [x["doc_id"] for x in corpus(src)]
        self.lex = None
        self.enc = None
        if m in ["bm25", "hybrid"]:
            import bm25s

            self.lex = bm25s.BM25.load(
                str(directory(src, "bm25")), mmap=True, load_corpus=False
            )
        if m != "bm25":
            from .flat import Flat

            name = "e5" if m == "hybrid" else m
            self.enc = Encoder(name)
            self.index = Flat(directory(src, name), C["threads"])
            assert self.index.ntotal == len(self.ids)
        self.embedding = lru_cache(512)(lambda q: self.enc.encode([q])[0])
        self.cached = lru_cache(256)(self._timed)

    def _timed(self, q):
        start = time.perf_counter()
        result = self._search(q)
        return result, (time.perf_counter() - start) * 1000

    def search(self, q):
        result, self.last_ms = self.cached(q)
        return result

    def terms(self, q):
        return re.findall(r"(?u)\b\w\w+\b", " ".join(q.split()[-C["length"] :]).lower())

    def _search(self, q):
        if self.lex:
            a = self.lex.get_scores(self.terms(q))
            i = top(a)
            if not self.enc:
                return i, a[i]
        scores, idx = self.index.search(self.embedding(q)[None], C["depth"])
        if not self.lex:
            return idx[0], scores[0]
        return fuse([i, idx[0]])

    def local(self, q, idx):
        if self.lex:
            a = self.lex.get_scores(self.terms(q))[idx]
            if not self.enc:
                return a
        b = self.index.reconstruct_batch(
            np.asarray(idx, dtype="int64")
        ) @ self.embedding(q)
        return local_rrf(a, b) if self.lex else b

    def history(self, q, turns):
        if not turns:
            return np.zeros(1)
        if self.lex:
            import bm25s

            temp = bm25s.BM25(k1=C["k1"], b=C["b"])
            toks = lexical(turns)
            if not any(toks.ids):
                a = np.zeros(len(turns))
            else:
                temp.index(toks, show_progress=False)
                raw = temp.get_scores(self.terms(q))
                a = raw / (1 + raw)
            if not self.enc:
                return a
        b = np.clip(self.enc.encode(turns, False) @ self.embedding(q), 0, 1)
        return local_rrf(a, b) * (C["rrf"] + 1) / 2 if self.lex else b

    def close(self):
        if self.enc:
            self.index.close()
        self.cached.cache_clear()
        self.embedding.cache_clear()
        self.enc = self.lex = self.index = None
        gc.collect()
        if self.m != "bm25":
            import torch

            torch.cuda.empty_cache()
