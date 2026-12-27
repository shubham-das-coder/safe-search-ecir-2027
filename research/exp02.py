"""Compare explicit and implicit corrections with and without history."""


def variants(run, q, p):
    yield run(2, "explicit")
    yield run(2, "implicit", p.intended)
    yield run(2, "explicit_alone", q, [])
    yield run(2, "implicit_alone", p.intended, [])
