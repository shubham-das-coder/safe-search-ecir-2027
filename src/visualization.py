import matplotlib

from .common import METHODS, TIERS, D, R, read, rows
from .evaluation import METRICS

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

plt.rcParams.update(
    {
        "font.size": 9,
        "pdf.fonttype": 42,
        "axes.spines.top": False,
        "axes.spines.right": False,
        "axes.axisbelow": True,
    }
)
COLORS = ["#536579", "#C45719", "#4276AD", "#007961"]


def export(fig, p):
    for ext in ("pdf", "png"):
        fig.savefig(str(p) + "." + ext, dpi=350, bbox_inches="tight")
    plt.close(fig)


def data_plot():
    stats = read(R / "dataset_statistics.json")
    labels = list(stats["dev"]["tiers"])
    fig, axes = plt.subplots(2, 3, figsize=(12, 6), layout="constrained")
    for i, s in enumerate(["train", "dev", "test"]):
        ax = axes[0, i]
        v = [stats[s]["tiers"][label] for label in labels]
        ax.bar_label(ax.barh(labels, v, color=COLORS[i]), padding=3)
        ax.set_xlim(0, max(v) * 1.25)
        ax.set_title(s.capitalize() + " queries")
        h = [len(r["history"]) + 1 for r in rows(D / (s + ".jsonl"))]
        axes[1, i].hist(
            h, bins=np.arange(0.5, max(h) + 1.6), color=COLORS[i], rwidth=0.88
        )
        axes[1, i].set(xlabel="Conversation length (turns)", ylabel="Queries")
    export(fig, R / "dataset")


def plots(out, s, d, t):
    tiers = [a for a in TIERS if any(r["tier"] == a for r in s)]
    methods = list(dict.fromkeys(r["method"] for r in s))
    tex = [
        r"\begin{tabular}{llrrrrrr}",
        r"\hline",
        r"Tier & Method & Stale & Gold & Joint gold & Before & MRR & Safe \\",
        r"\hline",
    ]
    for tier in tiers:
        for method in methods:
            cells = [
                ("---" if r["value"] is None else format(r["value"], ".3f"))
                for r in s
                if r["tier"] == tier and r["method"] == method
            ]
            tex.append(" & ".join([tier, method.replace("_", r"\_")] + cells) + r" \\")
    (out / "results.tex").write_text(
        "\n".join(tex + [r"\hline", r"\end{tabular}"]), encoding="utf8"
    )
    for paired, table in [(False, s), (True, d)]:
        if not table:
            continue
        fig, axes = plt.subplots(2, 3, figsize=(12, 6), layout="constrained")
        key = "baseline" if paired else "method"
        names = list(dict.fromkeys(r[key] for r in table))
        for ax, k in zip(axes.flat, METRICS):
            for i, name in enumerate(names):
                a = [r for r in table if r[key] == name and r["metric"] == k]
                x = np.arange(len(tiers)) + (i - (len(names) - 1) / 2) * 0.8 / len(
                    names
                )
                style = dict(
                    label=name.replace("_", " "), color=COLORS[METHODS.index(name)]
                )
                if paired:
                    ax.plot([], [], "o", **style)
                    for j, r in enumerate(a):
                        if r["improvement"] is not None:
                            ax.vlines(x[j], r["low"], r["high"], color=style["color"])
                            ax.scatter(
                                x[j], r["improvement"], color=style["color"], s=22
                            )
                else:
                    ax.bar(
                        x,
                        [np.nan if r["value"] is None else r["value"] for r in a],
                        width=0.76 / len(names),
                        **style,
                    )
            ax.set_xticks(range(len(tiers)), tiers, rotation=12)
            ax.set_title(k + ("" if k == "MRR@10" else (" (pp)" if paired else " (%)")))
            ax.axhline(0, color="0.4", lw=0.7)
            ax.grid(axis="y", alpha=0.25)
        fig.legend(
            *axes.flat[0].get_legend_handles_labels(),
            loc="outside lower center",
            ncol=len(names),
        )
        fig.suptitle(
            "Correction-aware improvement over each baseline · 95% intervals"
            if paired
            else "Retrieval by tier and method"
        )
        export(fig, out / ("paired" if paired else "performance"))
    if t:
        fig, ax = plt.subplots(figsize=(8, max(3, len(t) * 0.55)), layout="constrained")
        for i, k in enumerate(
            ("stale_removed", "stale_introduced", "gold_gained", "gold_lost")
        ):
            ax.barh(
                np.arange(len(t)) + (i - 1.5) * 0.2,
                [r[k] for r in t],
                height=0.18,
                label=k.replace("_", " "),
                color=COLORS[i],
            )
        ax.set_yticks(
            range(len(t)),
            [r["tier"] + " / " + r["baseline"].replace("_", " ") for r in t],
        )
        ax.set_xlabel("Queries changing status at rank 5")
        fig.legend(loc="outside lower center", ncol=4)
        export(fig, out / "transitions")
