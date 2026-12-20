"""Paired history effects. Resample whole conversations jointly across cells."""
from collections import defaultdict

import numpy as np


def contrasts(observations, draws=10000):
    # Input: (conversation, history length, topic status, all minus question).
    # Each question contributes to several margins, so never resample cells separately.
    groups = defaultdict(lambda: np.zeros((9, 2)))
    for cid, length, status, delta in observations:
        cells = [0]
        topic = {"same": 1, "change": 2}.get(status)
        size = 3 if length <= 3 else 4 if length >= 7 else None
        if topic:
            cells.append(topic)
        if size:
            cells.append(size)
        if topic and size:
            cells.append(5 + (size-3)*2 + topic-1)
        groups[cid][cells] += [delta, 1]
    if not groups:
        return
    data = np.stack(list(groups.values()))
    definitions = {
        "all minus question": {0: 1},
        "change minus same": {2: 1, 1: -1},
        "long minus short": {4: 1, 3: -1},
        "long minus short on change": {8: 1, 6: -1},
        "long minus short on same": {7: 1, 5: -1},
        "interaction": {8: 1, 7: -1, 6: -1, 5: 1},
    }
    rng = np.random.default_rng(42)
    values = []
    for start in range(0, draws, 128):
        index = rng.integers(len(data), size=(min(128, draws-start), len(data)))
        values.append(data[index].sum(axis=1))
    totals = np.concatenate([data.sum(axis=0, keepdims=True), *values])
    with np.errstate(invalid="ignore"):
        means = totals[:, :, 0] / totals[:, :, 1]
    for name, weights in definitions.items():
        cols = list(weights)
        minimum = int((data[:, cols, 1] > 0).sum(axis=0).min())
        estimates = means[:, cols] @ list(weights.values())
        valid = estimates[1:][np.isfinite(estimates[1:])]
        lo = hi = None
        if minimum >= 2 and len(valid) >= .95 * draws:
            lo, hi = np.quantile(valid, [.025, .975])
        yield dict(contrast=name, estimate=float(estimates[0]) if minimum else None,
                   min_cell_conversations=minimum, valid_draws=len(valid), ci_low=lo, ci_high=hi)
