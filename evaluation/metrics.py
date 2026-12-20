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
