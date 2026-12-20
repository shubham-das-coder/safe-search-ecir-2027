"""Select on train only, then evaluate frozen operating points."""
import csv
from collections import defaultdict

import numpy as np

from common import ROOT, rows

OUT = ROOT / "results" / "topic_calibration"
GRID = np.arange(-1000, 1001) / 1000
MIN_SHARE = .30


def save(name, records):
    with (OUT / name).open("w", newline="", encoding="utf8") as f:
        writer = csv.DictWriter(f, fieldnames=records[0])
        writer.writeheader()
        for row in records:
            writer.writerow({k: round(float(v), 8) if isinstance(v, float) else v
                             for k, v in row.items()})


def load(split):
    return list(rows(OUT / (split + ".jsonl")))


def divide(a, b):
    return a / b if b else None


def sweep(data, thresholds):
    def counts(label):
        scores = sorted(r["similarity"] for r in data if r["label"] is label)
        return len(scores), np.searchsorted(scores, thresholds, side="left").tolist()
    pos, tp = counts(True)
    neg, fp = counts(False)
    _, extra = counts(None)
    result = []
    for t, a, b, u in zip(thresholds, tp, fp, extra):
        changed = a + b + u
        item = dict(threshold=t, pairs=len(data), change=changed, same=len(data)-changed,
                    share=changed/len(data), labeled=pos+neg, gold_change=pos if pos+neg else None)
        if pos + neg:
            tn = neg-b
            f1 = divide(2*a, pos+a+b)
            same_f1 = divide(2*tn, neg+tn+pos-a)
            item.update(tp=a, fp=b, fn=pos-a, tn=tn, precision=divide(a,a+b),
                        recall=divide(a,pos), change_f1=f1, same_f1=same_f1,
                        macro_f1=(f1+same_f1)/2 if pos and neg else None)
        result.append(item)
    return result


def select(topi, qrecc):
    candidates = []
    for x, y in zip(sweep(topi, GRID), sweep(qrecc, GRID)):
        smallest = min(x["share"], 1-x["share"], y["share"], 1-y["share"])
        candidates.append(dict(**x, qrecc_share=y["share"], min_share=smallest,
                               eligible=smallest >= MIN_SHARE-1e-12))
    best = max((r for r in candidates if r["eligible"]),
               key=lambda r: (r["macro_f1"], r["min_share"]))
    change = max(candidates, key=lambda r: r["change_f1"])
    for r in candidates:
        r["selected"] = r is best
    return candidates, best["threshold"], change["threshold"]


def bootstrap(data, t):
    # Paired conversation resampling preserves within-chat dependence.
    groups = defaultdict(lambda: np.zeros((2, 4), dtype=int))
    for r in data:
        if r["label"] is None:
            continue
        for i, threshold in enumerate((.78, t)):
            idx = 2*int(r["label"]) + int(r["similarity"] < threshold)
            groups[r["qid"].rsplit(":", 1)[0]][i, idx] += 1
    x = np.stack(list(groups.values()))
    rng = np.random.default_rng(42)
    draws = []
    for _ in range(100):
        tn, fp, fn, tp = x[rng.integers(len(x), size=(100, len(x)))].sum(axis=1).T
        macro = tp/(2*tp+fp+fn) + tn/(2*tn+fp+fn)
        draws.extend(zip(macro[1], macro[1]-macro[0]))
    return [dict(metric=key, low=lo, high=hi) for key, (lo, hi) in zip(
        ("macro_f1", "difference_vs_0.78"), np.quantile(draws, [.025, .975], axis=0).T)]


def main():
    topi, qrecc = load("topiocqa/train"), load("qrecc/train")
    grid, best, change = select(topi, qrecc)
    save("training_grid.csv", grid)
    sensitivity = []
    for floor in (.25, .30, .35, .40, .45):
        feasible = [r for r in grid if r["min_share"] >= floor-1e-12]
        if feasible:
            opt = max(feasible, key=lambda r: (r["macro_f1"], r["min_share"]))
            sensitivity.append(dict(minimum_group_share=floor, threshold=opt["threshold"],
                topiocqa_share=opt["share"], qrecc_share=opt["qrecc_share"],
                macro_f1=opt["macro_f1"]))
    save("balance_sensitivity.csv", sensitivity)
    print("Selected", best, "Change F1 optimum", change)
    points = sorted({.70, .74, .78, .82, .86, best, change,
                     round(float(best), 2), best-.001, best+.001})
    summary, comparisons, gap_groups = [], [], []
    for entry in rows(OUT / "manifest.jsonl"):
        split = entry["split"]
        data = load(split)
        assert len(data) == entry["pairs"] == entry["turns"] - entry["conversations"]
        assert len({r["qid"] for r in data}) == len(data)
        save(split.replace("/", "_") + "_predictions.csv", [
            dict(**r, threshold=best, predicted_change=r["similarity"] < best)
            for r in data])
        if split.startswith("qrecc/"):
            for gap in (False, True):
                subset = [r for r in data if r["gap"] == gap]
                if subset:
                    gap_groups.append(dict(split=split, gap=gap, **sweep(subset, [best])[0]))
        for row in sweep(data, points):
            result = dict(split=split, **row)
            comparisons.append(result)
            if row["threshold"] == best:
                print(result)
                summary.append(result)
        if split == "topiocqa/validation":
            save("validation_bootstrap.csv", bootstrap(data, best))
    save("selected.csv", summary)
    save("comparison.csv", comparisons)
    save("qrecc_gaps.csv", gap_groups)


if __name__ == "__main__":
    main()
