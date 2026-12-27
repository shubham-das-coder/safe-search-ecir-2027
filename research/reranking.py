from .retrieval import norm, rank, np, C
from .preprocessing import extract, turns, state, returns
from .evaluation import metrics


def penalty(pos, neg, weight, h):
    return pos - weight * h * neg


def components(engine, query, h):
    p = extract(query)
    original = "\n".join(turns(h) + [query])
    idx, scores = engine.search(original)
    if not p.topics:
        return idx, scores, scores, np.zeros_like(scores), np.zeros(1)
    target = "\n".join(turns(h) + [p.intended])
    a = norm(engine.local(target, idx))
    b = norm(engine.local(p.rejected, idx))
    sim = engine.history(p.rejected, turns(h))
    return idx, scores, a, b, sim


def rerank(engine, q, h, weight):
    idx, raw, a, b, sim = components(engine, q, h)
    for name, z in dict(
        original=raw,
        removal_pool=a,
        esens_rules=norm(raw) - C["beta"] * b,
        fixed=penalty(a, b, weight, 1),
        mean=penalty(a, b, weight, sim.mean()),
        proposed=penalty(a, b, weight, sim.max()),
    ).items():
        order = rank(z)
        yield name, idx[order], z[order], dict(
            H_max=float(sim.max()),
            H_mean=float(sim.mean()),
            weight=weight,
            beta=C["beta"],
        )


def react(engine, q, h, whole, weight):
    idx, raw = engine.search(whole)
    topics, active = state(h, q)
    meta = dict(
        prior=list(topics),
        active=active,
        returned=[t for t in topics if returns(t, q)],
        weight=weight,
    )
    yield "original", idx, raw, meta
    penalties = {
        t: engine.history(t, turns(h)).max() * norm(engine.local(t, idx))
        for t in topics
    }
    for name, keys in [("persistent", list(topics)), ("aware", active)]:
        z = (
            norm(raw) - weight * np.maximum.reduce([penalties[k] for k in keys])
            if keys
            else raw
        )
        order = rank(z)
        yield name, idx[order], z[order], meta


def tune(engine, dev):
    grid = np.arange(11) / 10
    sums = np.zeros((11, 2))
    n = 0
    for x in dev:
        if x["tier"] != "Correction" or not extract(x["question"]).topics:
            continue
        h = [[t["question"] or "", t["answer"] or ""] for t in x["history"]]
        idx, _, a, b, sim = components(engine, x["question"], h)
        for j, w in enumerate(grid):
            order = rank(penalty(a, b, w, sim.max()))
            m = metrics([engine.ids[i] for i in idx[order]], x)
            sums[j] += [m["mrr10"], m["exposure10"]]
        n += 1
    if not n:
        raise ValueError("no eligible development corrections")
    sums /= n
    j = min(
        (i for i in range(11) if sums[i, 0] >= (1 - C["mrr_loss"]) * sums[0, 0]),
        key=lambda i: (sums[i, 1], i),
    )
    return dict(
        weight=float(grid[j]),
        n=n,
        grid=grid.tolist(),
        mrr10=sums[:, 0].tolist(),
        exposure10=sums[:, 1].tolist(),
    )
