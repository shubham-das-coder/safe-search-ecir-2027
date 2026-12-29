"""Build shareable tables, diagrams and machine-readable output inventories."""

import csv
from pathlib import Path
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from .common import C, save, digest
from .paper_figures import LABEL, COLOR
from .transfer_report import output, ARMS


def read(i, file):
    with open(output(i) / (file + ".csv"), encoding="utf8") as f:
        return list(csv.DictReader(f))


def report(i):
    out = output(i)
    data = read(i, "summary")
    keys = {
        (r["group"], r["variant"], r["system"]): r
        for r in data
        if r["scope"] == "pooled"
    }
    tests = read(i, "paired")
    views = {
        18: [
            ("test", "Parsed test corrections"),
            ("test_long", "More than five historical turns"),
            ("train", "Screened replication"),
        ],
        19: [
            ("external", "Constructed BANKING77 cases"),
            ("development", "Screened ConvRevise development cases"),
        ],
        20: [
            ("test", "All ConvRevise test corrections"),
            ("additional", "Additional cases accepted by the semantic fallback"),
            ("external", "Constructed BANKING77 cases"),
            ("wrong_span", "Incorrect intended span among accepted external cases"),
        ],
    }[i]
    orders = {
        18: ["alone", "recent2"] + ARMS,
        19: [
            "alone",
            "intent_only",
            "recent2",
            "raw_top2",
            *ARMS,
            "rule_policy",
            "oracle_top2",
            "oracle_alone",
        ],
        20: [
            "all",
            "rule",
            "position",
            "semantic",
            "augmented",
            "raw_top2",
            "augmented_raw_fallback",
            "oracle_top2",
            "oracle_alone",
        ],
    }[i]
    lines = [
        f"# Experiment {i} results",
        "",
        "[Protocol and interpretation](../TRANSFER.md) · [Full summary](summary.csv) · [Paired inference](paired.csv)",
        "",
        "Cells report **joint success (%) / MRR / stale exposure (%)** at rank ten. Joint success requires at least one gold passage and no labelled stale passage. Lower exposure is better.",
        "",
        "![Joint success](comparison.png)",
        "",
    ]
    if i == 20:
        lines += [
            "[Coverage by dataset and source](coverage.csv) · [External span scores](span_quality.csv)",
            "",
        ]
    if i == 19:
        lines += [
            "[Source shift](source_shift.csv) · [Source decomposition](decomposition.csv)",
            "",
        ]
    if i == 18:
        lines += [
            "[Held-out sources](source_holdout.csv) · [Turn budgets](turns.csv) · [Replication checks](agreement.csv)",
            "",
        ]
    tex = []
    for group, title in views:
        arms = [v for v in orders if (group, v, "bm25") in keys]
        if not arms:
            continue
        n = keys[group, arms[0], "bm25"]["n"]
        lines += [
            "## " + title + f" · n = {n}",
            "",
            "| Method | BM25 | E5 | BGE | Hybrid |",
            "|---|---:|---:|---:|---:|",
        ]
        tex.extend(
            [
                "% " + title + f" (n={n})",
                r"\begin{tabular}{lrrrr}",
                r"Method & BM25 & E5 & BGE & Hybrid \\",
                r"\hline",
            ]
        )
        for v in arms:
            cells = []
            values = []
            for s in C["systems"]:
                r = keys[group, v, s]
                assert r["n"] == n
                c, m, e = [float(r[t]) for t in ["success", "mrr10", "exposure10"]]
                cells.append(f"{100*c:.1f} / {m:.3f} / {100*e:.1f}")
                values.append(f"{100*c:.1f}")
            lines.append("| " + " | ".join([v, *cells]) + " |")
            tex.append(" & ".join([v.replace("_", r"\_"), *values]) + r" \\")
        tex.extend([r"\hline", r"\end{tabular}", ""])
        contrasts = [
            r for r in tests if r["group"] == group and r["metric"] == "success"
        ]
        lines.append("")
        if contrasts:
            lines += [
                "### Joint success difference in percentage points",
                "",
                "Left minus right. Brackets show pointwise 95% cluster bootstrap intervals. An asterisk marks Holm-adjusted p below 0.05.",
                "",
                "| Comparison | BM25 | E5 | BGE | Hybrid |",
                "|---|---:|---:|---:|---:|",
            ]
            for a, b in dict.fromkeys((r["left"], r["right"]) for r in contrasts):
                cells = []
                for s in C["systems"]:
                    r = next(
                        r
                        for r in contrasts
                        if r["system"] == s and r["left"] == a and r["right"] == b
                    )
                    d, l, h = [100 * float(r[k]) for k in ["delta", "low", "high"]]
                    cells.append(
                        f"{d:+.1f} [{l:+.1f}, {h:+.1f}]"
                        + ("∗" if float(r["holm"]) < 0.05 else "")
                    )
                lines.append("| " + " | ".join([a + " − " + b, *cells]) + " |")
            lines.append("")
    (out / "README.md").write_text("\n".join(lines) + "\n", encoding="utf8")
    (out / "success.tex").write_text("\n".join(tex) + "\n", encoding="utf8")
    panels = {
        18: [("test", "Test · 448"), ("train", "Replication · 73")],
        19: [
            ("development", "ConvRevise development"),
            ("external", "BANKING77 constructed cases"),
        ],
        20: [("test", "ConvRevise test"), ("external", "BANKING77 constructed cases")],
    }[i]
    show = {
        18: ARMS,
        19: ["all", "recent2", "top2", "alone", "intent_only"],
        20: [
            "all",
            "rule",
            "position",
            "semantic",
            "augmented",
            "raw_top2",
            "augmented_raw_fallback",
        ],
    }[i]
    labels = {
        "all": "All turns",
        "recent2": "Two recent",
        "top2": "Top 2",
        "top1": "Top 1",
        "top3": "Top 3",
        "top5": "Top 5",
        "alone": "Query only",
        "intent_only": "Intent only",
        "rule": "Frozen rule",
        "position": "Position",
        "semantic": "NLI",
        "augmented": "Rule + NLI",
        "raw_top2": "Raw top 2",
        "augmented_raw_fallback": "Rule + NLI + raw",
    }
    fig, axes = plt.subplots(1, 2, figsize=(9, 3.7), sharey=True, layout="constrained")
    upper = max(
        100 * float(keys[g, v, s]["success"])
        for g, _ in panels
        for v in show
        for s in C["systems"]
    )
    for ax, (group, title) in zip(axes, panels):
        for j, s in enumerate(C["systems"]):
            values = [100 * float(keys[group, v, s]["success"]) for v in show]
            ax.scatter(
                values,
                [len(show) - 1 - r + (1.5 - j) * 0.13 for r in range(len(show))],
                marker=["o", "s", "^", "D"][j],
                s=24,
                label=LABEL[j],
                color=COLOR[j],
            )
        ax.set(
            yticks=range(len(show)),
            yticklabels=[labels[v] for v in show[::-1]],
            xlabel="Joint success@10 (%)",
            title=title,
            xlim=(0, min(100, upper * 1.09)),
        )
        ax.grid(axis="x", alpha=0.22)
    fig.legend(
        *axes[0].get_legend_handles_labels(),
        loc="outside lower center",
        ncol=4,
        frameon=False,
    )
    for ext in ["png", "pdf"]:
        fig.savefig(out / f"comparison.{ext}", dpi=210, bbox_inches="tight")
    plt.close(fig)
    root = Path(f"results/exp{i}/full")
    files = [p for p in root.rglob("*") if p.is_file() and p.name != "inventory.json"]
    save(
        root / "inventory.json",
        {str(p.relative_to(root)): digest(p) for p in sorted(files)},
    )
    print("verified files", i, len(files))


if __name__ == "__main__":
    import sys

    for i in map(int, sys.argv[1:] or [18, 19, 20]):
        report(i)
