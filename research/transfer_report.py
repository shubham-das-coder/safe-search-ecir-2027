"""Recompute metrics from corpus indices and save auditable, paired comparisons."""

from collections import defaultdict, Counter
from statistics import mean
import argparse, csv, itertools, shutil
from .common import C, rows, benchmark, corpus, Path
from .sweep import read, rankings, evaluate, select, np
from .exp17 import population
from .paper_metrics import aggregate, MET, table
from .statistics import paired, holm
from .exp18 import ROOT as E18
from .exp19 import ROOT as E19, bank
from .exp20 import ROOT as E20, methods, choose
from .transfer_dev import ROOT as DEV, development
from .annotation import f1, tokens

ARMS = ["top1", "top2", "top3", "top5", "all"]
CORE = ["success", "mrr10", "exposure10"]


def output(i):
    return Path(f"paper/exp{i}")


def write(i, name, data):
    folder = output(i)
    folder.mkdir(exist_ok=True, parents=True)
    f = folder / (name + ".csv")
    table(f, data)
    local = Path(f"results/exp{i}/full")
    shutil.copyfile(f, local / f.name)


def collect(root, xs, external=False):
    assert (root / "done.json").exists()
    out = {s: {} for s in C["systems"]}
    for src in sorted({x["source"] for x in xs.values()}):
        ids = list(range(10003)) if external else [x["doc_id"] for x in corpus(src)]
        p = root / src
        mapping = read(p / "map.json")
        assert set(mapping) == {k for k, x in xs.items() if x["source"] == src}
        assert set(
            itertools.chain.from_iterable(g.values() for g in mapping.values())
        ) == set(range(len(read(p / "queries.json"))))
        for s, k, g in rankings(root, src):
            out[s][k] = {v: evaluate(idx, ids, xs[k]) for v, idx in g.items()}
    assert all(set(d) == set(xs) for d in out.values())
    return out


def summarize(i, xs, systems, groups, contrasts):
    summary = []
    tests = []
    per = []
    for s, d in systems.items():
        for k, g in d.items():
            for v, m in g.items():
                per.append(
                    dict(
                        id=k,
                        source=xs[k]["source"],
                        system=s,
                        variant=v,
                        **{z: m[z] for z in MET},
                    )
                )
        for label, keys in groups.items():
            if not keys:
                continue
            variants = sorted(set.intersection(*(set(d[k]) for k in keys)))
            for scope in ["pooled", *sorted({xs[k]["source"] for k in keys})]:
                sub = [k for k in keys if scope == "pooled" or xs[k]["source"] == scope]
                if scope != "pooled" and len(sub) == len(keys):
                    continue
                for v in variants:
                    summary.append(
                        dict(
                            group=label,
                            system=s,
                            scope=scope,
                            variant=v,
                            **aggregate([d[k][v] for k in sub]),
                        )
                    )
            for a, b in contrasts.get(label, []):
                for m in CORE:
                    pairs = [
                        (
                            (xs[k]["source"], xs[k]["conversation_id"]),
                            d[k][a][m],
                            d[k][b][m],
                        )
                        for k in keys
                    ]
                    tests.append(
                        dict(
                            group=label,
                            system=s,
                            left=a,
                            right=b,
                            metric=m,
                            left_mean=mean(x for _, x, y in pairs),
                            right_mean=mean(y for _, x, y in pairs),
                            **paired(pairs),
                        )
                    )
        print("statistics", i, s, flush=True)
    for label in groups:
        holm([r for r in tests if r["group"] == label])
    write(i, "summary", summary)
    write(i, "paired", tests)
    table(Path(f"results/exp{i}/full/per_question.csv"), per)


def cv():
    items = list(population())
    return {x["id"]: x for sp, x in items}, {x["id"]: sp for sp, x in items}


def exp18():
    xs, splits = cv()
    d = collect(E18, xs)
    diag = []
    checks = []
    selection = []
    scores = read(E18 / "turn_scores.json")
    groups = {sp: [k for k in xs if splits[k] == sp] for sp in ["test", "train"]}
    groups["test_long"] = [k for k in groups["test"] if len(xs[k]["history"]) > 5]
    assert [len(groups[k]) for k in ["test", "train"]] == [448, 73]
    for sp in ["test", "train"]:
        for src in ["pooled", *C["sources"]]:
            keys = [k for k in groups[sp] if src == "pooled" or xs[k]["source"] == src]
            if not keys:
                continue
            for v, n in zip(ARMS, [1, 2, 3, 5, 100000]):
                diag.append(
                    dict(
                        group=sp,
                        source=src,
                        variant=v,
                        n=len(keys),
                        mean_turns=mean(min(n, len(scores[k])) for k in keys),
                        equal_all=sum(len(scores[k]) <= n for k in keys),
                    )
                )
    for k, x in xs.items():
        assert len(scores[k]) == len(x["history"])
        for n in [1, 2, 3, 5]:
            selection.append(
                dict(
                    id=k,
                    split=splits[k],
                    source=x["source"],
                    budget=n,
                    turns=select(list(range(1, len(scores[k]) + 1)), scores[k], n),
                )
            )
    table(E18 / "selection.csv", selection)
    for s, g in d.items():
        for sp in ["test", "train"]:
            keys = groups[sp]
            differences = Counter()
            for k in keys:
                r = read(
                    Path("results/exp17")
                    / sp
                    / xs[k]["source"]
                    / "runs"
                    / (k + ".json")
                )[s]
                for v, old in [("all", "full"), ("top2", "ce_top2")]:
                    for m in CORE:
                        differences[v, m] += int(
                            abs(g[k][v][m] - r[old]["metrics"][m]) > 1e-8
                        )
            for (v, m), count in differences.items():
                checks.append(
                    dict(
                        system=s,
                        group=sp,
                        variant=v,
                        metric=m,
                        disagreements=count,
                        n=len(keys),
                    )
                )
    write(18, "turns", diag)
    write(18, "agreement", checks)
    tests = [("top2", v) for v in ["top1", "top3", "top5", "all", "recent2", "alone"]]
    summarize(18, xs, d, groups, {k: tests for k in groups})
    # Select k only using the other two test sources. Keep source-specific choices explicit.
    choices = []
    for s, g in d.items():
        for src in C["sources"]:
            train = [k for k in groups["test"] if xs[k]["source"] != src]
            test = [k for k in groups["test"] if xs[k]["source"] == src]
            best = max(ARMS, key=lambda v: mean(g[k][v]["success"] for k in train))
            choices.append(
                dict(
                    system=s,
                    held_out=src,
                    training_n=len(train),
                    selected=best,
                    full_success=mean(g[k]["all"]["success"] for k in test),
                    fixed2_success=mean(g[k]["top2"]["success"] for k in test),
                    **aggregate([g[k][best] for k in test]),
                )
            )
    write(18, "source_holdout", choices)


def sensitivity():
    # Expected success after uniformly retaining one judged stale ID per question.
    # No ranks change. This bounds sensitivity to the annotation burden.
    data, sp = cv()
    out = []
    with open(E18 / "per_question.csv", encoding="utf8") as f:
        records = [r for r in csv.DictReader(f) if r["variant"] == "top2"]
    for s in C["systems"]:
        for split in ["test", "train"]:
            for src in ["pooled", *C["sources"]]:
                sub = [
                    r
                    for r in records
                    if r["system"] == s
                    and sp[r["id"]] == split
                    and (src == "pooled" or src == r["source"])
                ]
                if not sub:
                    continue
                hit = mean(float(r["hit10"]) for r in sub)
                success = mean(float(r["success"]) for r in sub)
                single = mean(
                    float(r["hit10"])
                    * (
                        1
                        - round(float(r["exposure10"]) * 10)
                        / len(data[r["id"]]["stale_passages"])
                    )
                    for r in sub
                )
                assert success <= single + 1e-9 and single <= hit + 1e-9
                out.append(
                    dict(
                        system=s,
                        split=split,
                        source=src,
                        n=len(sub),
                        no_gold=1 - hit,
                        gold_and_stale=hit - success,
                        success=success,
                        one_stale_expected=single,
                    )
                )
    write(19, "label_sensitivity", out)


def exp19():
    docs, cases = bank()
    assert cases == read(E19 / "cases.json")
    xs = {x["id"]: x for x in cases}
    assert len(xs) == 308 and len({x["conversation_id"] for x in cases}) == 77
    for x in cases:
        assert set(x["gold_passages"]).isdisjoint(x["stale_passages"])
    d = collect(E19, xs, True)
    groups = {"external": list(xs)}
    groups.update(
        {
            f"template{n}": [k for k, x in xs.items() if x["template"] == n]
            for n in range(4)
        }
    )
    contrasts = {
        "external": [
            ("top2", v)
            for v in [
                "top1",
                "top3",
                "top5",
                "all",
                "recent2",
                "alone",
                "raw_top2",
                "intent_only",
            ]
        ]
        + [
            ("rule_policy", "all"),
            ("oracle_top2", "top2"),
            ("oracle_alone", "intent_only"),
        ]
    }
    dev = {x["id"]: x for x in development()}
    assert len(dev) == 250
    groups["development"] = list(dev)
    contrasts["development"] = [
        ("top2", v) for v in ["all", "recent2", "alone", "intent_only"]
    ]
    dev_results = collect(DEV, dev)
    for s in d:
        d[s].update(dev_results[s])
    xs.update(dev)
    summarize(19, xs, d, groups, contrasts)
    # Descriptive source standardization for matched test vs replication sources.
    data, sp = cv()
    scores = read(E18 / "turn_scores.json")
    with open(E18 / "per_question.csv", encoding="utf8") as f:
        cvm = {
            (r["id"], r["system"]): r
            for r in csv.DictReader(f)
            if r["variant"] == "top2"
        }
    decomposition = []
    descriptive = []
    for s in C["systems"]:
        stats = {}
        for split in ["test", "train"]:
            for src in ["pooled", *C["sources"]]:
                keys = [
                    k
                    for k, x in data.items()
                    if sp[k] == split and (src == "pooled" or x["source"] == src)
                ]
                if not keys:
                    continue
                stats[split, src] = {
                    m: mean(float(cvm[k, s][m]) for k in keys) for m in MET
                }
                descriptive.append(
                    dict(
                        system=s,
                        split=split,
                        source=src,
                        n=len(keys),
                        mean_words=mean(len(data[k]["question"].split()) for k in keys),
                        mean_history=mean(len(scores[k]) for k in keys),
                        mean_gold=mean(len(data[k]["gold_passages"]) for k in keys),
                        mean_stale=mean(len(data[k]["stale_passages"]) for k in keys),
                        mean_top_logit=mean(max(scores[k]) for k in keys),
                        **stats[split, src],
                    )
                )
        counts = Counter(x["source"] for k, x in data.items() if sp[k] == "train")
        for m in MET:
            a, b = stats["test", "pooled"][m], stats["train", "pooled"][m]
            adj = sum(n * stats["test", src][m] for src, n in counts.items()) / sum(
                counts.values()
            )
            decomposition.append(
                dict(
                    system=s,
                    metric=m,
                    test=a,
                    replication=b,
                    test_at_replication_mix=adj,
                    source_mix_change=adj - a,
                    within_source_change=b - adj,
                    overall_change=b - a,
                )
            )
    write(19, "source_shift", descriptive)
    write(19, "decomposition", decomposition)
    sensitivity()


def exp20():
    xs = {x["id"]: x for x in benchmark("test") if x["tier"] == "Correction"}
    natural = {x["id"]: x for x in benchmark("train") if x["tier"] == "Natural"}
    external = {x["id"]: x for x in bank()[1]}
    pred = read(E20 / "predictions.json")
    raw = read(E20 / "nli.json")
    assert len(xs) == 1239 and pred.keys() == (xs | natural | external).keys()
    for k, x in (xs | natural | external).items():
        assert pred[k] == methods(x["question"], raw[k])
    arms = ["rule", "position", "semantic", "augmented"]
    # Descriptive only. The main rankings always use margin 0.15.
    sweep = []
    for threshold in [0.0, 0.05, 0.1, 0.15, 0.25, 0.5, 1.0]:
        for label, items in [("test", xs), ("external", external)]:
            records = {
                k: choose(x["question"], raw[k]["pairs"], raw[k]["values"], threshold)
                for k, x in items.items()
            }
            for arm in ["semantic", "augmented"]:
                active = {
                    k: (
                        pred[k]["rule"]
                        if arm == "augmented" and pred[k]["rule"]["accepted"]
                        else val
                    )
                    for k, val in records.items()
                }
                active = {k: val for k, val in active.items() if val["accepted"]}
                r = dict(
                    dataset=label,
                    method=arm,
                    threshold=threshold,
                    n=len(items),
                    accepted=len(active),
                    coverage=len(active) / len(items),
                )
                if label == "external":
                    f = [
                        f1(tokens([v["intended"]]), tokens([items[k]["intended"]]))
                        for k, v in active.items()
                    ]
                    r.update(
                        target_f1_all=sum(f) / len(items),
                        target_f1_accepted=mean(f) if f else None,
                    )
                sweep.append(r)
    write(20, "margin_sensitivity", sweep)
    span_tests = []
    for field in ["intended", "rejected"]:

        def value(k, v):
            obj = pred[k][v]
            if not obj["accepted"]:
                return 0.0

            def words(x):
                return tokens([x] if isinstance(x, str) else x)

            return f1(words(obj[field]), words(external[k][field]))

        for a, b in [
            ("semantic", "position"),
            ("semantic", "rule"),
            ("augmented", "rule"),
            ("augmented", "position"),
        ]:
            span_tests.append(
                dict(
                    field=field,
                    left=a,
                    right=b,
                    **paired(
                        [
                            (x["conversation_id"], value(k, a), value(k, b))
                            for k, x in external.items()
                        ]
                    ),
                )
            )
    holm(span_tests)
    write(20, "span_tests", span_tests)
    spans = []
    coverage = []
    for label, items in [("test", xs), ("natural", natural), ("external", external)]:
        for src in ["pooled", *sorted({x["source"] for x in items.values()})]:
            keys = [k for k in items if src == "pooled" or items[k]["source"] == src]
            for v in arms:
                accepted = [k for k in keys if pred[k][v]["accepted"]]
                coverage.append(
                    dict(
                        dataset=label,
                        source=src,
                        method=v,
                        n=len(keys),
                        accepted=len(accepted),
                        coverage=len(accepted) / len(keys),
                        additional=sum(
                            not pred[k]["rule"]["accepted"] for k in accepted
                        ),
                    )
                )
    for template in ["pooled", 0, 1, 2, 3]:
        keys = [
            k
            for k, x in external.items()
            if template == "pooled" or x["template"] == template
        ]
        for v in arms:
            for field in ["intended", "rejected"]:

                def span(obj):
                    a = obj[field]
                    return tokens([a] if isinstance(a, str) else a)

                a = [k for k in keys if pred[k][v]["accepted"]]
                vals = [f1(span(pred[k][v]), span(external[k])) for k in a]
                spans.append(
                    dict(
                        template=template,
                        method=v,
                        field=field,
                        n=len(keys),
                        accepted=len(a),
                        token_f1_accepted=mean(vals) if vals else None,
                        token_f1_all=sum(vals) / len(keys),
                        exact_all=sum(span(pred[k][v]) == span(external[k]) for k in a)
                        / len(keys),
                    )
                )
    write(20, "coverage", coverage)
    write(20, "span_quality", spans)
    d = collect(E20, xs)
    for s, g in d.items():
        baseline = {}
        for f in sorted(Path(f"results/exp09/full/{s}").glob("*/*.jsonl")):
            for r in rows(f):
                if r["variant"] == "lag0":
                    baseline[r["id"]] = r["metrics"]
        assert baseline.keys() == xs.keys()
        for k, row in g.items():
            row["all"] = baseline[k]
            for v in arms:
                assert (v in row) == pred[k][v]["accepted"]
                if v not in row:
                    row[v] = baseline[k]
            row["augmented_raw_fallback"] = (
                row["augmented"]
                if pred[k]["augmented"]["accepted"]
                else row["raw_top2"]
            )
    groups = {
        "test": list(xs),
        "rule_eligible": [k for k in xs if pred[k]["rule"]["accepted"]],
        "additional": [
            k
            for k in xs
            if pred[k]["augmented"]["accepted"] and not pred[k]["rule"]["accepted"]
        ],
        "unresolved": [k for k in xs if not pred[k]["augmented"]["accepted"]],
    }
    contrasts = {
        "test": [
            ("augmented", v)
            for v in ["all", "rule", "semantic", "position", "raw_top2"]
        ]
        + [
            ("semantic", "position"),
            ("raw_top2", "all"),
            ("augmented_raw_fallback", "raw_top2"),
        ],
        "additional": [("augmented", "all"), ("augmented", "raw_top2")],
    }
    ext = collect(E20 / "external", external, True)
    reference = collect(E19, external, True)
    for s in d:
        for k, r in ext[s].items():
            earlier = reference[s][k]
            r.update(
                {
                    v: earlier[v]
                    for v in ["all", "raw_top2", "oracle_top2", "oracle_alone"]
                }
            )
            d[s][k] = r
    groups["external"] = list(external)
    groups["correct_span"] = [
        k
        for k, x in external.items()
        if pred[k]["augmented"]["accepted"]
        and tokens([pred[k]["augmented"]["intended"]]) == tokens([x["intended"]])
    ]
    groups["wrong_span"] = [
        k
        for k in external
        if pred[k]["augmented"]["accepted"] and k not in groups["correct_span"]
    ]
    groups["abstained"] = [k for k in external if not pred[k]["augmented"]["accepted"]]
    contrasts["external"] = [
        ("augmented", v)
        for v in ["rule", "semantic", "position", "all", "raw_top2", "oracle_top2"]
    ] + [("augmented_raw_fallback", "raw_top2"), ("semantic", "position")]
    summarize(20, xs | external, d, groups, contrasts)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("experiment", type=int, choices=[18, 19, 20])
    {18: exp18, 19: exp19, 20: exp20}[p.parse_args().experiment]()
