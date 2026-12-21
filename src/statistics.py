from collections import defaultdict

import numpy as np


def bootstrap(pairs):
    if not pairs:
        return None, None, None
    groups = defaultdict(list)
    for conversation, d in pairs:
        groups[conversation].append(d)
    sums, counts = np.array([(sum(a), len(a)) for a in groups.values()]).T
    rng = np.random.default_rng(42)
    samples = []
    for _ in range(20):
        draws = rng.integers(len(groups), size=(100, len(groups)))
        samples.extend(sums[draws].sum(1) / counts[draws].sum(1))
    return (
        float(sums.sum() / counts.sum()),
        *np.percentile(samples, [2.5, 97.5]).tolist(),
    )
