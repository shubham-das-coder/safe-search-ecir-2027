"""Compare unmodified revisions by type."""


def variants(run, tier):
    if tier in ["Correction", "Self-repair", "Value revision"]:
        yield run(5, "original")
