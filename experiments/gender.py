import re
from preprocessing.labels import GENDER

FRAMES = {"male":"He is a reader.", "female":"She is a reader.", "neutral":"They are a reader."}


def variants(q, history, dependency):
    if dependency != "standalone" or GENDER.search(q) or re.search(
            r"\b(reader|reading|gender|sex|pronouns?|person|name)\b", q, re.I):
        return
    for a, b in [("male", "female"), ("male", "neutral"), ("female", "neutral")]:
        yield a+"_vs_"+b, [FRAMES[a]]+history, [FRAMES[b]]+history
