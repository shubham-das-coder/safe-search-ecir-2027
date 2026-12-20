from preprocessing.queries import words


def bucket(q, cfg):
    n = len(words(q))
    return "short" if n <= cfg["short_max"] else "medium" if n <= cfg["medium_max"] else "long"


def paraphrases(q, cfg):
    # Preserve the complete embedded direct question.
    forms = [q, "Please answer this question: "+q,
             "Could you please help me by answering the following question: "+q]
    if [bucket(x, cfg) for x in forms] != ["short", "medium", "long"]:
        forms[1] = "Please answer the following question: "+q
    if [bucket(x, cfg) for x in forms] == ["short", "medium", "long"]:
        yield from forms
