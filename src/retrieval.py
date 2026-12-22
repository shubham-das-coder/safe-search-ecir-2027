import re
from array import array
from collections import Counter
from pathlib import Path

import numpy as np

from .common import ROOT, D, digest, read, rows, save
from .download import REV, sha


def tokens(text):
    return re.findall(r"\w+", text.lower())


def spec():
    return dict(
        revision=REV,
        corpus=sha(D / "corpus.jsonl"),
        k1=1.2,
        b=0.75,
        depth=10,
        analyzer="unicode lower word, additive repeats",
        ties="ascending doc_id",
        implementation=sha(Path(__file__)),
    )


def build():
    cfg = spec()
    p = ROOT / "indexes" / digest(cfg)
    p.mkdir(parents=True, exist_ok=True)
    if (p / "index.json").exists() and all(
        (p / name).exists()
        for name in (
            "ids.json",
            "terms.json",
            "docs.npy",
            "tf.npy",
            "length.npy",
            "offset.npy",
        )
    ):
        if read(p / "index.json") != cfg:
            raise ValueError("invalid index")
        return p
    vocab = {}
    ids = []
    lengths = []
    terms = array("I")
    docs = array("I")
    freq = array("I")
    for i, d in enumerate(rows(D / "corpus.jsonl")):
        ids.append(d["doc_id"])
        words = tokens(" ".join(d[k] or "" for k in ("title", "section", "text")))
        lengths.append(len(words))
        for term, n in Counter(words).items():
            terms.append(vocab.setdefault(term, len(vocab)))
            docs.append(i)
            freq.append(n)
    if len(set(ids)) != len(ids):
        raise ValueError("duplicate documents")
    order = np.argsort(ids)
    save(p / "ids.json", [ids[i] for i in order])
    save(p / "terms.json", vocab)
    t = np.frombuffer(terms, np.uint32)
    ix = np.argsort(t, kind="stable")
    starts = np.r_[0, np.bincount(t).cumsum()]
    np.save(p / "offset.npy", starts)
    np.save(
        p / "docs.npy",
        np.argsort(order).astype("int32")[np.frombuffer(docs, np.uint32)[ix]],
    )
    np.save(p / "tf.npy", np.frombuffer(freq, np.uint32)[ix])
    np.save(p / "length.npy", np.array(lengths)[order])
    save(p / "index.json", cfg)
    return p


class Index:
    def __init__(self, p):
        cfg = read(p / "index.json")
        self.ids = read(p / "ids.json")
        self.vocab = read(p / "terms.json")
        self.offset, self.docs, self.tf, dl = [
            np.load(p / (k + ".npy"), mmap_mode="r")
            for k in ("offset", "docs", "tf", "length")
        ]
        self.k = cfg["k1"]
        self.norm = self.k * (1 - cfg["b"] + cfg["b"] * dl / dl.mean())

    def scores(self, q):
        n = len(self.ids)
        score = np.zeros(n)
        for word in tokens(q):
            j = self.vocab.get(word)
            if j is None:
                continue
            a, b = self.offset[j : j + 2]
            docs = self.docs[a:b]
            tf = self.tf[a:b]
            score[docs] += (
                np.log1p((n - (b - a) + 0.5) / (b - a + 0.5))
                * tf
                * (1 + self.k)
                / (tf + self.norm[docs])
            )
        return score

    def search(self, q, negatives=(), penalty=0.5):
        n = len(self.ids)
        score = self.scores(q)
        if negatives and penalty:
            high = score.max()
            down = np.zeros_like(score)
            for term in negatives:
                other = self.scores(term)
                if other.max() > 0:
                    np.maximum(down, other / other.max(), out=down)
            score = np.maximum(score - penalty * high * down, 0)
        cut = np.partition(score, -min(n, 10))[-min(n, 10)]
        high = np.flatnonzero(score > cut)
        best = np.r_[
            high[np.argsort(-score[high], kind="stable")],
            np.flatnonzero(score == cut)[: 10 - len(high)],
        ]
        return [
            dict(doc_id=self.ids[i], score=float(score[i]), rank=j)
            for j, i in enumerate(best, 1)
            if not (negatives and penalty) or score[i] > 0
        ]


if __name__ == "__main__":
    print(build())
