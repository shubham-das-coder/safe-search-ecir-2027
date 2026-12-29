"""Run after the original study and transfer study."""

import sys, subprocess, csv
from .exp25 import *
from . import exp21, exp24


def collect(extra=True):
    data = []
    for sp in ["development", "test", "train", "external", "unseen"]:
        print("reading", sp, flush=True)
        if sp in ["external", "unseen"]:
            path = Path(
                "results/exp22/full" if sp == "external" else "results/exp24/full"
            )
            if not (path / "done.json").exists():
                continue
            pop = read(path / "population/protocol.json")
            xs = pop["cases"]
            paths = [path]
        elif sp == "development":
            xs = {x["id"]: x for x in development()}
            paths = [DEV, ROOT / "development"]
        else:
            xs = {x["id"]: x for s, x in population() if s == sp}
            paths = [TEST]
        scores = read(paths[0] / "turn_scores.json")
        for src in sorted({x["source"] for x in xs.values()}):
            ids = (
                list(range(len(pop["docs"])))
                if src == "mantis"
                else [x["doc_id"] for x in corpus(src)]
            )
            result = list(assess(xs, scores, src, ids, paths))
            d = {(m, k): g for m, k, g, *_ in result}
            if sp == "test" and extra:
                enrich(src, xs, d, scores, ids)
            assert len(d) == 4 * sum(x["source"] == src for x in xs.values())
            for m, k, g, choice, f, ms in result:
                x = xs[k]
                for v, a in g.items():
                    data.append(
                        dict(
                            id=k,
                            source=src,
                            system=m,
                            variant=v,
                            group=sp,
                            conversation=x["conversation_id"],
                            choice=choice,
                            decision_ms=ms,
                            **f,
                            **{z: a[z] for z in MET},
                            **diagnose(x, g, v, choice),
                        )
                    )
    return data


def report(i, data):
    folder = Path(f"results/exp{i}/full")
    folder.mkdir(parents=True, exist_ok=True)
    common = FIX + ["all", "recent2", "adaptive"]
    labels = {
        21: ["development", "test"],
        22: ["external"],
        23: ["test"],
        24: ["development", "test", "unseen"],
        25: ["test", "train", "external", "unseen"],
    }[i]
    variants = {
        23: common + ["memory_proxy", "history_proxy", "esens_rules"],
        24: common,
        25: common,
    }.get(i)
    items = [
        r
        for r in data
        if r["group"] in labels
        and (
            r["variant"] in variants
            if variants
            else not r["variant"].endswith("_proxy")
        )
    ]
    if i == 25:
        failures(items)
    table(folder / "per_question.csv", items)
    summary = []
    tests = []
    for sp in labels:
        for m in C["systems"]:
            arms = defaultdict(dict)
            for r in items:
                if r["group"] == sp and r["system"] == m:
                    arms[r["variant"]][r["id"]] = r
            base = arms["adaptive"]
            assert base and (not variants or set(arms) == set(variants))
            for v, g in arms.items():
                assert g.keys() == base.keys(), (v, len(g), len(base))
                for src in ["pooled", *sorted({r["source"] for r in g.values()})]:
                    rs = [
                        r for r in g.values() if src == "pooled" or r["source"] == src
                    ]
                    if src != "pooled" and len(rs) == len(g):
                        continue
                    summary.append(
                        dict(
                            group=sp,
                            system=m,
                            scope=src,
                            variant=v,
                            n=len(rs),
                            labelled=sum(r["success"] != None for r in rs),
                            **{z: avg(rs, z) for z in MET},
                        )
                    )
                if v == "adaptive" or (i == 21 and sp == "development"):
                    continue
                for z in CORE:
                    pairs = [
                        ((r["source"], r["conversation"]), base[k][z], r[z])
                        for k, r in g.items()
                        if r[z] != None
                    ]
                    if pairs:
                        tests.append(
                            dict(
                                group=sp,
                                system=m,
                                left="adaptive",
                                right=v,
                                metric=z,
                                left_mean=avg(base.values(), z),
                                right_mean=avg(g.values(), z),
                                **paired(pairs),
                            )
                        )
        holm([t for t in tests if t["group"] == sp])
    write(i, "summary", summary)
    write(i, "paired", tests)
    save(folder / "done.json", dict(rows=len(items)))
    save(
        output(i) / "verified.json",
        dict(per_question_rows=len(items), tests=len(tests), groups=labels),
    )
    print("verified", i, len(items), flush=True)


def main():
    if "--report" not in sys.argv:
        for args in [["unittest", "discover"], ["research.smoke"]]:
            subprocess.run([sys.executable, "-X", "utf8", "-m", *args], check=True)
        exp21.run()
        exp24.run_locked()
    from .adaptive_figures import figure
    from .adaptive_latency import profile

    selected = list(map(int, sys.argv[2:] or range(21, 26)))
    data = collect(bool({21, 23}.intersection(selected)))
    for i in selected:
        report(i, data)
        figure(i)
        if i == 25:
            from .adaptive_failures import plot

            plot()
    if len(selected) == 5:
        profile()
        from .adaptive_verify import verify

        verify()


if __name__ == "__main__":
    main()
