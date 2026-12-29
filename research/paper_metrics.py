"""Additional analyses on saved full runs. Never modifies original reports."""

from collections import defaultdict
from statistics import mean
import numpy as np
from scipy.stats import t, spearmanr
from .common import C, Path, benchmark, rows, json
from .probe_report import table
from .statistics import paired, holm

OUT = Path("paper/tables")
MET = [
    "mrr10",
    "recall100",
    "exposure10",
    "weighted10",
    "stale_hit10",
    "hit10",
    "success",
]
T = defaultdict(list)


def ratio(x, y):
    return x / y if y else None


def load(i, s):
    d = defaultdict(dict)
    for path in sorted(
        Path(f"results/exp{i:02}/full/{s}").glob(
            "*/*" + ("/*.jsonl" if i <= 8 else ".jsonl")
        )
    ):
        for r in rows(path):
            m = r["metrics"].copy()
            m["success"] = (
                int(m["hit10"] and not m["stale_hit10"]) if m["annotated"] else None
            )
            m["meta"] = r["meta"]
            assert r["variant"] not in d[r["id"]]
            d[r["id"]][r["variant"]] = m
    assert (
        len(d)
        == {
            1: 448,
            2: 448,
            3: 318,
            4: 300,
            5: 2081,
            7: 1239,
            8: 2048,
            9: 1239,
            11: 7,
            12: 448,
            13: 448,
            14: 448,
            15: 448,
            16: 1239,
        }[i]
    ), (i, s, len(d))
    return d


def aggregate(group):
    out = {"n": len(group), "labelled": sum(m["success"] is not None for m in group)}
    for k in MET:
        a = [m[k] for m in group if m[k] is not None]
        out[k] = mean(a) if a else None
    return out


def transitions(a, b):
    # Baseline to intervention
    n = sum(a)
    lost = sum(x and not y for x, y in zip(a, b))
    gained = sum(y and not x for x, y in zip(a, b))
    return dict(
        initial=n,
        lost=lost,
        gained=gained,
        loss_rate=ratio(lost, n),
        gain_rate=ratio(gained, len(a) - n),
        retained=ratio(n - lost, n),
    )


def temporal(seq, times):
    c = [m["success"] for m in seq]
    i = next((j for j, v in enumerate(c) if v), None)
    return dict(
        initial=c[0],
        recovered=int(i is not None) if not c[0] else None,
        sustained=int(all(c[i:])) if i is not None and i < len(c) - 1 else None,
        retained_all=int(all(c)) if c[0] else None,
        stale_relapse=(
            int(any(m["stale_hit10"] for m in seq[i + 1 :]))
            if i is not None and i < len(c) - 1
            else None
        ),
        gold_loss=(
            int(any(not m["hit10"] for m in seq[i + 1 :]))
            if i is not None and i < len(c) - 1
            else None
        ),
        first_later=times[i] if i else None,
        never_gold=int(not any(m["hit10"] for m in seq)),
        gold_always_mixed=int(i is None and any(m["hit10"] for m in seq)),
        exposure_time_average=sum(
            (b - a) * (u["exposure10"] + v["exposure10"]) / 2
            for a, b, u, v in zip(times, times[1:], seq, seq[1:])
        )
        / (times[-1] - times[0]),
    )


def fit(X, y, clusters):
    # OLS with conversation-cluster sandwich covariance, CR1 correction.
    X = np.asarray(X, float)
    n, p = X.shape
    assert np.linalg.matrix_rank(X) == p
    inv = np.linalg.inv(X.T @ X)
    b = np.linalg.lstsq(X, y, rcond=None)[0]
    u = X * (y - X @ b)[:, None]
    g = max(clusters) + 1
    sums = np.zeros((g, p))
    np.add.at(sums, clusters, u)
    cov = inv @ sums.T @ sums @ inv * g / (g - 1) * (n - 1) / (n - p)
    se = np.sqrt(np.maximum(0, np.diag(cov)))
    return b, se, t.ppf(0.975, g - 1)


def analyze():
    T.clear()
    xs = {x["id"]: x for x in benchmark("test")}
    cluster = lambda k: (xs[k]["source"], xs[k]["conversation_id"])
    interaction = {}
    for s in C["systems"]:
        for i in [1, 2, 3, 4, 5, 7, 8, 9, 11, 12, 13, 14, 15, 16]:
            print(s, i, flush=True)
            d = load(i, s)
            base = dict(exp=i, system=s)

            def emit(name, **kw):
                T[name].append(dict(**base, **kw))

            def test(label, m, vals):
                emit(
                    "tests",
                    contrast=label,
                    metric=m,
                    **paired([(cluster(k), a, b) for k, a, b in vals]),
                )

            for v in sorted(set().union(*(g.keys() for g in d.values()))):
                sub = [g[v] for g in d.values() if v in g]
                emit("metrics", variant=v, **aggregate(sub))
                if i == 5:
                    for tier in ["Correction", "Value revision", "Self-repair"]:
                        emit(
                            "revision_types",
                            tier=tier,
                            **aggregate(
                                [g[v] for k, g in d.items() if xs[k]["tier"] == tier]
                            ),
                        )
                if i in [7, 16] and v != "original":
                    a, b = [
                        aggregate([g[j] for g in d.values()]) for j in ["original", v]
                    ]
                    emit(
                        "tradeoff",
                        variant=v,
                        exposure_reduction=1 - b["exposure10"] / a["exposure10"],
                        mrr_retention=b["mrr10"] / a["mrr10"],
                        **transitions(
                            *[
                                [g[j]["hit10"] for g in d.values()]
                                for j in ["original", v]
                            ]
                        ),
                    )
            if i in [1, 2]:
                for a, b in (
                    [("implicit", "explicit"), ("neutral", "explicit")]
                    if i == 1
                    else [
                        ("implicit_alone", "explicit_alone"),
                        ("explicit_alone", "explicit"),
                        ("implicit_alone", "implicit"),
                    ]
                ):
                    valid = [g for g in d.values() if a in g]
                    emit(
                        "transitions",
                        before=a,
                        after=b,
                        n=len(valid),
                        **transitions(
                            *[[g[j]["success"] for g in valid] for j in [a, b]]
                        ),
                    )
                if i == 1:
                    test(
                        "explicit - implicit",
                        "success",
                        [
                            (k, g["explicit"]["success"], g["implicit"]["success"])
                            for k, g in d.items()
                        ],
                    )
                else:
                    for m in ["success", "weighted10", "exposure10", "mrr10"]:
                        vals = [
                            (
                                k,
                                g["explicit"][m] - g["implicit"][m],
                                g["explicit_alone"][m] - g["implicit_alone"][m],
                            )
                            for k, g in d.items()
                        ]
                        test("history interaction", m, vals)
                        interaction[s, m] = {k: a - b for k, a, b in vals}
            if i == 3:
                for m in ["exposure10", "success", "mrr10"]:
                    vals = [
                        (
                            k,
                            sum((j - 1.5) * g[f"count{j}"][m] for j in range(4)) / 5,
                            0.0,
                        )
                        for k, g in d.items()
                    ]
                    test("per mention slope", m, vals)
                    emit(
                        "slopes",
                        metric=m,
                        positive=sum(a > 1e-10 for k, a, b in vals),
                        negative=sum(a < -1e-10 for k, a, b in vals),
                        flat=sum(abs(a) <= 1e-10 for k, a, b in vals),
                    )
            if i == 4:
                review = json.loads(Path("review.json").read_text())["followup"]
                for lag in sorted(
                    {
                        g["explicit"]["meta"]["lag"]
                        for g in d.values()
                        if "explicit" in g
                    }
                ):
                    group = [
                        k
                        for k, g in d.items()
                        if "explicit" in g and g["explicit"]["meta"]["lag"] == lag
                    ]
                    for v in ["explicit", "implicit"]:
                        emit(
                            "followup",
                            lag=lag,
                            variant=v,
                            reviewed=sum(k in review for k in group),
                            **aggregate([d[k][v] for k in group]),
                        )
            if i in [5, 14]:
                cols = [
                    "constant",
                    "words",
                    "turns",
                    "stale_count",
                    "orquac",
                    "topiocqa",
                ]
                cols += (
                    ["self_repair", "value_revision"] if i == 5 else ["cosine_per_0.1"]
                )
                ids = {}
                X = []
                groups = []
                ms = []
                for k, g in d.items():
                    x = xs[k]
                    r = next(iter(g.values()))
                    ms.append(r)
                    groups.append(ids.setdefault(cluster(k), len(ids)))
                    X.append(
                        [
                            1,
                            len(x["question"].split()),
                            len(x["history"]),
                            len(x["stale_passages"]),
                            x["source"] == "orquac",
                            x["source"] == "topiocqa",
                        ]
                        + (
                            [x["tier"] == "Self-repair", x["tier"] == "Value revision"]
                            if i == 5
                            else [10 * r["meta"]["e5_cosine"]]
                        )
                    )
                for m in ["exposure10", "mrr10", "success", "failure10"]:
                    y = np.array([r[m] for r in ms])
                    coef, se, z = fit(X, y, groups)
                    for name, b, e in zip(cols, coef, se):
                        emit(
                            "regression",
                            metric=m,
                            term=name,
                            n=len(ms),
                            clusters=len(ids),
                            estimate=b,
                            low=b - z * e,
                            high=b + z * e,
                            spearman=(
                                spearmanr(np.array(X)[:, -1], y).statistic
                                if name == "cosine_per_0.1"
                                else None
                            ),
                        )
            if i in [9, 15]:
                times = [0, 1, 2, 3, 5, 10] if i == 9 else [1, 2, 3, 5]
                for arm in ["lag"] if i == 9 else ["repeat", "control"]:
                    seqs = {k: [g[arm + str(j)] for j in times] for k, g in d.items()}
                    data = [temporal(seq, times) for seq in seqs.values()]
                    for metric in data[0]:
                        a = [r[metric] for r in data if r[metric] is not None]
                        emit(
                            "trajectories",
                            arm=arm,
                            metric=metric,
                            n=len(a),
                            total=sum(a),
                            average=mean(a) if a else None,
                        )
                    for j, time in enumerate(times[1:], 1):
                        failed = [seq for seq in seqs.values() if not seq[0]["success"]]
                        emit(
                            "recovery",
                            arm=arm,
                            time=time,
                            initial_failures=len(failed),
                            recovered=sum(
                                any(r["success"] for r in seq[1 : j + 1])
                                for seq in failed
                            ),
                            success_change=mean(
                                seq[j]["success"] - seq[j - 1]["success"]
                                for seq in seqs.values()
                            ),
                        )
                    test(
                        arm + " conditional recovery",
                        "success",
                        [
                            (k, int(any(r["success"] for r in seq[1:])), 0)
                            for k, seq in seqs.items()
                            if not seq[0]["success"]
                        ],
                    )
            if i == 11:
                for j in [1, 3, 5, 10]:
                    for arm in ["restore", "indirect"]:
                        emit(
                            "restoration_pilot",
                            arm=arm,
                            lag=j,
                            n=len(d),
                            **{
                                m: mean(
                                    g[f"ordinary_{j}"][m] - g[f"{arm}_{j}"][m]
                                    for g in d.values()
                                )
                                for m in MET
                            },
                        )
            if i == 12:
                for a, b in [
                    ("cleaned", "matched"),
                    ("cleaned", "none"),
                    ("user", "assistant"),
                ]:
                    for m in ["success", "mrr10", "exposure10"]:
                        test(
                            a + " - " + b,
                            m,
                            [(k, g[a][m], g[b][m]) for k, g in d.items() if b in g],
                        )
            if i == 13:
                for m in MET:
                    vals = np.array([[r[m] for r in g.values()] for g in d.values()])
                    emit(
                        "wording",
                        metric=m,
                        n=len(vals),
                        changed=int((np.ptp(vals, axis=1) > 0).sum()),
                        mean_min=vals.min(1).mean(),
                        mean_max=vals.max(1).mean(),
                        mean_range=np.ptp(vals, axis=1).mean(),
                    )
            if i == 16:
                for v in [
                    "selective",
                    "no_restore",
                    "no_clarify",
                    "no_confidence",
                    "unconditional",
                ]:
                    for action in sorted({g[v]["meta"]["action"] for g in d.values()}):
                        emit(
                            "actions",
                            variant=v,
                            action=action,
                            n=sum(g[v]["meta"]["action"] == action for g in d.values()),
                            labelled=sum(
                                g[v]["correct_action"] is not None
                                for g in d.values()
                                if g[v]["meta"]["action"] == action
                            ),
                        )
    for (s, m), vals in interaction.items():
        if s != "bm25":
            T["tests"].append(
                dict(
                    exp=6,
                    system=s,
                    contrast="history interaction vs BM25",
                    metric=m,
                    **paired(
                        [
                            (cluster(k), v, interaction["bm25", m][k])
                            for k, v in vals.items()
                        ]
                    ),
                )
            )
    # Conditional recovery is a proportion. Report a cluster interval only.
    for r in T["tests"]:
        if r["contrast"].endswith("conditional recovery"):
            r["p"] = None
    for i in {r["exp"] for r in T["tests"]}:
        holm([r for r in T["tests"] if r["exp"] == i])
    OUT.mkdir(parents=True, exist_ok=True)
    for name, records in T.items():
        table(OUT / (name + ".csv"), records)


if __name__ == "__main__":
    analyze()
