"""Matched differences and pointwise cluster intervals."""

import csv
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from .exp25 import *


def load(i, name):
    with (output(i) / (name + ".csv")).open(encoding="utf8") as f:
        return list(csv.DictReader(f))


def figure(i):
    out = output(i)
    rows = [r for r in load(i, "summary") if r["scope"] == "pooled"]
    tests = load(i, "paired")
    groups = list(dict.fromkeys(r["group"] for r in rows))
    fig, axes = plt.subplots(
        len(groups),
        1,
        figsize=(7, 2.65 * len(groups)),
        squeeze=False,
        layout="constrained",
    )
    tex = []
    md = [
        f"# Experiment {i} · "
        + {
            21: "Adaptive depth",
            22: "Feedback transfer",
            23: "Method comparisons",
            24: "Frozen evaluation",
            25: "Failure analysis",
        }[i],
        "",
        "[Protocol and limitations](../ADAPTIVE.md) · [All metrics](summary.csv) · [Paired tests](paired.csv) · [Table](success.tex) · [Timing](latency.csv)",
        "",
        "![Adaptive differences](comparison.png)",
        "",
    ]
    shifts = []
    for j, sp in enumerate(groups):
        metric = "mrr10" if sp in ["external", "unseen"] else "success"
        title = "MRR@10" if metric == "mrr10" else "Joint Success@10"
        g = {(r["variant"], r["system"]): r for r in rows if r["group"] == sp}
        n = g["adaptive", "bm25"]["n"]
        tex.extend(
            [
                f"% {sp} {title} (n={n})",
                r"\begin{tabular}{lrrrr}",
                r"Method & BM25 & E5 & BGE & Hybrid \\",
                r"\hline",
            ]
        )
        md.extend(
            [
                f"## {sp.capitalize()} · {title} (%) · {n} queries",
                "",
                "Method | BM25 | E5 | BGE | Hybrid",
                "---|---:|---:|---:|---:",
            ]
        )
        for v in dict.fromkeys(v for v, m in g):
            vals = [f"{100*float(g[v,m][metric]):.2f}" for m in C["systems"]]
            tex.append(" & ".join([v.replace("_", r"\_"), *vals]) + r" \\")
            md.append(" | ".join([v, *vals]))
        tex.append(r"\end{tabular}")
        ax = axes[j, 0]
        names = (
            ["alone", "top1", "top2", "all"]
            if i != 23
            else ["memory_proxy", "history_proxy", "esens_rules"]
        )
        ax.axvline(0, color=".5", lw=0.8)
        for h, v in enumerate(names):
            for y, m in enumerate(C["systems"]):
                a = g["adaptive", m]
                b = g[v, m]
                delta = 100 * (float(a[metric]) - float(b[metric]))
                t = next(
                    (
                        r
                        for r in tests
                        if r["system"] == m
                        and r["group"] == sp
                        and r["metric"] == metric
                        and r["right"] == v
                    ),
                    None,
                )
                pos = y + 0.17 * (h - 1.5)
                c = ["#205493", "#a54f00", "#008475", "#862e67"][h]
                if t:
                    ax.plot(
                        [100 * float(t[k]) for k in ["low", "high"]],
                        [pos] * 2,
                        color=c,
                        lw=1.2,
                    )
                ax.scatter(delta, pos, label=v if not y else None, s=18, color=c)
        ax.set_yticks(range(4), ["BM25", "E5", "BGE", "Hybrid"])
        ax.set_ylim(3.6, -0.65)
        ax.spines[["top", "right", "left"]].set_visible(False)
        ax.set_xlabel("Adaptive minus comparator (percentage points)")
        ax.set_title(
            f"{sp.capitalize()}   /   {title}   /   n = {n}", loc="left", fontsize=11
        )
        ax.legend(
            ncol=len(names),
            fontsize=8,
            frameon=False,
            loc="lower center",
            bbox_to_anchor=(0.5, 1.17),
        )
        md.extend(
            [
                "",
                "Intervals are pointwise 95% conversation bootstrap intervals. Experiment 21 development points are descriptive. Empty stale and joint fields indicate unavailable judgments.",
                "",
            ]
        )
    for ext in ["pdf", "png"]:
        fig.savefig(out / ("comparison." + ext), dpi=300, bbox_inches="tight")
    plt.close(fig)
    (out / "success.tex").write_text("\n".join(tex) + "\n", encoding="utf8")
    (out / "README.md").write_text("\n".join(md), encoding="utf8")
    if i == 24:
        for m in C["systems"]:
            d = {
                r["group"]: r
                for r in rows
                if r["system"] == m and r["variant"] == "adaptive"
            }
            for a, b in [
                ("test", "development"),
                ("unseen", "test"),
                ("unseen", "development"),
            ]:
                shifts.append(
                    dict(
                        system=m,
                        left=a,
                        right=b,
                        **{
                            z: (
                                float(d[a][z]) - float(d[b][z])
                                if d[a][z] and d[b][z]
                                else None
                            )
                            for z in CORE
                        },
                    )
                )
        write(24, "differences", shifts)
