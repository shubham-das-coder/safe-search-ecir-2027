import numpy as np
from evaluation.metrics import KEYS


def bootstrap(ids, delta, cfg):
    _, ix = np.unique(ids, return_inverse=True)
    sizes, sums = np.bincount(ix), np.bincount(ix, weights=delta)
    if len(sizes) < 2:
        return None, None, None
    rng = np.random.default_rng(cfg["seed"])
    samples = []
    for i in range(0, cfg["bootstrap"], 128):
        draw = rng.integers(len(sizes), size=(min(128,cfg["bootstrap"]-i),len(sizes)))
        samples.extend(sums[draw].sum(1)/sizes[draw].sum(1))
    lo, hi = np.quantile(samples,[.025,.975])
    return float(lo), float(hi), bool(lo>0 or hi<0)


def summarize(rows, cfg):
    for k in KEYS:
        for left, right in ([("baseline","modified"), ("baseline","harmful"), ("harmful","modified")]
                            if rows[0]["harmful"] else [("baseline","modified")]):
            a, b = (np.array([x[s+"_result"][k] for x in rows]) for s in (left,right))
            d = a-b
            ids = [x["conversation_id"] for x in rows]
            lo,hi,sig = bootstrap(ids,d,cfg)
            rec = [x[k+"_recovery"] for x in rows if x.get(k+"_recovery") is not None]
            yield dict(metric=k, contrast=left+"_vs_"+right, eligible=rows[0]["eligible"],
                       n=len(rows), conversations=len(set(ids)), baseline_mean=float(a.mean()),
                       modified_mean=float(b.mean()), damage=float(d.mean()),
                       harm_pct=float(100*(d>0).mean()), ci_low=lo, ci_high=hi, significant=sig,
                       dz=float(d.mean()/d.std(ddof=1)) if len(d)>1 and d.std(ddof=1)>0 else None,
                       recovery_pct=float(np.mean(rec)) if rec and left=="baseline" and right=="modified" else None,
                       recovery_n=len(rec), **{field:float(np.mean([x[field] for x in rows]))
                       if (left,right)==("baseline","modified") else None
                       for field in ("jaccard10","rank_shift")})
