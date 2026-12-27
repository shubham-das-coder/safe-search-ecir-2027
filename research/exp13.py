"""Controlled correction wording with a fixed positive span."""

from .extraction import extract


def variants(x):
    p = extract(x["question"])
    if not p.topics:
        return
    for key, prefix in {
        "implicit": "",
        "simple": "No.",
        "explicit": f"Not {p.rejected}.",
        "strong": f"Definitely not {p.rejected}.",
        "polite": f"Sorry, not {p.rejected}.",
        "instruction": f"Please ignore {p.rejected}.",
        "frustrated": f"I already said I don't mean {p.rejected}!",
    }.items():
        yield key, (prefix + " " + p.intended).strip(), x["history"], dict(
            synthetic=True, topics=p.topics
        )
