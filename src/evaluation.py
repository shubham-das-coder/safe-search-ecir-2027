from math import inf

METRICS = [
    "StaleHit@5",
    "GoldHit@5",
    "GoldHit@5_joint",
    "StaleBeforeGold@5",
    "MRR@10",
    "SafeGold@5",
]


def score(row, hits):
    def rank(labels):
        return next((i for i, d in enumerate(hits[:10], 1) if d in labels), inf)

    gold, stale = row["gold_ids"], row["stale_ids"]
    g, s = rank(gold), rank(stale)
    joint = bool(gold and stale)
    values = [s <= 5, g <= 5, g <= 5, s <= 5 and s < g, 1 / g, g <= 5 and s > 5]
    return dict(
        g=None if g == inf else g,
        s=None if s == inf else s,
        **{
            k: float(v) if ok else None
            for k, v, ok in zip(
                METRICS, values, [stale, gold, joint, joint, gold, joint]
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
