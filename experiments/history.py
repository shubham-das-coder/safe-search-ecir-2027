def variants(q, history, clean, labels, topic):
    yield "complete", "natural", [], history
    if clean:
        yield "relevant", "inferred", [], clean
    transition = topic if topic is not None else labels["inferred_transition"]
    if transition:
        yield "topic_change", "annotated" if topic is not None else "inferred", [], history
    if labels["cosine"] is not None and not clean:
        yield "irrelevant", "inferred", [], history
    if labels["requirement"]:
        yield "requirement_"+labels["requirement"], "inferred", [], history
    # Independent prompts precede the intact conversation, preserving antecedents.
    for name, control, noise in [
        ("irrelevant", [], ["How are violin bows made?"]),
        ("topic_change", ["What should I read next?"], ["Who invented the telephone?"]),
        ("requirement_addition", ["Suggest laptops.", "Suggest laptops."],
         ["Suggest laptops.", "Suggest laptops under ₹50,000."]),
        ("requirement_replacement", ["Suggest gaming laptops.", "Suggest gaming laptops."],
         ["Suggest gaming laptops.", "Suggest office laptops."])]:
        if not any(w in q.lower() for w in ("laptop", "violin", "telephone")):
            yield name, "synthetic", control+history, noise+history
