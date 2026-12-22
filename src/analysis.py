import csv
from collections import Counter

from .common import METHODS, TIERS, D, read, rows, save
from .evaluation import METRICS, events, scale, score
from .statistics import bootstrap
from .gpu import total


def write(p, a):
    with p.open("w", encoding="utf8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(a[0]))
        writer.writeheader()
        writer.writerows(a)


def decision(mode, n, t):
    enforce = mode == "pilot" and n == 50
    checks = (
        dict(
            stale_hits=t.get("baseline_stale", 0) >= 5,
            net_removed=t.get("net_removed", 0) >= 3,
            gold_preserved=t.get("net_gold", 0) >= -1,
        )
        if enforce
        else {}
    )
    return dict(
        n=n,
        enforced=enforce,
        checks=checks,
        passed=all(checks.values()) if enforce else None,
        transitions=t,
    )


def analyze(run, out):
    from .visualization import plots

    m = read(run / "manifest.json")
    data = {r["query_id"]: r for r in rows(D / (m["split"] + ".jsonl"))}
    if (run / "inputs.jsonl").exists():
        data = {r["query_id"]: r for r in rows(run / "inputs.jsonl")}
    methods = m["methods"]
    gen = {
        (r["method"], r["query_id"]): r for r in rows(run / "generated_queries.jsonl")
    }
    hits = {
        (r["method"], r["query_id"]): r["hits"]
        for r in rows(run / "retrieval_results.jsonl")
    }
    target = "contrastive" if "contrastive" in methods else "correction_aware"
    scores = {}
    for method in methods:
        for q in m["selected"]:
            r = data[q]
            key = (method, q)
            scores[key] = dict(
                method=method,
                query_id=q,
                tier=r["tier"],
                conversation_id=r["conversation_id"],
                fallback=gen[key]["fallback"],
                **score(r, [d["doc_id"] for d in hits[key]]),
            )
    write(out / "per_query_metrics.csv", list(scores.values()))
    summaries = []
    transitions = []
    deltas = []
    examples = []
    seen = Counter()
    primary = {}
    for tier in m.get("tiers", TIERS) + (
        ["pilot_screen"] if m["mode"] == "pilot" else []
    ):
        qs = [
            q
            for q in m["selected"]
            if tier == "pilot_screen" or data[q]["tier"] == tier
        ]
        if not qs:
            continue
        if tier != "pilot_screen":
            for method in methods:
                for k in METRICS:
                    v = [
                        scores[method, q][k]
                        for q in qs
                        if scores[method, q][k] is not None
                    ]
                    summaries.append(
                        dict(
                            tier=tier,
                            method=method,
                            metric=k,
                            n=len(v),
                            excluded=len(qs) - len(v),
                            numerator=total(v),
                            value=scale(k) * total(v) / len(v) if v else None,
                        )
                    )
        if target not in methods:
            continue
        for ref in [j for j in METHODS if j != target]:
            if ref not in methods:
                continue
            if tier == "pilot_screen" and ref != "full_history":
                continue
            counts = Counter()
            for q in qs:
                b, a = scores[ref, q], scores[target, q]
                for category, flag in events(b, a, tier).items():
                    counts[category] += int(flag)
                    group = tier, ref, category
                    if flag and tier != "pilot_screen" and seen[group] < 3:
                        seen[group] += 1
                        examples.append(
                            dict(
                                category=category,
                                reference=ref,
                                record=data[q],
                                methods={
                                    j: dict(
                                        generation=gen[j, q],
                                        hits=hits[j, q],
                                        metrics=scores[j, q],
                                    )
                                    for j in (ref, target)
                                },
                            )
                        )
            t = dict(
                tier=tier,
                baseline=ref,
                n=len(qs),
                baseline_stale=sum(scores[ref, q][METRICS[0]] == 1 for q in qs),
                **counts,
                net_removed=counts["stale_removed"] - counts["stale_introduced"],
                net_gold=counts["gold_gained"] - counts["gold_lost"],
            )
            if tier == "pilot_screen":
                primary = t
                continue
            transitions.append(t)
            for k in METRICS:
                sign = -1 if k in (METRICS[0], METRICS[3]) else 1
                pairs = [
                    (
                        data[q]["conversation_id"],
                        scale(k) * sign * (scores[target, q][k] - scores[ref, q][k]),
                    )
                    for q in qs
                    if scores[ref, q][k] is not None
                ]
                diff, lo, hi = bootstrap(pairs)
                deltas.append(
                    dict(
                        tier=tier,
                        baseline=ref,
                        metric=k,
                        n=len(pairs),
                        excluded=len(qs) - len(pairs),
                        clusters=len(set(x for x, _ in pairs)),
                        improvement=diff,
                        low=lo,
                        high=hi,
                    )
                )
    write(out / "summary.csv", summaries)
    for name, table, header in [
        (
            "paired_deltas",
            deltas,
            "tier,baseline,metric,n,excluded,clusters,improvement,low,high",
        ),
        (
            "transition_analysis",
            transitions,
            "tier,baseline,n,baseline_stale,stale_removed,stale_introduced,gold_gained,gold_lost,removed_preserved,removed_both,return_miss,net_removed,net_gold",
        ),
    ]:
        if table:
            write(out / (name + ".csv"), table)
        else:
            (out / (name + ".csv")).write_text(header + "\n")
    verdict = (
        decision(m["mode"], len(m["selected"]), primary)
        if primary
        else dict(enforced=False, passed=None)
    )
    save(out / "pilot_decision.json", verdict)
    needed = {
        h["doc_id"]
        for ex in examples
        for item in ex["methods"].values()
        for h in item["hits"]
    }
    passages = (
        {r["doc_id"]: r for r in rows(D / "corpus.jsonl") if r["doc_id"] in needed}
        if needed
        else {}
    )
    for ex in examples:
        for item in ex["methods"].values():
            for h in item["hits"]:
                h.update(passages[h["doc_id"]])
    save(out / "examples.jsonl", examples, True)
    lines = [
        "# " + run.name,
        "",
        f"{len(m['selected'])} questions. {sum(bool(g['fallback']) for g in gen.values())} generation fallbacks.",
        "",
        f"Positive paired improvements favor {target}. Intervals use 2,000 paired conversation bootstrap samples. MRR uses reciprocal ranks. Other differences use percentage points. Missing judgments are excluded per metric. Return misses are candidates for manual review, since retrieval alone cannot establish intent recognition.",
        "",
        f"Pilot screen passed = {verdict['passed']} (None means inapplicable).",
        "",
    ]
    if (run / "answers.jsonl").exists():
        from .answers import summarize

        counts = summarize(run, out)
        lines.append("## Answer generation outcomes (not accuracy)")
        for method, values in counts.items():
            lines.append(f"- {method} {dict(values)}")
        lines.append("")
    for t in transitions:
        lines.append(
            f"- {t['tier']} vs {t['baseline']} removed {t['stale_removed']} stale hits and introduced {t['stale_introduced']}. Gold hits gained {t['gold_gained']}, lost {t['gold_lost']}."
        )
    (out / "analysis.md").write_text("\n".join(lines), encoding="utf8")
    plots(out, summaries, deltas, transitions)
    print(out, verdict)
