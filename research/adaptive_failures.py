"""Disjoint top-ten outcomes and paired split descriptions."""

from .adaptive_figures import *


def plot():
    out = output(25)
    with Path("results/exp25/full/per_question.csv").open(encoding="utf8") as f:
        data = [
            r
            for r in csv.DictReader(f)
            if r["variant"] == "adaptive" and r["group"] in ("test", "train")
        ]
    fig, ax = plt.subplots(figsize=(7.2, 3.9), layout="constrained")
    labels = []
    tex = [
        r"\begin{tabular}{llrrrr}",
        r"System & Split & Joint & Mixed & Stale only & Neither \\",
        r"\hline",
    ]
    for m in C["systems"]:
        for sp in ("test", "train"):
            g = [r for r in data if r["system"] == m and r["group"] == sp]
            vals = [
                100 * np.mean([int(r[k]) for r in g])
                for k in ["success", "mixed", "stale_only"]
            ]
            vals.append(100 - sum(vals))
            group = "Test" if sp == "test" else "Replication"
            tex.append(" & ".join([m, group, *[f"{v:.1f}" for v in vals]]) + r" \\")
            start = 0
            for val, c, name in zip(
                vals,
                ["#116f68", "#d69932", "#943d56", "#c7d1dd"],
                ["Joint", "Mixed", "Stale only", "Neither"],
            ):
                ax.barh(
                    len(labels),
                    val,
                    left=start,
                    color=c,
                    label=name if not labels else None,
                )
                start += val
            labels.append(m.upper() + "   " + group)
    tex.append(r"\end{tabular}")
    (out / "outcomes.tex").write_text("\n".join(tex) + "\n")
    ax.set_yticks(range(len(labels)), labels)
    ax.invert_yaxis()
    ax.set_xlim(0, 100)
    ax.set_xlabel("Share of adaptive top-ten lists (%)")
    ax.legend(ncol=4, loc="lower center", bbox_to_anchor=(0.5, 1), frameon=False)
    ax.spines[:].set_visible(False)
    for ext in ("pdf", "png"):
        fig.savefig(out / ("outcomes." + ext), dpi=300)
    plt.close(fig)
    with (out / "README.md").open("a", encoding="utf8") as f:
        f.write(
            "\n## Replication outcomes\n\n![Breakdown of adaptive retrieval](outcomes.png)\n\n[Matched comparisons](replication.csv) · [Failure strata](failures.csv) · [Outcome table](outcomes.tex)\n\nNeither means no labelled gold or stale hit. Missing gold includes both neither and stale only. See the consolidated analysis for alternative-budget rescues.\n"
        )
