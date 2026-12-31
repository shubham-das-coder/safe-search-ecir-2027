"""Experiment 29. Run with python -m research.exp29."""
import csv
from pathlib import Path
from time import perf_counter
import numpy as np
from .exp19 import bank, BANK
from .exp26 import route, LOCK
from .extraction import extract
from .sweep import freeze, selector, search, rankings, evaluate, read, save, turns

ROOT = Path("results/exp29/full")
SRC = "banking77"


def plans_for(data):
    model = selector()
    limits = read(LOCK)["best"]["limits"]
    plans, timings = {}, {}
    for x in data:
        k = x["id"]
        plans[k], timings[k] = {}, {}
        target, wrong = x["intended"], x["rejected"][0]
        variants = dict(original=x, wording=dict(x, question=f"Ignore {wrong}. {target}"),
                        reversed=dict(x, question=f"{target} I was not asking about {wrong}."),
                        noise=dict(x, history=x["history"] + [["What is the weather tomorrow?", "Sunny."]]))
        for condition, y in variants.items():
            start = perf_counter()
            parsed = extract(y["question"])
            pred = dict(intended=parsed.intended, rejected=parsed.topics)
            scores = model.score(pred["intended"], turns(y["history"]))
            elapsed = perf_counter() - start
            for method in ["top1", "adaptive"]:
                start = perf_counter()
                depth, query = route(y, pred, scores, limits, method == "adaptive")
                label = method + "_" + condition
                plans[k][label] = query
                timings[k][label] = 1000 * (elapsed + perf_counter() - start)
    return plans, timings


def run():
    docs, data = bank()
    freeze(ROOT, [__file__, LOCK, "research/exp19.py", "research/exp21.py",
                  "research/exp26.py", BANK/"train.csv", BANK/"test.csv"])
    cache = ROOT/"selection.json"
    if not cache.exists():
        save(cache, plans_for(data))
    plans, timings = read(cache)
    search(ROOT, SRC, plans, docs)
    report(data, timings, len(docs))
    paired_report()


def write(path, rows):
    path.parent.mkdir(exist_ok=True, parents=True)
    with path.open("w", newline="", encoding="utf8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)


def report(data, timings, n):
    rows = {29: []}
    cases = {x["id"]: x for x in data}
    for system, k, arms in rankings(ROOT, SRC):
        for label, a in arms.items():
            method, _, condition = label.partition("_")
            ref = arms[method+"_original"] if condition else arms["alone"]
            m = evaluate(a, range(n), cases[k])
            row = dict(system=system, variant=label, id=k, template=cases[k]["template"],
                       mrr10=m["mrr10"], exposure10=m["exposure10"], success=m["success"],
                       overlap10=len(set(a[:10]) & set(ref[:10]))/10,
                       preparation_ms=timings[k].get(label))
            rows[29].append(row)
    for i, items in rows.items():
        folder = ROOT
        summary = []
        for s, v in sorted({(r["system"],r["variant"]) for r in items}):
            group = [r for r in items if (r["system"],r["variant"]) == (s,v)]
            assert len(group) == len({r["id"] for r in group}) == 308
            summary.append(dict(system=s, variant=v, n=len(group),
                                **{z:np.mean([r[z] for r in group]) for z in
                                   ["mrr10","exposure10","success","overlap10"]},
                                median_ms=np.median([r["preparation_ms"] for r in group])
                                if group[0]["preparation_ms"] is not None else None))
        write(folder/"per_question.csv",items)
        write(folder/"summary.csv",summary)
        save(folder/"done.json",dict(rows=len(items), protocol=read(ROOT/"protocol.json")))


def paired_report():
    for i in (29,):
        path = ROOT.parents[1] / f"exp{i}" / "full"
        with (path/"per_question.csv").open() as f:
            rows = list(csv.DictReader(f))
        out = []
        draws = np.random.default_rng(42).integers(77, size=(5000,77))
        for system in sorted({r["system"] for r in rows}):
            data = {(r["variant"],r["id"]):r for r in rows if r["system"] == system}
            ids = [x["id"] for x in sorted(bank()[1], key=lambda x:(x["template"],x["conversation_id"]))]
            for v in sorted({v for v,k in data}):
                if v.endswith("_original") or v == "alone":
                    continue
                refs = ["top1_original","adaptive_original","alone"] if i == 27 else [v.split("_")[0]+"_original"]
                for ref in refs:
                    for metric in ["success","mrr10","exposure10"]:
                        diff = np.array([float(data[v,k][metric])-float(data[ref,k][metric]) for k in ids])
                        means = diff.reshape(4,77).mean(0)[draws].mean(1)
                        lo, hi = np.quantile(means,[.025,.975])
                        out.append(dict(system=system,variant=v,reference=ref,metric=metric,
                                        delta=diff.mean(),low=lo,high=hi))
        write(path/"paired.csv",out)



if __name__ == "__main__":
    run()
