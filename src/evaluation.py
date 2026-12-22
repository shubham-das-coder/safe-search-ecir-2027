import torch

from .gpu import vector

METRICS = [
    "StaleHit@5",
    "GoldHit@5",
    "GoldHit@5_joint",
    "StaleBeforeGold@5",
    "MRR@10",
    "SafeGold@5",
]


def score(row, hits):
    # Resolve string labels on the host. Compute ranks and metrics on CUDA.
    gold, stale = row["gold_ids"], row["stale_ids"]
    matches = vector(
        [[d in labels for d in hits[:10]] + [True] for labels in (gold, stale)]
    )
    ranks = matches.argmax(dim=1) + 1
    g, s = torch.where(ranks == matches.shape[1], 11, ranks).unbind()
    reciprocal = torch.where(g <= 10, 1.0 / g.double(), 0.0)
    values = torch.stack(
        (
            g,
            s,
            s <= 5,
            g <= 5,
            g <= 5,
            (s <= 5) & (s < g),
            reciprocal,
            (g <= 5) & (s > 5),
        )
    ).tolist()
    joint = bool(gold and stale)
    return dict(
        g=int(values[0]) if values[0] <= 10 else None,
        s=int(values[1]) if values[1] <= 10 else None,
        **{
            k: v if ok else None
            for k, v, ok in zip(
                METRICS, values[2:], [stale, gold, joint, joint, gold, joint]
            )
        },
    )


def scale(k):
    return 1 if k == "MRR@10" else 100


def events(b, a, tier):
    stale, gold = METRICS[:2]
    removed = b[stale] == 1 and a[stale] == 0
    lost = b[gold] == 1 and a[gold] == 0
    return dict(
        stale_removed=removed,
        stale_introduced=b[stale] == 0 and a[stale] == 1,
        gold_gained=b[gold] == 0 and a[gold] == 1,
        gold_lost=lost,
        removed_preserved=removed and b[gold] == a[gold] == 1,
        removed_both=removed and lost,
        return_miss=tier.startswith("Return") and a[gold] == 0,
    )
