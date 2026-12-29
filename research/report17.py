"""Validate every Experiment 17 ranking and compute matched comparisons."""

from collections import defaultdict
from .common import C, corpus, json
from .exp17 import ROOT, population
from .paper_metrics import MET, OUT, load, aggregate, table, paired, holm, transitions
from .evaluation import metrics


def diagnose(ranking, x):
    def first(ids):
        return next((i for i, d in enumerate(ranking, 1) if d in ids), 101)

    g, s = first(x["gold_passages"]), first(x["stale_passages"])
    return dict(
        no_gold100=int(g > 100),
        gold_below10=int(10 < g <= 100),
        mixed10=int(g <= 10 and s <= 10),
        joint10=int(g <= 10 < s),
        stale_first10=int(s <= 10 and s < g),
        gold_first10=int(g <= 10 and g < s),
    )


def read():
    groups = defaultdict(dict)
    items = list(population())
    for src in C["sources"]:
        docs = [d["doc_id"] for d in corpus(src)]
        rewrites = json.loads(
            (ROOT.parent / "canard" / (src + ".json")).read_text(encoding="utf8")
        )
        for split, x in items:
            if x["source"] != src:
                continue
            k = x["id"]
            path = ROOT / split / src / "runs" / (k + ".json")
            data = json.loads(path.read_text(encoding="utf8"))
            assert set(data) == set(C["systems"])
            for s, variants in data.items():
                variants["canard"] = rewrites[k][s]
                group = {}
                for v, r in variants.items():
                    idx = r["indices"]
                    assert (
                        len(set(idx)) == len(idx) == 100
                        and min(idx) >= 0
                        and max(idx) < len(docs)
                    )
                    ranking = [docs[j] for j in idx]
                    m = metrics(ranking, x)
                    m["success"] = int(m["hit10"] and not m["stale_hit10"])
                    assert m == r["metrics"]
                    m.update(diagnose(ranking, x))
                    assert m["joint10"] == m["success"]
                    assert (
                        sum(
                            m[z]
                            for z in [
                                "no_gold100",
                                "gold_below10",
                                "mixed10",
                                "joint10",
                            ]
                        )
                        == 1
                    )
                    group[v] = m
                for a, b in [
                    ("combined", "cleaned_intent"),
                    ("protected_only", "intent_history"),
                ]:
                    assert sorted(variants[a]["indices"]) == sorted(
                        variants[b]["indices"]
                    )
                groups[split, s][k] = group
    return groups, {x["id"]: (x["source"], x["conversation_id"]) for split, x in items}


def report():
    groups, keys = read()
    summaries = []
    tests = []
    coverage = []
    checks = []
    policy_tests = []
    diagnosis = []
    changes = []
    assert len(keys) == 521 and len(groups) == 8
    for (split, s), d in groups.items():
        print(split, s, len(d), flush=True)
        for v in sorted(set.intersection(*(set(g) for g in d.values()))):
            diagnosis.append(
                dict(
                    split=split,
                    system=s,
                    variant=v,
                    n=len(d),
                    **{
                        k: sum(g[v][k] for g in d.values())
                        for k in [
                            "no_gold100",
                            "gold_below10",
                            "mixed10",
                            "joint10",
                            "stale_first10",
                            "gold_first10",
                        ]
                    }
                )
            )
        for a, b in [
            ("full", "cleaned"),
            ("cleaned", "cleaned_intent"),
            ("cleaned_intent", "combined"),
            ("canard", "combined"),
        ]:
            for m in ["success", "hit10", "stale_hit10"]:
                changes.append(
                    dict(
                        split=split,
                        system=s,
                        before=a,
                        after=b,
                        metric=m,
                        n=len(d),
                        **transitions(
                            [g[a][m] for g in d.values()], [g[b][m] for g in d.values()]
                        )
                    )
                )
        if split == "test":
            legacy = load(16, s)
            assert len(d) == 448
            for k, g in d.items():
                g["selective16"] = legacy[k]["selective"]
                g["cross_encoder16"] = legacy[k]["cross_encoder"]
            # The legacy cross-encoder and selective method use their actual outputs for all 1,239.
            policies = {}
            for v in [
                "full",
                "ce_top2",
                "cleaned",
                "cleaned_intent",
                "combined",
                "selective16",
                "cross_encoder16",
                "rewrite",
            ]:

                def metric(k):
                    if k in d:
                        return d[k][v]
                    return legacy[k][
                        {
                            "rewrite": "rewrite",
                            "selective16": "selective",
                            "cross_encoder16": "cross_encoder",
                        }.get(v, "original")
                    ]

                policies[v] = {k: metric(k) for k in legacy}
                coverage.append(
                    dict(system=s, variant=v, **aggregate(list(policies[v].values())))
                )
            from .common import benchmark

            conv = {
                x["id"]: (x["source"], x["conversation_id"]) for x in benchmark("test")
            }
            for a, b in [
                ("combined", "full"),
                ("combined", "rewrite"),
                ("combined", "cleaned_intent"),
                ("cleaned_intent", "full"),
                ("ce_top2", "full"),
                ("ce_top2", "combined"),
                ("ce_top2", "rewrite"),
            ]:
                for m in ["success", "mrr10", "exposure10"]:
                    policy_tests.append(
                        dict(
                            system=s,
                            left=a,
                            right=b,
                            metric=m,
                            **paired(
                                [
                                    (conv[k], policies[a][k][m], policies[b][k][m])
                                    for k in legacy
                                ]
                            )
                        )
                    )
            old = load(12, s)
            assert d.keys() == old.keys()
            for v in ["full", "cleaned", "none", "recent", "user"]:
                checks.append(
                    dict(
                        system=s,
                        variant=v,
                        **{
                            m: sum(
                                abs(g[v][m] - old[k][v][m]) > 1e-8 for k, g in d.items()
                            )
                            for m in MET
                        }
                    )
                )
        variants = sorted(set().union(*(g.keys() for g in d.values())))
        for scope in ["pooled", *C["sources"]]:
            for v in variants:
                sub = [
                    g[v]
                    for k, g in d.items()
                    if v in g and (scope == "pooled" or keys[k][0] == scope)
                ]
                if sub:
                    summaries.append(
                        dict(
                            split=split,
                            system=s,
                            scope=scope,
                            variant=v,
                            **aggregate(sub)
                        )
                    )
        contrasts = [
            ("combined", v) for v in variants if v not in ["combined", "nearby"]
        ]
        contrasts += [("cleaned", v) for v in ["nearby", "random", "full", "ce_top2"]]
        contrasts += [("ce_top2", v) for v in ["recent", "rewrite", "canard", "full"]]
        contrasts += [
            ("cleaned_intent", v)
            for v in ["cleaned", "rewrite", "intent_history", "canard", "full"]
        ]
        for a, b in contrasts:
            valid = [k for k, g in d.items() if b in g]
            if not valid:
                continue
            for m in ["success", "mrr10", "exposure10"]:
                pairs = [(keys[k], d[k][a][m], d[k][b][m]) for k in valid]
                tests.append(
                    dict(
                        split=split,
                        system=s,
                        left=a,
                        right=b,
                        metric=m,
                        **paired(pairs)
                    )
                )
    for split in ["train", "test"]:
        holm([r for r in tests if r["split"] == split])
    OUT.mkdir(parents=True, exist_ok=True)
    holm(policy_tests)
    table(OUT / "policy_tests.csv", policy_tests)
    for name, rs in [
        ("exp17", summaries),
        ("exp17_tests", tests),
        ("policy", coverage),
        ("replication_checks", checks),
        ("diagnosis", diagnosis),
        ("exp17_transitions", changes),
    ]:
        table(OUT / (name + ".csv"), rs)


if __name__ == "__main__":
    report()
