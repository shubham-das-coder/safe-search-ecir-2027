from collections import Counter


def fuse(a, b, k=60):
    scores = Counter()
    for ranking in (a, b):
        for rank, (doc, _) in enumerate(ranking, 1):
            scores[doc] += 1/(k+rank)
    return sorted(scores.items(), key=lambda v: (-v[1], v[0]))[:100]
