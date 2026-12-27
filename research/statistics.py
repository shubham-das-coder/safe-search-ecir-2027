from .common import C, defaultdict
import numpy as np
from scipy.stats import spearmanr


def paired(pairs):
    # Preserve query weighting while resampling complete conversations
    clusters = defaultdict(list)
    for key, a, b in pairs:
        clusters[key].append(a - b)
    sums = np.array([sum(g) for g in clusters.values()])
    counts = np.array([len(g) for g in clusters.values()])
    baseline = np.mean([b for _, a, b in pairs])
    delta = sums.sum() / len(pairs)
    out = dict(
        n=len(pairs),
        clusters=len(sums),
        delta=delta,
        relative=delta / baseline if baseline else None,
        low=None,
        high=None,
        p=None,
        holm=None,
    )
    if len(sums) < 2:
        return out
    rng = np.random.default_rng(C["seed"])
    draws = C["resamples"]
    bootstrap = []
    extreme = 0
    for start in range(0, draws, 256):
        idx = rng.integers(len(sums), size=(min(256, draws - start), len(sums)))
        bootstrap.extend(sums[idx].sum(1) / counts[idx].sum(1))
        flip = 2 * rng.integers(2, size=idx.shape) - 1
        extreme += int((abs((flip * sums).sum(1)) >= abs(sums.sum()) - 1e-12).sum())
    out.update(
        low=np.percentile(bootstrap, 2.5),
        high=np.percentile(bootstrap, 97.5),
        p=(1 + extreme) / (1 + draws),
    )
    return out


def holm(rows):
    family = sorted([r for r in rows if r["p"] is not None], key=lambda r: r["p"])
    prev = 0
    for i, r in enumerate(family):
        prev = max(prev, min(1.0, r["p"] * (len(family) - i)))
        r["holm"] = prev


def contrasts(e, rs, descriptives=None):
    groups = defaultdict(dict)
    for r in rs:
        groups[r["id"]][r["variant"]] = r
    designs = {
        1: ["explicit implicit", "explicit neutral", "neutral implicit"],
        2: [
            "explicit implicit",
            "explicit_alone implicit_alone",
            "explicit implicit explicit_alone implicit_alone",
        ],
        3: [f"count{i} count0" for i in range(1, 4)],
        4: ["explicit implicit"],
        5: [],
        7: [
            "proposed " + v
            for v in "original removal_pool fixed mean esens_rules removal_end".split()
        ]
        + ["removal_end original"],
        8: ["aware persistent", "aware original", "persistent original"],
    }
    out = []
    if descriptives is not None:
        for design in designs[e]:
            keys = design.split()
            for metric in rs[0]["metrics"]:
                if metric == "annotated":
                    continue
                samples = defaultdict(list)
                for g in groups.values():
                    if not all(k in g for k in keys):
                        continue
                    values = [g[k]["metrics"][metric] for k in keys]
                    if None in values:
                        continue
                    a, b, *rest = values
                    if rest:
                        a, b = a - b, rest[0] - rest[1]
                    r = g[keys[0]]
                    for subgroup in [
                        "pooled",
                        r["source"],
                        r["tier"],
                        r["source"] + "/" + r["tier"],
                    ]:
                        samples[subgroup].append((a, b))
                for subgroup, values in samples.items():
                    a, b = np.mean(values, axis=0)
                    descriptives.append(
                        dict(
                            system=rs[0]["system"],
                            group=subgroup,
                            contrast=(
                                "history amplification"
                                if len(keys) == 4
                                else " minus ".join(keys)
                            ),
                            metric=metric,
                            n=len(values),
                            left=a,
                            right=b,
                            delta=a - b,
                            relative=(a - b) / b if abs(b) > 1e-12 else None,
                        )
                    )
    for metric in ["exposure10", "mrr10", "stale_hit10"]:
        for design in designs[e]:
            keys = design.split()
            pairs = []
            for g in groups.values():
                if not all(k in g for k in keys):
                    continue
                values = [g[k]["metrics"][metric] for k in keys]
                if None in values:
                    continue
                a, b, *rest = values
                if rest:
                    a, b = a - b, rest[0] - rest[1]
                pairs.append((g[keys[0]]["conversation"], a, b))
            if pairs:
                out.append(
                    dict(
                        metric=metric,
                        contrast=(
                            "history amplification"
                            if len(keys) == 4
                            else " minus ".join(keys)
                        ),
                        **paired(pairs),
                    )
                )
    return out


def frequency(rs):
    g = defaultdict(dict)
    for r in rs:
        g[r["id"]][int(r["variant"][-1])] = r["metrics"]["exposure10"]
    y = [
        v[i]
        for v in g.values()
        if len(v) == 4 and None not in v.values()
        for i in range(4)
    ]
    return dict(
        complete=sum(len(v) == 4 for v in g.values()),
        labelled=len(y) // 4,
        descriptive_spearman=(
            float(spearmanr(list(range(4)) * (len(y) // 4), y).statistic)
            if len(set(y)) > 1
            else None
        ),
    )


def adjusted(rs):
    out = {}
    for metric in ["mrr10", "exposure10", "failure10"]:
        valid = [r for r in rs if r["metrics"][metric] != None]
        if not valid:
            continue
        names = [
            "intercept",
            "Self-repair",
            "Value revision",
            "length",
            "turns",
            "stale_count",
        ] + sorted({r["source"] for r in valid})[1:]
        X = np.array(
            [
                [
                    1,
                    r["tier"] == names[1],
                    r["tier"] == names[2],
                    r["length"],
                    r["turns"],
                    r["stale_count"],
                ]
                + [r["source"] == s for s in names[6:]]
                for r in valid
            ]
        )
        coef, _, rank, _ = np.linalg.lstsq(
            X, [r["metrics"][metric] for r in valid], rcond=None
        )
        out[metric] = dict(
            n=len(valid),
            rank=int(rank),
            coefficients=dict(zip(names, coef)) if rank == len(names) else None,
        )
    return out
