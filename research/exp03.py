"""Vary the number of historical reminders."""
from .preprocessing import synthetic


def variants(run, q, h, p):
    for topic in p.topics:
        group = list(synthetic(h, topic))
        if group:
            for j, hist in enumerate(group):
                yield run(3, f"count{j}", q, hist, synthetic=True, topic=topic)
            break
