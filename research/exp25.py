"""Observed outcomes, alternative-budget rescues and matched replication diagnostics."""

from collections import defaultdict
from .exp23 import *
from .transfer_report import write, table, output


def diagnose(x, g, v, selected):
    p = extract(x["question"])
    style = (
        "negative_feedback"
        if x["tier"] == "NF"
        else (
            "multiple"
            if len(p.topics) > 1
            else (
                "intent_first"
                if x["question"].lower().startswith(p.intended[:8].lower())
                else "rejection_first"
            )
        )
    )
    size = len(x["history"])
    b = selected if v == "adaptive" else v
    a = g[v]
    out = dict(
        length=size,
        length_bin="1-5" if size <= 5 else "6-10" if size <= 10 else "11+",
        correction=style,
        budget=b,
    )
    out["missing"] = 1 - a["hit10"]
    stale = a["stale_hit10"]
    out["mixed"] = None if stale is None else stale * a["hit10"]
    out["stale_only"] = None if stale is None else stale * out["missing"]
    if b in FIX:
        j = FIX.index(b)
        metric = "success" if stale is not None else "hit10"
        for name, alts in [("excessive", FIX[j + 1 :]), ("insufficient", FIX[:j])]:
            out[name] = (
                int(not a[metric] and any(g[w][metric] for w in alts)) if alts else None
            )
    if stale is not None:
        out["labels"] = len(set(x["stale_passages"]))
        out["single_label"] = a["hit10"] * (1 - 10 * a["exposure10"] / out["labels"])
    return out


def avg(rs, k):
    z = [r[k] for r in rs if r.get(k) != None]
    return float(np.mean(z)) if z else None


def failures(data):
    rows = []
    for dim in ("length_bin", "correction", "budget", "source"):
        groups = defaultdict(list)
        for r in data:
            groups[r["group"], r["system"], r["variant"], r[dim]].append(r)
        for (sp, m, v, val), rs in groups.items():
            rows.append(
                dict(
                    group=sp,
                    system=m,
                    variant=v,
                    dimension=dim,
                    value=val,
                    n=len(rs),
                    **{
                        a: avg(rs, a)
                        for a in [
                            "missing",
                            "stale_only",
                            "mixed",
                            "excessive",
                            "insufficient",
                            "success",
                            "single_label",
                        ]
                    }
                )
            )
    write(25, "failures", rows)
    shifts = []
    for m in C["systems"]:
        for v in FIX + ["adaptive", "all"]:
            for controls in [
                [],
                ["source"],
                ["source", "length_bin", "correction"],
                ["source", "length_bin", "correction", "labels"],
            ]:
                groups = defaultdict(lambda: defaultdict(list))
                for r in data:
                    if (
                        r["variant"] == v
                        and r["system"] == m
                        and r["group"] in ["test", "train"]
                    ):
                        groups[tuple(r[c] for c in controls)][r["group"]].append(r)
                match = [g for g in groups.values() if g["train"] and g["test"]]
                n = sum(len(g["train"]) for g in match)
                if not n:
                    continue
                for metric in ["success", "mixed", "missing", "single_label"]:
                    a, b = [
                        sum(len(g["train"]) * avg(g[s], metric) for g in match) / n
                        for s in ("test", "train")
                    ]
                    shifts.append(
                        dict(
                            system=m,
                            variant=v,
                            controls="+".join(controls) or "none",
                            metric=metric,
                            n=n,
                            test=a,
                            replication=b,
                            delta=b - a,
                        )
                    )
    write(25, "replication", shifts)
