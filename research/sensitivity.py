"""Post-hoc sensitivity analysis of Experiment 7. No weight selection."""

from collections import defaultdict
import numpy as np
from .common import Path, C, rows, benchmark
from .retrieval import rank, norm
from .evaluation import metrics
from .paper_metrics import OUT, aggregate, table


def aligned(r, ids):
    lookup = dict(zip(r["ids"], r["scores"]))
    assert len(lookup) == len(ids) == 100
    return np.array([lookup[d] for d in ids])


def analyze():
    gold = {x["id"]: x for x in benchmark("test")}
    records = []
    for system in C["systems"]:
        stats = defaultdict(list)
        for src in C["sources"]:
            by_id = defaultdict(dict)
            for v in ["original", "removal_pool", "esens_rules", "fixed", "proposed"]:
                for path in sorted(
                    Path(f"results/exp07/full/{system}/{src}/{v}").glob("*.jsonl")
                ):
                    for r in rows(path):
                        if r["meta"]["rejected"]:
                            by_id[r["id"]][v] = r
            for k, g in by_id.items():
                orig = g["original"]
                ids = orig["ids"]
                pos = aligned(g["removal_pool"], ids)
                meta = orig["meta"]
                risk = (norm(orig["scores"]) - aligned(g["esens_rules"], ids)) / meta[
                    "beta"
                ]
                assert risk.min() > -1e-6 and risk.max() < 1 + 1e-6
                for arm, h in [("fixed", 1.0), ("proposed", meta["H_max"])]:
                    assert np.allclose(
                        pos - meta["weight"] * h * risk, aligned(g[arm], ids), atol=1e-7
                    )
                    for j in range(11):
                        # Round to stabilize ties after algebraically recovering the penalty.
                        order = rank(np.round(pos - j / 10 * h * risk, 12))
                        m = metrics([ids[i] for i in order], gold[k])
                        m["success"] = int(m["hit10"] and not m["stale_hit10"])
                        stats[arm, j].append(m)
        for (arm, j), group in stats.items():
            assert len(group) == 448
            records.append(
                dict(system=system, arm=arm, weight=j / 10, **aggregate(group))
            )
        print(system, flush=True)
    OUT.mkdir(parents=True, exist_ok=True)
    table(OUT / "sensitivity.csv", records)


if __name__ == "__main__":
    analyze()
