import numpy as np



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
