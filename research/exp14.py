"""Analyse original rankings using independent similarity ratings or a lexical proxy."""

from .extraction import extract
from .preprocessing import content


def similarity(question, rating=None):
    p = extract(question)
    if not p.topics:
        return None
    a, b = content(p.intended), content(p.rejected)
    if rating is not None:
        if rating not in range(1, 6):
            raise ValueError("Similarity ratings must be integers from 1 to 5")
        return f"rated_{rating}", rating
    if not a or not b:
        return None
    score = len(a & b) / len(a | b)
    return ("zero" if not score else "low" if score < 0.2 else "high"), score


def variants(x):
    result = similarity(x["question"])
    if result:
        group, score = result
        yield group, x["question"], x["history"], dict(lexical_jaccard=score)


class SemanticGroups:
    """Use an existing frozen encoder to form descriptive, common strata."""

    def __init__(self, data, cuda=False):
        import numpy as np
        from .indexing import Encoder

        pairs = [(x["id"], extract(x["question"])) for x in data]
        pairs = [(i, p) for i, p in pairs if p.topics]
        if not pairs:
            raise ValueError("No separable topic pairs for similarity analysis")
        encoder = Encoder("e5")
        vectors = encoder.encode(
            [s for _, p in pairs for s in (p.intended, p.rejected)], False
        )
        if cuda and encoder.device != "cuda":
            raise RuntimeError("CUDA required")
        scores = (vectors[::2] * vectors[1::2]).sum(axis=1)
        self.edges = np.quantile(scores, [1 / 3, 2 / 3]).tolist()
        self.lookup = {i: float(score) for (i, _), score in zip(pairs, scores)}

    def variants(self, x):
        if x["id"] not in self.lookup:
            return
        score = self.lookup[x["id"]]
        level = ["low", "medium", "high"][sum(score > edge for edge in self.edges)]
        lexical = similarity(x["question"])
        yield level, x["question"], x["history"], dict(
            e5_cosine=score,
            tertiles=self.edges,
            lexical_jaccard=lexical[1] if lexical else None,
        )
