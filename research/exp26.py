"""Full correction population with frozen extraction and adaptive budgets."""

from .exp20 import ROOT as SEM
from .exp21 import FIX, features, policy
from .exp24 import LOCK, CORE, MET
from .sweep import *
from .preprocessing import clean, content
from .common import benchmark
from .transfer_report import write, table, output
from .statistics import paired, holm

ROOT = Path("results/exp26/full")


def route(y, prediction, scores, limits, adaptive):
    depth = 1
    if adaptive:
        # Supply the accepted positive request to the original decision features.
        # Overwrite overlap using the extractor's actual rejected span.
        request = prediction["intended"]
        f = features(dict(y, question=request), scores)
        rejected = content(" ; ".join(prediction["rejected"])) - content(request)
        best = select(turns(y["history"]), scores, 2)
        f["overlap"] = -sum(bool(content(t) & rejected) for t in best) / len(best)
        depth = FIX.index(policy(f, limits))
    return depth, context(y["question"], select(y["history"], scores, depth))


def run():
    freeze(
        ROOT,
        [
            __file__,
            LOCK,
            SEM / "selector.json",
            SEM / "predictions.json",
            "research/exp21.py",
            "research/exp20.py",
        ],
    )
    limits = read(LOCK)["best"]["limits"]
    preds = read(SEM / "predictions.json")
    scores = read(SEM / "selector.json")
    xs = {x["id"]: x for x in benchmark("test") if x["tier"] == "Correction"}
    data = []
    for src in C["sources"]:
        plans, meta = {}, {}
        for k, x in xs.items():
            if x["source"] != src:
                continue
            y = clean(x)
            pred = preds[k]["augmented"]
            s = scores[k][pred["intended"]]
            group = "parsed" if preds[k]["rule"]["accepted"] else "unparsed"
            plans[k] = {}
            for arm in ["adaptive", "top1"]:
                depth, q = route(y, pred, s, limits, arm == "adaptive")
                if group == "parsed" and arm == "adaptive":
                    assert FIX[depth] == policy(features(y, s), limits)
                plans[k][arm] = q
                meta[k, arm] = dict(
                    group=group,
                    fallback=bool(group == "unparsed" and pred["accepted"]),
                    depth=depth,
                )
        search(ROOT, src, plans)
        ids = [x["doc_id"] for x in corpus(src)]
        for system, k, arms in rankings(ROOT, src):
            for arm, idx in arms.items():
                m = evaluate(idx, ids, xs[k])
                data.append(
                    dict(
                        id=k,
                        conversation=xs[k]["conversation_id"],
                        source=src,
                        system=system,
                        variant=arm,
                        **meta[k, arm],
                        **{z: m[z] for z in MET}
                    )
                )
    assert (
        len(xs) == 1239
        and len({(r["system"], r["id"], r["variant"]) for r in data})
        == len(data)
        == 9912
    )
    table(ROOT / "per_question.csv", data)
    summary, tests = [], []
    for label, n in [("all", 1239), ("parsed", 448), ("unparsed", 791)]:
        for system in C["systems"]:
            arms = {}
            for v in ["adaptive", "top1"]:
                g = {
                    r["id"]: r
                    for r in data
                    if r["variant"] == v
                    and r["system"] == system
                    and label in ("all", r["group"])
                }
                assert len(g) == n
                arms[v] = g
                for scope in ["pooled", *C["sources"]]:
                    rs = [r for r in g.values() if scope in ("pooled", r["source"])]
                    summary.append(
                        dict(
                            group=label,
                            system=system,
                            scope=scope,
                            variant=v,
                            n=len(rs),
                            **{z: float(np.mean([r[z] for r in rs])) for z in MET}
                        )
                    )
            for z in CORE:
                tests.append(
                    dict(
                        group=label,
                        system=system,
                        left="adaptive",
                        right="top1",
                        metric=z,
                        **paired(
                            [
                                (
                                    (r["source"], r["conversation"]),
                                    r[z],
                                    arms["top1"][k][z],
                                )
                                for k, r in arms["adaptive"].items()
                            ]
                        )
                    )
                )
        holm([t for t in tests if t["group"] == label])
    write(26, "summary", summary)
    write(26, "paired", tests)
    save(ROOT / "done.json", dict(n=len(xs), per_question_rows=len(data)))
    from .report26 import finish

    finish()


if __name__ == "__main__":
    run()
