"""Profile paired online requests, export the summary and figure."""

import csv, random, time
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from .exp26 import *
from .exp20 import MODEL, candidates, choose
from .extraction import extract


def timing():
    import torch
    from transformers import AutoTokenizer, AutoModelForSequenceClassification

    rng = random.Random(42)
    xs = [x for x in benchmark("test") if x["tier"] == "Correction"]
    preds = read(SEM / "predictions.json")
    limits = read(LOCK)["best"]["limits"]
    ce = selector()
    device = ce.model.device
    tok = AutoTokenizer.from_pretrained(MODEL, local_files_only=True)
    model = (
        AutoModelForSequenceClassification.from_pretrained(MODEL, local_files_only=True)
        .eval()
        .to(device)
    )

    def online(q):
        p = extract(q)
        if p.topics:
            return dict(intended=p.intended, rejected=p.topics)
        pairs = candidates(q)
        values = {}
        spans = sorted({t for pair in pairs for t in pair})
        for j in range(0, len(spans), 8):
            batch = spans[j : j + 8]
            enc = tok(
                ["The customer says: " + q] * len(batch),
                ["The customer is asking about " + t + "." for t in batch],
                truncation=True,
                max_length=384,
                padding=True,
                return_tensors="pt",
            ).to(device)
            with torch.inference_mode():
                v = model(**enc).logits.float().softmax(-1)
            labels = model.config.label2id
            values.update(
                zip(
                    batch,
                    (
                        v[:, labels["entailment"]] - v[:, labels["contradiction"]]
                    ).tolist(),
                )
            )
        return choose(q, pairs, values)

    records = []
    for src in C["sources"]:
        sample = []
        for parsed in [True, False]:
            pool = [
                x
                for x in xs
                if x["source"] == src and preds[x["id"]]["rule"]["accepted"] == parsed
            ]
            sample += rng.sample(pool, 4)
        rng.shuffle(sample)
        for name in C["systems"]:
            path = ROOT / "timing" / src / (name + ".json")
            if not path.exists():
                engine = Search(src, name)
                rs = []
                for i, x in enumerate([sample[0], *sample]):
                    y = clean(x)
                    arms = ["adaptive", "top1"]
                    random.Random(str(x["id"]) + name).shuffle(arms)
                    for v in arms:
                        engine.cached.cache_clear()
                        engine.embedding.cache_clear()
                        start = time.perf_counter()
                        p = online(y["question"])
                        scores = ce.score(p["intended"], turns(y["history"]))
                        depth, q = route(y, p, scores, limits, v == "adaptive")
                        idx, _ = engine.search(q)
                        ms = 1000 * (time.perf_counter() - start)
                        assert len(idx) == 100
                        if i:
                            rs.append(
                                dict(
                                    id=x["id"],
                                    source=src,
                                    system=name,
                                    variant=v,
                                    ms=ms,
                                )
                            )
                engine.close()
                save(path, rs)
            records.extend(read(path))
    return records


def finish():
    timed = timing()
    table(ROOT / "latency_per_question.csv", timed)
    stats = []
    for m in C["systems"]:
        for v in ["adaptive", "top1"]:
            z = [r["ms"] for r in timed if r["system"] == m and r["variant"] == v]
            assert len(z) == 24
            stats.append(
                dict(
                    system=m,
                    variant=v,
                    n=len(z),
                    mean_ms=np.mean(z),
                    median_ms=np.median(z),
                )
            )
    write(26, "latency", stats)
    out = output(26)
    with (out / "summary.csv").open() as f:
        rows = [r for r in csv.DictReader(f) if r["scope"] == "pooled"]
    md = [
        "# Experiment 26 · Adaptive history on all corrections",
        "",
        "Both policies use the frozen rule extractor, Experiment 20 semantic fallback and raw request on abstention. Both score historical turns against that intent and retrieve with the original correction. Thresholds come from Experiment 21 development. This extends the previously studied test set.",
        "",
        "Joint Success@10 (%) requires a gold hit and zero labelled stale hits.",
        "",
        "Population | Policy | BM25 | E5 | BGE | Hybrid",
        "---|---|---:|---:|---:|---:",
    ]
    tex = [
        r"\begin{tabular}{llrrrr}",
        r"Population & Policy & BM25 & E5 & BGE & Hybrid \\",
        r"\hline",
    ]
    for group in ["all", "parsed", "unparsed"]:
        for v in ["adaptive", "top1"]:
            line = [
                group,
                v,
                *[
                    f"{100*float(next(r['success'] for r in rows if (r['group'],r['variant'],r['system'])==(group,v,m))):.2f}"
                    for m in C["systems"]
                ],
            ]
            md.append(" | ".join(line))
            tex.append(" & ".join(line) + r" \\")
    (out / "success.tex").write_text("\n".join(tex + [r"\end{tabular}"]))
    with (out / "paired.csv").open() as f:
        tests = [r for r in csv.DictReader(f) if r["metric"] == "success"]
    with (ROOT / "per_question.csv").open() as f:
        measured = list(csv.DictReader(f))
    keys = {(r["id"], r["system"], r["variant"]) for r in measured}
    cases = {x["id"] for x in benchmark("test") if x["tier"] == "Correction"}
    assert keys == {
        (k, m, v) for k in cases for m in C["systems"] for v in ("adaptive", "top1")
    }
    for row in rows:
        subset = [
            r
            for r in measured
            if r["system"] == row["system"]
            and r["variant"] == row["variant"]
            and row["group"] in ("all", r["group"])
        ]
        assert len(subset) == int(row["n"])
        assert all(
            np.isclose(np.mean([float(r[z]) for r in subset]), float(row[z]))
            for z in MET
        )
    all_joint = [r for r in tests if r["group"] == "all"]
    md += [
        "",
        "## Paired results on all 1,239 corrections",
        "",
        "System | Difference (pp) | 95% interval (pp) | Holm p",
        "---|---:|---:|---:",
    ]
    for r in all_joint:
        md.append(
            f"{r['system'].upper()} | {100*float(r['delta']):+.2f} | "
            f"{100*float(r['low']):+.2f} to {100*float(r['high']):+.2f} | {float(r['holm']):.4f}"
        )
    fig, ax = plt.subplots(figsize=(7, 3.5), layout="constrained")
    for j, group in enumerate(["all", "parsed", "unparsed"]):
        g = [r for r in tests if r["group"] == group]
        assert len(g) == 4
        x = np.arange(4) + (j - 1) * 0.16
        y = 100 * np.array([float(r["delta"]) for r in g])
        ax.errorbar(
            x,
            y,
            yerr=[
                y - [100 * float(r["low"]) for r in g],
                [100 * float(r["high"]) for r in g] - y,
            ],
            fmt="o",
            capsize=2,
            label=group,
        )
    ax.axhline(0, color=".45", lw=0.8)
    ax.set_xticks(range(4), [m.upper() for m in C["systems"]])
    ax.set_ylabel("Adaptive minus one turn (percentage points)")
    ax.legend(frameon=False, ncol=3)
    for ext in ["pdf", "png"]:
        fig.savefig(out / ("comparison." + ext), dpi=300)
    plt.close(fig)
    md += [
        "",
        "![Paired differences and 95% cluster intervals](comparison.png)",
        "",
        "The 791 originally unparsed cases include 237 accepted by semantic fallback and 554 abstentions. The other 448 were rule-parsed. Each population forms a Holm family across four systems and five outcomes. Inference uses 10,000 conversation-cluster resamples.",
        "",
        "[Latency](latency.csv) covers warm online extraction, turn scoring, policy and indexed retrieval. Both arms run on the same 24 cases, four per source and parsing stratum, with result and embedding caches cleared. Loading and indexing are excluded. The balanced sample has different source weights from the test population.",
        "",
        "Reproduce with the project interpreter and module research.exp26.",
    ]
    (out / "README.md").write_text("\n".join(md) + "\n", encoding="utf8")
    save(
        out / "verified.json",
        dict(
            queries=1239,
            per_question_rows=9912,
            timing_rows=len(timed),
            joint_contrasts=len(tests),
        ),
    )
