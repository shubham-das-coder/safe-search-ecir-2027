import random

from .common import TIERS, D, rows


def sample(pool, mode):
    rng = random.Random(42)
    a = sorted(pool, key=lambda r: r["query_id"])
    if mode == "full":
        return a
    rng.shuffle(a)
    if mode == "dev200":
        selected = []
        for tier, count in zip(TIERS, (69, 87, 22, 22)):
            eligible = [r for r in a if r["tier"] == tier and r["gold_ids"] and r["stale_ids"]]
            if len(eligible) < count:
                raise ValueError(f"Insufficient jointly judged queries for {tier}")
            selected.extend(eligible[:count])
        return selected
    if mode == "smoke":
        return a[:10]
    return [
        r
        for t in TIERS[:2]
        for r in a
        if r["tier"] == t and r["gold_ids"] and r["stale_ids"]
    ][:50]


def select(mode, docs, all_test_tiers=False):
    split = "test" if mode == "full" else "dev"
    other = "dev" if split == "test" else "test"
    blocked = (
        {r["conversation_id"] for r in rows(D / (other + ".jsonl"))}
        if mode == "full"
        else set()
    )
    complete = mode == "full" and all_test_tiers
    pool = list(rows(D / (split + ".jsonl")))
    selected = sample(
        [
            r
            for r in pool
            if r["conversation_id"] not in blocked
            and (complete or r["tier"] in TIERS)
            and (r["gold_ids"] or r["stale_ids"])
            and docs.issuperset(r["gold_ids"] + r["stale_ids"])
            and not set(r["gold_ids"]).intersection(r["stale_ids"])
        ],
        mode,
    )
    if complete and len({r["query_id"] for r in selected}) != len(pool):
        raise ValueError("Incomplete test coverage: check overlap, labels and duplicate IDs")
    return selected
