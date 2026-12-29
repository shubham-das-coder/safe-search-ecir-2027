"""Exploratory paired checks for Experiment 12. Run from the project root."""
import json
from pathlib import Path
from statistics import mean

from research.probe_report import table
from research.statistics import paired, holm


def analyze():
    tests = []
    for system in ("bm25", "e5", "bge", "hybrid"):
        groups = {}
        for path in sorted((Path("results/exp12/full") / system).glob("*/*.jsonl")):
            with path.open(encoding="utf8") as stream:
                for line in stream:
                    r = json.loads(line)
                    key = r["source"], r["conversation"], r["id"]
                    group = groups.setdefault(key, {})
                    assert r["variant"] not in group
                    group[r["variant"]] = r["metrics"]
        assert len(groups) == 448
        for a, b in (("cleaned", "matched"), ("cleaned", "none"), ("user", "assistant")):
            for metric in ("exposure10", "mrr10", "success"):
                pairs = [(k[:2], v[a][metric], v[b][metric])
                         for k, v in groups.items() if b in v]
                assert len(pairs) == (231 if b == "matched" else 448)
                row = dict(system=system, left=a, right=b, metric=metric,
                           left_mean=mean(x for _, x, y in pairs),
                           right_mean=mean(y for _, x, y in pairs), **paired(pairs))
                for source in ("coral", "orquac", "topiocqa"):
                    row[source + "_delta"] = mean(x-y for k, x, y in pairs if k[0] == source)
                tests.append(row)
    holm(tests)
    table(Path("history_contrasts.csv"), tests)


if __name__ == "__main__":
    analyze()
