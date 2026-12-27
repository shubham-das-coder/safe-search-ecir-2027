from .extraction import extract, neutral
from .common import *
import re


def clean(x):
    return dict(
        id=x["id"],
        source=x["source"],
        tier=x["tier"],
        question=x["question"],
        conversation=x["conversation_id"],
        history=[[t["question"] or "", t["answer"] or ""] for t in x["history"]],
    )


def turns(h):
    return [" ".join(t).strip() for t in h]


def context(q, h):
    return "\n".join(turns(h) + [q])


def content(s):
    return {w for w in re.findall(r"\w+", s.lower()) if len(w) >= 3} - set(
        "the and but was that who with from this they for about his her she which what where when how one there have had you their its are whose did does him them those other".split()
    )


def returns(topic, q):
    p = extract(q)
    key = content(topic)
    return bool(
        key
        and key <= content(p.intended)
        and not re.search(
            r"\b(not|ignore|forget|except|instead of|rather than)\b", p.intended, re.I
        )
    )


def state(h, q):
    all_topics = {}
    active = set()
    for i, (u, _) in enumerate(h + [[q, ""]]):
        active = {t for t in active if not returns(t, u)}
        if i < len(h):
            for t in extract(u).topics:
                active.add(t)
                all_topics[t] = i
    return all_topics, sorted(active)


def synthetic(h, topic):
    if not h or len(content(topic)) < 2 or re.search(r"\band the\b", topic, re.I):
        return
    if any(topic.lower() in t.lower() for t in turns(h)):
        return
    alt = (
        "that earlier topic"
        if len(topic.split()) < 5
        else "that other previously discussed topic"
    )
    if abs(len(alt.split()) - len(topic.split())) > 2:
        return
    for n in range(4):
        hist = [t.copy() for t in h]
        for j in range(3):
            hist[-min(j + 1, len(hist))][0] += (
                " (Set aside " + (topic if j < n else alt) + ".)"
            )
        yield hist


def audit(xs, path):
    records = []
    for x in xs:
        q = x["question"]
        h = x["history"]
        if x["tier"] == "Follow-up" or x["tier"].startswith("Return"):
            candidates = [u for u, a in h if extract(u).topics]
            q = candidates[-1] if candidates else (h[-1][0] if h else "")
        p = extract(q)
        records.append(
            dict(
                id=x["id"],
                tier=x["tier"],
                source=x["source"],
                final=x["question"],
                original=q,
                intended=p.intended,
                rejected=p.topics,
                implicit=p.intended,
                neutral=neutral(q, p) if p.topics else None,
                reason=p.reason,
                manual_decision="",
            )
        )
    save(path / "extraction.json", records)
    save(path / "manual.json", stratify(records, 100))
    save(
        path / "coverage.json",
        dict(
            Counter(
                f"{r['source']} / {r['tier']} / {r['reason'] or 'eligible'}"
                for r in records
            )
        ),
    )
