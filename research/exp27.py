"""Experiment 27. Run with python -m research.exp27."""
import csv
from pathlib import Path
from time import perf_counter
import numpy as np
from .exp19 import bank, BANK
from .exp26 import route, LOCK
from .extraction import extract
from .sweep import freeze, selector, search, rankings, evaluate, read, save, turns

MODEL = Path("models/google/flan-t5-small")
ROOT = Path("results/exp27/full")
SRC = "banking77"


def plans_for(data):
    model = selector()
    limits = read(LOCK)["best"]["limits"]
    plans, timings = {}, {}
    for x in data:
        k = x["id"]
        plans[k], timings[k] = {}, {}
        target, wrong = x["intended"], x["rejected"][0]
        variants = dict(original=x)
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
        plans[k]["alone"] = x["question"]
    return plans, timings


def run():
    docs, data = bank()
    freeze(ROOT, [__file__, LOCK, "research/exp19.py", "research/exp21.py",
                  "research/exp26.py", BANK/"train.csv", BANK/"test.csv"])
    cache = ROOT/"selection.json"
    if not cache.exists():
        save(cache, plans_for(data))
    plans, timings = read(cache)
    rewrite(data, plans, timings)
    search(ROOT, SRC, plans, docs)
    report(data, timings, len(docs))
    paired_report()


def rewrite(data, plans, timings):
    import torch
    from transformers import AutoTokenizer, AutoModelForSeq2SeqLM
    freeze(ROOT/"generation", [__file__, *MODEL.glob("*")])
    tok = AutoTokenizer.from_pretrained(MODEL, local_files_only=True)
    tok.truncation_side = "left"
    model = AutoModelForSeq2SeqLM.from_pretrained(MODEL, local_files_only=True).eval().to(
        "cuda" if torch.cuda.is_available() else "cpu")
    for x in data:
        k = x["id"]
        path = ROOT/"generation"/(k+".json")
        if not path.exists():
            start = perf_counter()
            prompt = ("Rewrite the final request as a standalone search query. Exclude the rejected topic.\n"
                      + "\n".join(turns(x["history"])) + "\nFinal request: " + x["question"] + "\nQuery:")
            batch = tok(prompt, truncation=True, max_length=512, return_tensors="pt").to(model.device)
            with torch.inference_mode():
                out = model.generate(**batch, max_new_tokens=48, do_sample=False, num_beams=1)
            q = tok.decode(out[0], skip_special_tokens=True).strip()
            save(path, dict(query=q, ms=1000*(perf_counter()-start)))
        result = read(path)
        plans[k]["flan"] = result["query"] or x["question"]
        timings[k]["flan"] = result["ms"]


def write(path, rows):
    path.parent.mkdir(exist_ok=True, parents=True)
    with path.open("w", newline="", encoding="utf8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)


def report(data, timings, n):
    rows = {27: []}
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
            rows[27].append(row)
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
    for i in (27,):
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
