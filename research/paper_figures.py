"""Publication figures. Run after paper_metrics, sensitivity and report17."""

import csv
from pathlib import Path
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import PercentFormatter, MaxNLocator
from .common import C

OUT = Path("paper/figures")
COLOR = ["#2063A3", "#00836B", "#AB4A24", "#7551A1"]
LABEL = ["BM25", "E5", "BGE", "Hybrid"]
plt.rcParams.update(
    {
        "font.size": 9,
        "axes.spines.top": False,
        "axes.spines.right": False,
        "axes.edgecolor": "#9BA9AD",
        "axes.labelcolor": "#203848",
        "text.color": "#203848",
        "axes.titleweight": "bold",
        "pdf.fonttype": 42,
    }
)


def read(name):
    with open("paper/tables/" + name + ".csv", encoding="utf8") as f:
        return list(csv.DictReader(f))


def finish(fig, name):
    OUT.mkdir(parents=True, exist_ok=True)
    for ext in ["pdf", "png"]:
        fig.savefig(OUT / f"{name}.{ext}", dpi=240, bbox_inches="tight")
    plt.close(fig)


def history():
    data = read("tests")
    fig, axes = plt.subplots(
        1, 3, figsize=(9.2, 2.8), layout="constrained", sharey=True
    )
    for ax, (i, m, name, title) in zip(
        axes,
        [
            (
                "2",
                "exposure10",
                "history interaction",
                "History interaction\nΔ stale exposure",
            ),
            (
                "12",
                "exposure10",
                "cleaned - matched",
                "Targeted vs equal length\nΔ stale exposure",
            ),
            (
                "12",
                "success",
                "cleaned - none",
                "Targeted vs no history\nΔ joint success",
            ),
        ],
    ):
        ax.axvline(0, color="#78909A", ls=":", lw=1.2)
        for j, s in enumerate(C["systems"]):
            r = next(
                r
                for r in data
                if (r["system"], r["exp"], r["metric"], r["contrast"])
                == (s, i, m, name)
            )
            d, l, h = [100 * float(r[k]) for k in ("delta", "low", "high")]
            ax.errorbar(
                d,
                3 - j,
                xerr=[[d - l], [h - d]],
                fmt="o",
                color=COLOR[j],
                capsize=3,
                lw=1.7,
            )
        ax.set(
            yticks=range(4),
            yticklabels=LABEL[::-1],
            xlabel="Percentage points",
            title=title,
            ylim=(-0.6, 3.6),
        )
        ax.xaxis.set_major_locator(MaxNLocator(5))
    finish(fig, "history")


def recovery():
    curves = read("recovery")
    data = {
        (r["system"], r["metric"]): float(r["average"])
        for r in read("trajectories")
        if r["exp"] == "9"
    }
    fig, (ax, bx) = plt.subplots(
        1, 2, figsize=(9.1, 3.5), layout="constrained", width_ratios=[1.15, 1]
    )
    for j, s in enumerate(C["systems"]):
        a, b, c = [data[s, k] for k in ["never_gold", "gold_always_mixed", "initial"]]
        start = 0
        for v, color, label in zip(
            [a, b, 1 - a - b - c, c],
            ["#BFCBD3", "#BC5632", "#62B6A8", "#14685C"],
            [
                "No gold ever",
                "Gold only with stale",
                "Later success",
                "Initial success",
            ],
        ):
            ax.barh(
                3 - j,
                v,
                left=start,
                height=0.6,
                color=color,
                label=label if not j else None,
            )
            start += v
        sub = [r for r in curves if r["system"] == s and r["exp"] == "9"]
        bx.plot(
            [0] + [int(r["time"]) for r in sub],
            [0] + [int(r["recovered"]) / int(r["initial_failures"]) for r in sub],
            label=LABEL[j],
            color=COLOR[j],
            marker=["o", "s", "^", "D"][j],
            ms=4,
        )
    ax.set(
        yticks=range(4),
        yticklabels=LABEL[::-1],
        xlim=(0, 1),
        title="Outcomes across 1,239 corrections",
    )
    ax.xaxis.set_major_formatter(PercentFormatter(1, 0))
    ax.legend(
        frameon=False,
        ncol=2,
        loc="upper center",
        bbox_to_anchor=(0.5, -0.13),
        fontsize=8,
    )
    bx.set(
        xticks=[0, 1, 2, 3, 5, 10],
        xlabel="Synthetic follow-up turn",
        title="Recovery among initial failures",
        ylim=(0, 0.085),
    )
    bx.yaxis.set_major_formatter(PercentFormatter(1, 0))
    bx.legend(frameon=False, ncol=2, fontsize=8)
    finish(fig, "recovery")


def sensitivity():
    data = read("sensitivity")
    fig, axes = plt.subplots(1, 4, figsize=(10.2, 2.7), layout="constrained")
    for j, (s, ax) in enumerate(zip(C["systems"], axes)):
        for k, arm in enumerate(["fixed", "proposed"]):
            sub = [r for r in data if r["system"] == s and r["arm"] == arm]
            ax.plot(
                [float(r["exposure10"]) for r in sub],
                [float(r["mrr10"]) for r in sub],
                color=COLOR[k],
                marker=["o", "^"][k],
                markersize=3,
                label=["Fixed", "History-aware"][k],
            )
        ax.set(title=LABEL[j], xlabel="Stale exposure")
        ax.xaxis.set_major_formatter(PercentFormatter(1, 0))
        ax.xaxis.set_major_locator(MaxNLocator(4))
        if not j:
            ax.set_ylabel("MRR@10")
            ax.legend(frameon=False, fontsize=7)
    finish(fig, "penalty")


def compare():
    data = read("exp17")
    names = {
        "full": "Full history",
        "canard": "T5-CANARD",
        "ce_top2": "Learned top two",
        "rewrite": "Intent alone",
        "cleaned": "Filtered history",
        "cleaned_intent": "Filtered + intent",
        "combined": "Filtered + intent + penalty",
    }
    fig, axes = plt.subplots(1, 3, figsize=(10, 3.8), layout="constrained", sharey=True)
    for ax, (m, title) in zip(
        axes,
        [
            ("mrr10", "MRR@10"),
            ("exposure10", "Stale exposure@10"),
            ("success", "Joint success@10"),
        ],
    ):
        for j, s in enumerate(C["systems"]):
            selected = {
                r["variant"]: float(r[m])
                for r in data
                if r["system"] == s and r["scope"] == "pooled" and r["split"] == "test"
            }
            ax.scatter(
                [selected[k] for k in names],
                [6 - i + (j - 1.5) * 0.135 for i in range(7)],
                color=COLOR[j],
                marker=["o", "s", "^", "D"][j],
                s=23,
                label=LABEL[j],
            )
        ax.set(
            yticks=list(range(7)), yticklabels=list(names.values())[::-1], title=title
        )
        ax.set_xlim(left=0)
        ax.grid(axis="x", alpha=0.22)
        if m != "mrr10":
            ax.xaxis.set_major_formatter(PercentFormatter(1, 0))
    axes[1].legend(
        loc="upper center", bbox_to_anchor=(0.5, -0.12), ncol=4, frameon=False
    )
    finish(fig, "retrieval")


if __name__ == "__main__":
    history()
    recovery()
    sensitivity()
    if Path("paper/tables/exp17.csv").exists():
        compare()
