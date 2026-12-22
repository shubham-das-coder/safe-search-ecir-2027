import re
from array import array
from collections import Counter
from pathlib import Path

import numpy as np
import torch

from .gpu import DEVICE, require_cuda, top_indices, vector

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
    require_cuda()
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
    # Lexical document identifiers and token dictionaries are host metadata.
    order = sorted(range(len(ids)), key=ids.__getitem__)
    save(p / "ids.json", [ids[i] for i in order])
    save(p / "terms.json", vocab)
    def tensor(values):
        return torch.as_tensor(np.asarray(values, dtype=np.int32), device=DEVICE)
    def store(name, values):
        np.save(p / name, values.cpu().numpy())
    t = tensor(terms)
    ix = torch.argsort(t, stable=True)
    boundaries = torch.arange(len(vocab) + 1, device=DEVICE, dtype=t.dtype)
    store("offset.npy", torch.searchsorted(t[ix], boundaries))
    perm = tensor(order)
    inverse = torch.argsort(perm).int()
    store("docs.npy", inverse[tensor(docs)[ix]])
    store("tf.npy", tensor(freq)[ix])
    store("length.npy", tensor(lengths)[perm])
    save(p / "index.json", cfg)
    return p


class Index:
    def __init__(self, p):
        require_cuda()
        cfg = read(p / "index.json")
        self.ids = read(p / "ids.json")
        self.vocab = read(p / "terms.json")
        # Offsets are slice addresses. The posting lists stay on the GPU.
        self.offset = np.load(p / "offset.npy").tolist()
        def load(name):
            return torch.as_tensor(np.load(p / name), device=DEVICE)
        self.docs = load("docs.npy")
        self.tf = load("tf.npy").double()
        dl = load("length.npy").double()
        self.k = cfg["k1"]
        self.norm = self.k * (1 - cfg["b"] + cfg["b"] * dl / dl.mean())
        counts = torch.diff(vector(self.offset))
        self.idf = torch.log1p((len(self.ids) - counts + 0.5) / (counts + 0.5))

    def scores(self, q):
        score = torch.zeros(len(self.ids), device=DEVICE, dtype=torch.float64)
        for word in tokens(q):
            j = self.vocab.get(word)
            if j is None:
                continue
            a, b = self.offset[j : j + 2]
            docs = self.docs[a:b]
            tf = self.tf[a:b]
            score[docs] += self.idf[j] * tf * (1 + self.k) / (tf + self.norm[docs])
        return score

    def search(self, q, negatives=(), penalty=0.5):
        score = self.scores(q)
        active = bool(negatives and penalty)
        if active:
            down = torch.zeros_like(score)
            for term in negatives:
                other = self.scores(term)
                down = torch.maximum(down, other / other.max().clamp_min(1e-300))
            score = (score - penalty * score.max() * down).clamp_min(0)
        best = top_indices(score, active)
        return [
            dict(doc_id=self.ids[i], score=value, rank=j)
            for j, (i, value) in enumerate(zip(best.tolist(), score[best].tolist()), 1)
        ]


if __name__ == "__main__":
    print(build())
