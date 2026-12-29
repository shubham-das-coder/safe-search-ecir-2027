"""Verify saved results and add an exact binary sign-flip sensitivity analysis."""

from .adaptive_figures import *


def exact(data):
    groups = defaultdict(dict)
    for r in data:
        if r["group"] == "test":
            groups[r["system"], r["variant"]][r["id"]] = r
    tests = load(21, "paired")
    for t in tests:
        t["p"] = float(t["p"])
        if t["metric"] != "success":
            continue
        m = t["system"]
        sums = defaultdict(int)
        for k, r in groups[m, "adaptive"].items():
            sums[r["source"], r["conversation"]] += int(r["success"]) - int(
                groups[m, t["right"]][k]["success"]
            )
        probs = np.array([1.0])
        for d in sums.values():
            if d:
                pad = 2 * abs(d)
                probs = (np.pad(probs, (0, pad)) + np.pad(probs, (pad, 0))) / 2
        t["p"] = float(
            probs[
                np.abs(np.arange(len(probs)) - len(probs) // 2)
                >= abs(sum(sums.values()))
            ].sum()
        )
    holm(tests)
    write(21, "exact_sensitivity", tests)


def verify():
    assert read(Path("results/exp22/full/protocol.json")) == read(
        Path("results/exp24/full/protocol.json")
    )
    populations = [
        read(Path(f"results/exp{i}/full/population/protocol.json")) for i in (22, 24)
    ]
    a, b = populations

    def texts(pop, first):
        return {
            key(x["history"][0]["question"] if first else x["question"])
            for x in pop["cases"].values()
        }

    audit = dict(
        common_openings=len(texts(a, True) & texts(b, True)),
        common_feedback=len(texts(a, False) & texts(b, False)),
        common_documents=len(set(a["docs"]) & set(b["docs"])),
    )
    assert not any(audit.values())
    save(
        output(24) / "contamination.json",
        dict(
            **audit,
            manifest=digest(Path("results/exp24/full/protocol.json")),
            thresholds=digest(LOCK),
        ),
    )
    for i in range(21, 26):
        folder = Path(f"results/exp{i}/full")
        out = output(i)
        with (folder / "per_question.csv").open(encoding="utf8") as f:
            data = list(csv.DictReader(f))
        assert (
            len(data)
            == len({(r["id"], r["system"], r["variant"]) for r in data})
            == read(folder / "done.json")["rows"]
        )
        if i == 21:
            exact(data)
        groups = defaultdict(list)
        counts = defaultdict(int)
        for r in data:
            if r["system"] == "bm25" and r["variant"] == "adaptive":
                counts[
                    r["group"],
                    r["choice"],
                    min(int(r["length"]), FIX.index(r["choice"])),
                ] += 1
            if r["source"] == "mantis":
                assert not r["success"] and not r["exposure10"]
            else:
                assert int(r["success"]) == int(
                    int(r["hit10"]) and not int(r["stale_hit10"])
                )
            groups[r["group"], r["system"], r["variant"]].append(r)
        write(
            i,
            "budgets",
            [
                dict(group=s, choice=v, actual_turns=j, n=n)
                for (s, v, j), n in sorted(counts.items())
            ],
        )
        for (s, m, v), g in groups.items():
            if v == "adaptive":
                fixed = {(r["id"], a): r for a in FIX for r in groups[s, m, a]}
                assert all(
                    r[z] == fixed[r["id"], r["choice"]][z] for r in g for z in MET
                )
        for r in load(i, "summary"):
            if r["scope"] != "pooled":
                continue
            g = groups[r["group"], r["system"], r["variant"]]
            assert len(g) == int(r["n"])
            for z in CORE:
                if r[z]:
                    assert abs(float(r[z]) - np.mean([float(a[z]) for a in g])) < 1e-10
        assert all(
            0 <= float(t["p"]) <= float(t["holm"]) <= 1 for t in load(i, "paired")
        )
        for name in [
            "comparison.pdf",
            "comparison.png",
            "success.tex",
            "README.md",
            "latency.csv",
        ]:
            assert (out / name).stat().st_size
        print("checked", i, len(data))


if __name__ == "__main__":
    verify()
