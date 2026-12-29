"""Export traceable summaries and LaTeX rows for Experiment 17."""

import csv
from pathlib import Path
from .common import C

NAMES = {
    "full": "Full history",
    "none": "Correction alone",
    "user": "User turns",
    "recent": "Two latest turns",
    "random": "Random deletion",
    "ce_top2": "MiniLM top two turns",
    "canard": "T5-CANARD",
    "rewrite": "Intended request alone",
    "intent_history": "History + intent",
    "protected_only": "History + intent + penalty",
    "selective16": "Selective (16)",
    "cross_encoder16": "Passage reranker (16)",
    "cleaned": "Filtered history",
    "cleaned_intent": "Filtered + intent",
    "combined": "Filtered + intent + penalty",
}
SYSTEM = ["BM25", "E5", "BGE", "Hybrid"]


def read(name):
    with open(Path("paper/tables") / (name + ".csv"), encoding="utf8") as f:
        return list(csv.DictReader(f))


def generate():
    data = read("exp17")
    tests = read("exp17_tests")
    lines = [
        "# Experiment 17 results",
        "",
        "[Study](STUDY.md) · [Protocol](PROTOCOL.md) · [Complete results](tables/exp17.csv) · [Paired tests](tables/exp17_tests.csv)",
        "",
        "Each entry gives **joint success (%) / MRR / stale exposure (%)** at rank ten. Higher is better for the first two measures. Lower is better for exposure. Differences below use unrounded values.",
        "",
        "![Methods on the main population](figures/retrieval.png)",
        "",
    ]
    for split, title in [
        ("test", "Parsed test corrections · 448"),
        ("train", "Secondary replication · 73"),
        ("policy", "Full test policy · 1,239"),
    ]:
        values = {
            (r["variant"], r["system"]): r
            for r in (read("policy") if split == "policy" else data)
            if split == "policy" or (r["split"] == split and r["scope"] == "pooled")
        }
        lines.extend(
            [
                "## " + title,
                "",
                "| Method | BM25 | E5 | BGE | Hybrid |",
                "|---|---:|---:|---:|---:|",
            ]
        )
        tex = [
            r"\begin{tabular}{lrrrr}",
            r"\hline",
            r"Method & BM25 & E5 & BGE & Hybrid \\",
            r"\hline",
        ]
        if split == "policy":
            assert all(int(v["n"]) == 1239 for v in values.values())
        for v, label in NAMES.items():
            if (v, "bm25") not in values:
                continue
            cells = []
            joint = []
            for s in C["systems"]:
                r = values[v, s]
                c, m, e = (
                    float(r["success"]) * 100,
                    float(r["mrr10"]),
                    float(r["exposure10"]) * 100,
                )
                cells.append(f"{c:.1f} / {m:.3f} / {e:.1f}")
                joint.append(f"{c:.1f}")
            lines.append("| " + " | ".join([label, *cells]) + " |")
            tex.append(" & ".join([label, *joint]) + r" \\")
        tex.extend([r"\hline", r"\end{tabular}"])
        Path(f"paper/tables/joint_{split}.tex").write_text(
            "\n".join(tex) + "\n", encoding="utf8"
        )
        lines.append("")
        if split == "policy":
            lines.extend(
                [
                    "Outside the 448 eligible cases, the filtered policies return the original list. The standalone rewrite uses the original question alone when parsing fails. The wider policy comparison includes these fallback differences. See [paired policy tests](tables/policy_tests.csv).",
                    "",
                ]
            )
            continue
        lines.extend(
            [
                "### Paired change in joint success",
                "",
                "Percentage points, with pointwise 95% conversation bootstrap intervals. An asterisk indicates Holm-adjusted p < 0.05 within the entire split. The nearby-turn comparison uses only feasible pairs.",
                "",
                "| Left minus right | n | BM25 | E5 | BGE | Hybrid |",
                "|---|---:|---:|---:|---:|---:|",
            ]
        )
        for a, b, label in [
            ("cleaned", "random", "Targeted vs random deletion"),
            ("cleaned", "nearby", "Targeted vs nearby deletion"),
            ("cleaned", "ce_top2", "Targeted vs learned top two"),
            ("ce_top2", "recent", "Learned vs recent two turns"),
            ("ce_top2", "rewrite", "Learned top two vs intent alone"),
            (
                "cleaned_intent",
                "cleaned",
                "Deleting the current rejection after filtering",
            ),
            ("cleaned_intent", "rewrite", "Adding filtered history to intent"),
            ("cleaned_intent", "canard", "Filtered intent vs T5-CANARD"),
            ("combined", "cleaned_intent", "Adding the protected penalty"),
            ("combined", "full", "Combined vs full history"),
        ]:
            cells = []
            for s in C["systems"]:
                r = next(
                    r
                    for r in tests
                    if (r["split"], r["system"], r["left"], r["right"], r["metric"])
                    == (split, s, a, b, "success")
                )
                d, l, h = [100 * float(r[k]) for k in ["delta", "low", "high"]]
                star = "∗" if float(r["holm"]) < 0.05 else ""
                cells.append(f"{d:+.1f} [{l:+.1f}, {h:+.1f}]{star}")
            lines.append("| " + " | ".join([label, r["n"], *cells]) + " |")
        lines.append("")
    lines.extend(
        [
            "## Reading the diagnostics",
            "",
            "The [failure decomposition](tables/diagnosis.csv) partitions rankings into no gold in 100, gold at 11–100 only, gold mixed with stale evidence at 10, and joint success. Two additional columns count whether stale or gold evidence appears first within ten. These overlap the partition. [Transition counts](tables/exp17_transitions.csv) record gains and losses for the same items. For stale hit, a loss is desirable.",
            "",
            "Matched baseline checks compare repeated conditions to the original Experiment 12. [Counts of query-level metric differences](tables/replication_checks.csv) include any numerical disagreement larger than 1e-8. The original selective and passage reranker rows use Experiment 16 outputs.",
        ]
    )
    Path("paper/RESULTS.md").write_text("\n".join(lines) + "\n", encoding="utf8")


if __name__ == "__main__":
    generate()
