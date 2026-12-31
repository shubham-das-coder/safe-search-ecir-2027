"""Descriptive paired intervals resampling the 77 target intents."""
import csv
import numpy as np
from .exp27_29 import ROOT, write, bank


def run():
    for i in (27, 28, 29):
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

