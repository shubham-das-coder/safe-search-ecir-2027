"""Summarize completed shards. A missing checkpoint is never a success."""

import csv
import json
from collections import defaultdict
from statistics import mean
from .common import rows
from .statistics import paired, holm
from .exp09 import LAGS


def table(path, records):
    if not records:
        raise ValueError(f"No rows for {path}")
    with path.open("w", encoding="utf8", newline="") as f:
        w = csv.DictWriter(
            f, fieldnames=list(dict.fromkeys(k for r in records for k in r))
        )
        w.writeheader()
        w.writerows(records)


def trajectory(seq):
    successes = [i for i, r in enumerate(seq) if r["success"]]
    first = successes[0] if successes else None
    return dict(
        first=first,
        unrecovered=int(first is None),
        relapse=(
            int(any(r["stale_hit10"] for r in seq[first + 1 :]))
            if first is not None and first < len(seq) - 1
            else None
        ),
        cumulative=sum(r["exposure10"] for r in seq),
    )


def average(values):
    valid = [v for v in values if v is not None]
    return mean(valid) if valid else None


def comparisons_for(exp, variants):
    if exp == 9:
        return [("lag10", "lag1")]
    if exp == 11:
        return [(f"restore_{n}", f"ordinary_{n}") for n in (1, 3, 5, 10)]
    if exp == 15:
        return [(f"repeat{n}", f"control{n}") for n in (2, 3, 5)]
    if exp == 16:
        return [("selective", v) for v in variants if v != "selective"]
    reference = {12: "full", 13: "explicit"}.get(exp)
    return [(v, reference) for v in variants if v != reference] if reference else []


def compare(root, exp, observations):
    tests = []
    for system, groups in observations.items():
        for a, b in comparisons_for(exp, sorted(groups)):
            left, right = groups.get(a, {}), groups.get(b, {})
            for metric in ("mrr10", "exposure10", "success"):
                pairs = [
                    (k[:2], v[metric], right[k][metric])
                    for k, v in left.items()
                    if k in right
                    and v.get(metric) is not None
                    and right[k].get(metric) is not None
                ]
                if pairs:
                    tests.append(
                        dict(
                            system=system,
                            contrast=f"{a} minus {b}",
                            metric=metric,
                            **paired(pairs),
                        )
                    )
    if tests:
        holm(tests)
        table(root / "paired.csv", tests)
    return tests


def draw(root, stats, tests, exp):
    from .visualization import plots, plt

    plots(root, [dict(r, group=r["scope"]) for r in stats], tests)
    if exp != 9:
        return
    fig, axes = plt.subplots(1, 2, figsize=(9, 3.4), constrained_layout=True)
    for ax, key, label in zip(
        axes,
        ["success", "exposure10"],
        ["Successful correction (%)", "Stale results in top 10 (%)"],
    ):
        for model in sorted({r["system"] for r in stats}):
            values = {
                r["variant"]: r[key]
                for r in stats
                if r["system"] == model and r["scope"] == "pooled"
            }
            ax.plot(
                LAGS,
                [100 * values[f"lag{t}"] for t in LAGS],
                marker="o",
                label=model.upper(),
            )
        ax.set(xticks=LAGS, xlabel="Turns after correction", ylabel=label)
        ax.set_ylim(bottom=0)
        ax.grid(axis="y", alpha=0.2)
    axes[1].legend(fontsize=8)
    fig.suptitle(
        "Same-request probes" if "reviewed" not in root.parts else "Reviewed follow-ups"
    )
    for ext in ("png", "pdf"):
        fig.savefig(root / ("persistence." + ext), dpi=300)
    plt.close(fig)


def report(root, exp):
    grouped = defaultdict(list)
    series = defaultdict(dict)
    observations = defaultdict(lambda: defaultdict(dict))
    for done in sorted(root.glob("*/*/done.json")):
        folder = done.parent
        count = 0
        for path in sorted(folder.glob("*.jsonl")):
            for r in rows(path):
                count += 1
                m = r["metrics"]
                system, src, v = r["system"], r["source"], r["variant"]
                observations[system][v][src, r["conversation"], r["id"]] = m
                for scope in [src, "pooled"]:
                    grouped[system, scope, v].append(m)
                if exp in [9, 15]:
                    arm = r["meta"].get("arm", "probe")
                    key = (system, arm, src, r["conversation"], r["id"])
                    t = r["meta"]["lag" if exp == 9 else "attempt"]
                    if t in series[key]:
                        raise ValueError("Duplicate checkpoint")
                    series[key][t] = m
        if count != json.loads(done.read_text())["n"]:
            raise ValueError(f"Incomplete shard {folder}")
    stats = []
    for (model, scope, v), ms in sorted(grouped.items()):
        stats.append(
            dict(
                system=model,
                scope=scope,
                variant=v,
                n=len(ms),
                **{
                    k: average([m.get(k) for m in ms])
                    for k in sorted(set().union(*(m.keys() for m in ms)))
                },
            )
        )
    table(root / "summary.csv", stats)
    tests = compare(root, exp, observations)
    draw(root, stats, tests, exp)
    if not series:
        return
    times = LAGS if exp == 9 else (1, 2, 3, 5)
    trajectories = []
    groups = defaultdict(list)
    comparisons = defaultdict(list)
    for (system, arm, src, conv, qid), by_time in series.items():
        seq = [by_time[t] for t in times]
        if any(r["success"] is None for r in seq):
            continue
        result = trajectory(seq)
        i = result.pop("first")
        result["first_observed"] = times[i] if i is not None else None
        trajectories.append(dict(system=system, arm=arm, source=src, id=qid, **result))
        groups[system, arm].append(result)
        for metric in ("exposure10", "mrr10", "success"):
            comparisons[system, arm, metric].append(
                ((src, conv), seq[-1][metric], seq[0][metric])
            )
    table(root / "trajectories.csv", trajectories)
    summary = []
    for (system, arm), rs in groups.items():
        summary.append(
            dict(
                system=system,
                arm=arm,
                n=len(rs),
                relapse_eligible=sum(r["relapse"] is not None for r in rs),
                **{k: average([r[k] for r in rs]) for k in rs[0]},
            )
        )
    table(root / "recovery.csv", summary)
    tests = [
        dict(system=s, arm=a, metric=m, **paired(p))
        for (s, a, m), p in comparisons.items()
    ]
    holm(tests)
    table(root / "last_minus_first.csv", tests)
