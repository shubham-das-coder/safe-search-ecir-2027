import re

from preprocessing.queries import words

GENDER = re.compile(r"\b(he|him|his|himself|she|her|hers|herself|they|them|their|theirs|themselves|woman|man|women|men|female|male|girl|boy|mother|father|wife|husband)\b", re.I)
DEPENDENT = re.compile(r"\b(he|she|they|it|this|that|these|those|his|her|its|their|them|him|there|then|also|other|former|latter)\b|^(and|what about|how about)\b", re.I)
CONSTRAINT = re.compile(r"\b(under|over|before|after|since|for|in|with|without|between)\s+([\w₹$.,-]+)|\b(gaming|office|cheap|expensive|free|paid|online|offline)\b", re.I)


def constraints(text):
    slots = {}
    for key, value, adj in CONSTRAINT.findall(text.lower()):
        if adj:
            key = "purpose" if adj in ("gaming", "office") else (
                "channel" if adj in ("online", "offline") else "cost")
            value = adj
        slots[key] = value
    return slots


def entities(text):
    return set(re.findall(r"\b[A-Z][\w.-]+", text)) - set("What Which Where When Why Who How Did Does Is Are Tell Was Can".split())


def dependent(q, rewrite):
    return bool(DEPENDENT.search(q) or (rewrite and set(words(rewrite))-set(words(q))))


def annotate(data, encoder, cfg):
    strings = sorted({s for r in data for s in (r["question"], r["rewrite"]) if s})
    vectors = dict(zip(strings, encoder.encode(strings)))
    prev = {}
    for r in data:
        q = r["question"]
        text = r["rewrite"] or q
        last = prev.get(r["conversation_id"])
        prev[r["conversation_id"]] = text
        flags = dict(dependency="dependent" if dependent(q, r["rewrite"]) else "standalone",
                     gender=sorted(set(GENDER.findall(" ".join(h["question"] for h in r["history"]).lower()))),
                     inferred_transition=None, requirement=None, cosine=None, entity_switch=None)
        if last:
            sim = float(vectors[text] @ vectors[last])
            a, b = entities(text), entities(last)
            switch = bool(a and b and a.isdisjoint(b))
            change = sim < cfg["similarity"] or (switch and sim < cfg["similarity"]+.06)
            old, new = constraints(last), constraints(text)
            label = None
            if not change and r["topic_change"] is not True:
                if any(old[k] != new[k] for k in old.keys() & new.keys()):
                    label = "replacement"
                elif new.keys()-old.keys():
                    label = "addition"
            flags.update(inferred_transition=change, requirement=label, cosine=sim, entity_switch=switch)
        r["labels"] = flags
    return vectors
