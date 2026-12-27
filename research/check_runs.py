"""Verify result files against the frozen protocol and paired design."""

from .common import *
from .pipeline import root
from .preprocessing import clean, extract, synthetic
from .evaluation import metrics
import math, sys


def check(mode, systems):
    xs = benchmark("test")
    if mode == "sample":
        xs = stratify(xs, C["sample"])
    labels = {x["id"]: x for x in xs}
    inventory = {}
    for src in C["sources"]:
        docids = {d["doc_id"] for d in corpus(src)}
        data = {k: clean(x) for k, x in labels.items() if x["source"] == src}
        expected = defaultdict(set)
        for k, x in data.items():
            p = extract(x["question"])
            tier = x["tier"]
            if tier == "Correction":
                expected[7].add(k)
                if p.topics:
                    expected[1].add(k)
                    expected[2].add(k)
                    if any(list(synthetic(x["history"], topic)) for topic in p.topics):
                        expected[3].add(k)
            if tier == "Follow-up":
                expected[4].add(k)
            if tier in ["Correction", "Self-repair", "Value revision"]:
                expected[5].add(k)
            if tier.startswith("Return"):
                expected[8].add(k)
        for m in systems:
            for e in [1, 2, 3, 4, 5, 7, 8]:
                path = root(e, mode) / m / src
                assert (path / "done.json").is_file(), str(path)
                seen = defaultdict(set)
                pools = {}
                for file in path.glob("*/*.jsonl"):
                    if e < 6:
                        shared = (
                            root(6, mode)
                            / m
                            / src
                            / (f"exp{e}_" + file.parent.name)
                            / file.name
                        )
                        assert shared.samefile(file) or digest(file) == digest(shared)
                    for r in rows(file):
                        key = r["id"]
                        v = r["variant"]
                        ids = r["ids"]
                        assert key in data and v not in seen[key]
                        assert (
                            r["source"] == src
                            and r["system"] == m
                            and v == file.parent.name
                        )
                        assert len(ids) == len(set(ids)) == len(r["scores"]) == 100
                        assert set(ids) <= docids and all(
                            math.isfinite(z) for z in r["scores"]
                        )
                        assert r["scores"] == sorted(r["scores"], reverse=True)
                        assert metrics(ids, labels[key]) == r["metrics"]
                        if e in [7, 8] and v != "removal_end":
                            assert pools.setdefault(key, set(ids)) == set(ids)
                        if e in [3, 4, 5, 8]:
                            assert data[key]["question"] == r["question"]
                        if e == 4 and v == "implicit":
                            lag = r["meta"]["lag"]
                            hist = data[key]["history"]
                            assert r["history"][-lag][1] == hist[-lag][1]
                            assert (
                                r["history"][len(hist) - lag + 1 :]
                                == hist[len(hist) - lag + 1 :]
                            )
                        seen[key].add(v)
                assert set(seen) == expected[e], (
                    m,
                    src,
                    e,
                    len(seen),
                    len(expected[e]),
                )
                assert all(
                    len(g)
                    in {1: [2, 3], 2: [4], 3: [4], 4: [1, 3], 5: [1], 7: [7], 8: [3]}[e]
                    for g in seen.values()
                )
                inventory[f"{m}/{src}/{e}"] = dict(
                    questions=len(seen), rankings=sum(map(len, seen.values()))
                )
    save(Path("results") / mode / "verified.json", inventory)
    print(
        mode,
        systems,
        sum(v["rankings"] for v in inventory.values()),
        "rankings verified, excluding reused exp06 files",
    )


if __name__ == "__main__":
    check(sys.argv[1], sys.argv[2:] or C["systems"])
