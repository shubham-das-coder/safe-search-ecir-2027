import math

KEYS = ("mrr10", "recall100", "ndcg10")


def score(hits, refs):
    if not refs:
        raise ValueError("Unjudged query")
    positions = {d:i for i,(d,_) in enumerate(hits[:100],1)}
    ranks = {d:positions.get(d) for d in sorted(set(refs))}
    top = [r for r in ranks.values() if r and r <= 10]
    ideal = sum(1/math.log2(i+2) for i in range(min(10,len(ranks))))
    return dict(ranks=ranks, mrr10=1/min(top) if top else 0.,
                recall100=sum(r is not None for r in ranks.values())/len(ranks),
                ndcg10=sum(1/math.log2(i+1) for i in top)/ideal)


def compare(plan, rankings, refs):
    p = plan.copy()
    for side in ("baseline","modified","harmful"):
        if p[side]:
            hits = rankings[p[side]]
            p[side+"_result"] = dict(hits=hits, **score(hits, refs))
    a, b = p["baseline_result"], p["modified_result"]
    left, right = ({x for x,_ in rank["hits"][:10]} for rank in (a,b))
    p["jaccard10"] = len(left & right)/len(left | right) if left | right else 1.
    p["shifts"] = {d:(b["ranks"][d] or 101)-(v or 101) for d,v in a["ranks"].items()}
    p["rank_shift"] = sum(p["shifts"].values())/len(p["shifts"])
    for k in KEYS:
        p[k+"_damage"] = a[k]-b[k]
        if p["harmful"]:
            h = p["harmful_result"][k]
            p[k+"_recovery"] = 100*(b[k]-h)/(a[k]-h) if a[k]>h else None
    return p
