import re
from dataclasses import dataclass


@dataclass(frozen=True)
class Parse:
    intended: str
    topics: tuple = ()
    reason: str = ""

    @property
    def rejected(self):
        return " ; ".join(self.topics)


MARK = r"(?:not|forget(?: about)?|instead of|rather than|ignore|i (?:do not|don['’]t|didn['’]t) mean|i wasn't asking about|excluding|without mentioning)"
PREFIX = r"(?:(?:no|wait|sorry|oops|hmm|uh|hold on|actually|i mixed myself up there)[,!. ]+\s*)*"


def extract(q):
    q = q.strip()

    def fail(why):
        return Parse(q, (), why)

    m = re.match(
        PREFIX
        + MARK
        + r"\s+(.+?)(?:[.;!?]\s+(?=[^\W\d])|,\s+(?=(?:but |i mean|i want|i had |i['’]m asking|back to )))(.+)$",
        q,
        re.I,
    )
    if m:
        trap, pos = m.groups()
        pos = re.sub("^but ", "", pos, flags=re.I)
    else:
        m = re.match(
            r"(.+?)(?:\s*[,;:—-]\s*|\s+(?=instead of |rather than ))"
            + MARK
            + r"\s+(.+?)\s*([.?!]?)$",
            q,
            re.I,
        )
        if not m:
            return fail("no clear clause boundary")
        pos, trap, end = m.groups()
        if end and not pos.endswith((".", "?", "!")):
            pos += end
    if re.search(
        r"\b(?:wasn['’]t|isn['’]t|neither|but|only|just|until|necessarily)\b|[?;!]",
        trap,
        re.I,
    ) or re.search(r"^(?:not |and not |either\b)|,\s*not ", pos, re.I):
        return fail("scope ambiguity")
    # A trap must never span another sentence or contain an intent switch.
    if re.search(
        r"[.:;?!]\s|:\b|—\s*(?!and not)|\b(?:i mean[t]?|i want|back to|staying on|what|which|where|either\s+\w)\b",
        trap,
        re.I,
    ):
        return fail("uncertain rejection boundary")
    if re.search(r"\b(?:not|forget|ignore)\b", pos, re.I) or re.match(
        r"^(?:and |either\b)", pos, re.I
    ):
        return fail("residual rejection")
    chunks = re.split(
        r"\s*(?:,|—|\s+-)\s*(?:and )?" + MARK + r"\s+|\s+and not\s+", trap, flags=re.I
    )
    topics = tuple(re.sub(r"\s+either$", "", x.strip(), flags=re.I) for x in chunks)
    if any(
        re.fullmatch(
            r"(?:(?:the|that|this|other|wrong|right|same|first|second) )*(?:one|person|it|that|this|him|her|them|you|he|she|those|these|there|who i meant)",
            t,
            re.I,
        )
        or not re.search(r"\w", t)
        or re.search(r"\bnot\b", t, re.I)
        for t in topics
    ):
        return fail("unresolved referent or nested negation")
    if len(pos.split()) < 2 or any(t.lower() in pos.lower() for t in topics):
        return fail("weak or overlapping target")
    return Parse(pos.strip(), topics)


def neutral(q, p):
    n = len(q.split()) - len(p.intended.split())
    for a in [
        "",
        "please help me with this question",
        "please give me a clear answer to this question",
        "i would appreciate your help with the following question if you have time",
        "i would be grateful if you could help me with the following question and provide a clear answer",
    ]:
        for b in [
            "",
            "please",
            "thank you",
            "if you can",
            "if you have time",
            "if you have the time",
            "if you have a moment please",
            "if you have the time to spare",
        ]:
            if len((a + " " + b).split()) == n:
                return " ".join(filter(None, [a, b, p.intended]))
