from .pipeline import root
from .common import *
from .statistics import *
from .visualization import plots
import csv

REVIEW = json.loads(Path("review.json").read_text(encoding="utf8"))


def table(path, rs):
    if not rs:
        return
    with open(path, "w", encoding="utf8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(dict.fromkeys(k for r in rs for k in r)))
        w.writeheader()
        w.writerows(rs)


def mean(xs):
    vals = [x for x in xs if x != None]
    return float(np.mean(vals)) if vals else None


def fmt(x):
    return "NA" if x == None else f"{x:.4f}"


def summarize(rs):
    gs = defaultdict(list)
    for r in rs:
        meta = r["meta"]
        groups = ["pooled", r["tier"], r["source"], r["source"] + "/" + r["tier"]]
        if "lag" in meta:
            if meta["aligned"] and r["id"] in REVIEW["followup"]:
                groups.append("reviewed alignment")
            groups += [
                "lag " + str(meta["lag"]),
                "lexical match" if meta["aligned"] else "unverified",
            ]
        if "active" in meta:
            if r["id"] in REVIEW["return_verified"]:
                groups.append("verified return")
            groups += [
                "return match" if meta["returned"] else "ordinary",
                "prior exclusion" if meta["prior"] else "no prior",
            ]
        if "rejected" in meta:
            groups += ["extracted" if meta["rejected"] else "fallback"]
        for g in groups:
            gs[g, r["variant"]].append(r)
    out = []
    for (g, v), group in gs.items():
        out.append(
            dict(
                system=group[0]["system"],
                group=g,
                variant=v,
                n=len(group),
                ms=mean(r["ms"] for r in group),
                **{
                    k: mean(r["metrics"][k] for r in group) for k in group[0]["metrics"]
                },
            )
        )
    for v in sorted({r["variant"] for r in rs}):
        sub = [r for r in out if r["variant"] == v and r["group"] in C["sources"]]
        out.append(
            dict(
                system=rs[0]["system"],
                group="source macro",
                variant=v,
                n=sum(r["n"] for r in sub),
                **{k: mean(r[k] for r in sub) for k in ["ms", *rs[0]["metrics"]]},
            )
        )
    return out


def report(mode):
    dest = Path("results") / mode
    dest.mkdir(exist_ok=True, parents=True)
    lines = [
        "# When Saying No Makes It Worse",
        "Exploratory analysis. A first BM25 run exposed unsafe clause boundaries. Development histories reproduced the defect. A stricter exclusion check was frozen before this rerun. Independent replication remains necessary.",
        f"{mode.upper()} · available runs only. Positive exposure differences indicate more labelled stale material. Unjudged documents may still be relevant or stale. Empty stale lists are excluded.",
        "",
    ]
    titles = [
        "Does explicit rejection increase exposure?",
        "Does history amplify the difference?",
        "Does repetition matter?",
        "Does exposure persist at the annotated follow-up?",
        "How do revision types differ?",
        "How sensitive are results to retrieval architecture?",
        "Does history-aware exclusion help?",
        "Does reactivation restore relevant results?",
    ]
    for e, title in enumerate(titles, 1):
        path = root(e, mode)
        path.mkdir(exist_ok=True, parents=True)
        lines += ["", f"## {e}. {title}", ""]
        summary = []
        tests = []
        descriptives = []
        extras = {}
        architecture = {}
        for system in C["systems"]:
            rs = []
            for p in sorted((path / system).glob("*/*/*.jsonl")):
                batch = []
                for r in rows(p):
                    for k in ["ids", "scores", "history", "question", "original"]:
                        r.pop(k)
                    if e == 6:
                        r["variant"] = p.parent.name
                    rs.append(r)
                    batch.append(
                        {
                            **{
                                k: v
                                for k, v in r.items()
                                if k not in ["meta", "metrics"]
                            },
                            **r["metrics"],
                        }
                    )
                table(p.with_suffix(".csv"), batch)
            if not rs:
                continue
            summary += summarize(rs)
            if e != 6:
                tests.extend(
                    dict(system=system, **r) for r in contrasts(e, rs, descriptives)
                )
            else:
                architecture[system] = {(r["variant"], r["id"]): r for r in rs}
            if e == 3:
                extras[system] = frequency(rs)
            if e == 4:
                reviewed = [
                    r
                    for r in rs
                    if r["id"] in REVIEW["followup"] and r["meta"].get("aligned")
                ]
                tests.extend(
                    dict(
                        system=system,
                        **{**v, "contrast": "reviewed alignment " + v["contrast"]},
                    )
                    for v in contrasts(4, reviewed)
                )
                extras[system] = dict(
                    reviewed=len(reviewed) // 2,
                    pairs=sum(r["variant"] == "explicit" for r in rs),
                    aligned=sum(
                        r["variant"] == "explicit" and r["meta"]["aligned"] for r in rs
                    ),
                )
            if e == 5:
                extras[system] = adjusted(rs)
            if e == 8:
                verified = [r for r in rs if r["id"] in REVIEW["return_verified"]]
                tests.extend(
                    dict(
                        system=system, **{**v, "contrast": "verified " + v["contrast"]}
                    )
                    for v in contrasts(8, verified)
                )
                extras[system] = dict(
                    verified=len(verified) // 3,
                    prior=sum(
                        bool(r["meta"]["prior"]) for r in rs if r["variant"] == "aware"
                    ),
                    return_matches=sum(
                        bool(r["meta"]["returned"])
                        for r in rs
                        if r["variant"] == "aware"
                    ),
                )
        if e == 6:
            base = architecture.get("bm25", {})
            for m, g in architecture.items():
                if m == "bm25":
                    continue
                for metric in ["mrr10", "exposure10"]:
                    pairs = [
                        (
                            r["conversation"],
                            r["metrics"][metric],
                            base[k]["metrics"][metric],
                        )
                        for k, r in g.items()
                        if k in base
                        and k[0] == "exp5_original"
                        and r["metrics"][metric] != None
                    ]
                    if pairs:
                        tests.append(
                            dict(
                                system=m,
                                contrast="original minus BM25 exp5",
                                metric=metric,
                                **paired(pairs),
                            )
                        )
            extras["matched_sets"] = len(architecture) > 1 and all(
                g.keys() == next(iter(architecture.values())).keys()
                for g in architecture.values()
            )
        holm(tests)
        save(
            path / "aggregate.json", dict(summary=summary, tests=tests, details=extras)
        )
        table(path / "summary.csv", summary)
        table(path / "paired.csv", tests)
        table(path / "changes.csv", descriptives)
        plots(path, summary, tests)
        if not summary:
            lines += ["No eligible completed results."]
            continue
        if e == 6 and len(architecture) < 2:
            lines += ["Architecture comparison pending additional systems.", ""]
        if e == 4:
            lines += [
                "Only the final turn is judged. The reviewed subset uses passage titles and content checked after retrieval. This small subset cannot establish a recovery curve.",
                "",
            ]
        if e == 5:
            lines += [
                "Descriptive comparisons only. See aggregate.json for adjusted linear associations with Correction as reference.",
                "",
            ]
        if e == 8:
            lines += [
                "The prior exclusions detected in the original review were factual comparisons. No verified return to a rejected intent was found. Ordinary returns cannot establish recovery efficacy.",
                "",
            ]
        if e == 3:
            for m, d in extras.items():
                lines += [
                    f"{m} had {d['complete']} complete synthetic sets. Descriptive Spearman rho was {fmt(d['descriptive_spearman'])}.",
                    "",
                ]
        if e == 4:
            for m, d in extras.items():
                lines += [
                    f"{m} had {d['pairs']} paired follow-ups, {d['aligned']} lexical matches and {d['reviewed']} provisionally reviewed matches.",
                    "",
                ]
        if e == 8:
            for m, d in extras.items():
                lines += [
                    f"{m} flagged {d['prior']} earlier exclusions, {d['return_matches']} return candidates and {d['verified']} verified returns.",
                    "",
                ]
        lines += [
            "|System|Group|Condition|N|MRR@10|Exposure@10|Recall@100|",
            "|---|---|---|---:|---:|---:|---:|",
        ]
        tex = [
            r"\begin{tabular}{lllrrr}",
            r"System & Group & Variant & N & MRR & Exposure \\ \hline",
        ]
        for r in summary:
            if (
                r["group"] != "pooled"
                and not (
                    e == 5
                    and r["group"] in ["Correction", "Self-repair", "Value revision"]
                )
                and not r["group"].startswith("lag ")
                and r["group"] not in ["reviewed alignment", "verified return"]
            ):
                continue
            fields = [
                r["system"],
                r["group"],
                r["variant"],
                str(r["n"]),
                fmt(r["mrr10"]),
                fmt(r["exposure10"]),
            ]
            lines.append("|" + "|".join(fields + [fmt(r["recall100"])]) + "|")
            tex.append(" & ".join(fields).replace("_", r"\_") + r" \\")
        (path / "table.tex").write_text(
            "\n".join(tex + [r"\end{tabular}"]), encoding="utf8"
        )
        lines.append("")
        for r in tests:
            if r["metric"] != "exposure10" and not (
                e in [7, 8] and r["metric"] == "mrr10"
            ):
                continue
            conclusion = (
                "inconclusive"
                if r["holm"] == None or r["holm"] >= 0.05
                else "increase" if r["delta"] > 0 else "decrease"
            )
            lines.append(
                f"- {r['system']} {r['contrast']} ({r['metric']}, n={r['n']}) {fmt(r['delta'])} [{fmt(r['low'])}, {fmt(r['high'])}], Holm p={fmt(r['holm'])}, {conclusion}."
            )
    (dest / "report.md").write_text("\n".join(lines), encoding="utf8")
