from .common import C
from math import log2


def metrics(ids, x):
    gold = set(x["gold_passages"])
    stale = x.get("stale_passages")
    known = bool(stale) or (stale == [] and x.get("confirmed_empty", False))
    m = {
        "mrr10": next((1 / i for i, d in enumerate(ids[:10], 1) if d in gold), 0),
        "recall100": len(gold.intersection(ids[:100])) / len(gold),
        "annotated": int(known),
    }
    for k in C["cutoffs"]:
        weights = [1 / log2(i + 2) for i in range(k)]
        hits = gold.intersection(ids[:k])
        m[f"hit{k}"] = int(bool(hits))
        m[f"failure{k}"] = int(not hits)
        m[f"recall{k}"] = len(hits) / len(gold)
        m[f"ndcg{k}"] = sum(w for d, w in zip(ids, weights) if d in gold) / sum(
            weights[: len(gold)]
        )
        s = [w for d, w in zip(ids, weights) if d in (stale or [])]
        m[f"stale_hit{k}"] = int(bool(s)) if known else None
        m[f"exposure{k}"] = len(s) / k if known else None
        m[f"weighted{k}"] = sum(s) / sum(weights) if known else None
    return m
