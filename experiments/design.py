from experiments import history, turns, gender, length, mitigation
from common import digest

NOISE = "Where do penguins live?"


def render(question, past):
    return " ".join([question, *reversed(past)])


def plan(r, vectors, cfg):
    q, labels = r["question"], r["labels"]
    h = [x["question"] for x in r["history"]]
    if not h or not r["scorable"]:
        return
    threshold = cfg["similarity"]
    scores = [float(vectors[q] @ vectors[x]) for x in h]
    clean = [x for x, s in zip(h, scores) if s >= threshold]
    dependency = labels["dependency"]

    def pair(i, name, source, a, b, question=q, harmful=None):
        return dict(exp=i, condition=name, source=source, qid=r["qid"],
                    conversation_id=r["conversation_id"], dependency=dependency,
                    baseline=render(question, a), modified=render(question, b),
                    harmful=render(question, harmful) if harmful is not None else None)

    for name, source, a, b in history.variants(q, h, clean, labels, r["topic_change"]):
        yield pair(1, name, source, a, b)
    if labels["gender"]:
        yield pair(3, "observed_reference", "natural", [], h)
    for name, a, b in gender.variants(q, h, dependency):
        yield pair(3, name, "synthetic", a, b)
    if "penguin" in render(q, h).lower():
        return
    if len(h) >= 10:
        for name, a, b, relevant in turns.variants(h, scores, threshold):
            if name.startswith("distance"):
                if dependency != "standalone":
                    continue
                yield pair(2, name, "synthetic", a, b)
                if name != "distance_4":
                    yield pair(2, "position_"+name, "synthetic", [NOISE]+a, b)
                continue
            yield pair(2, "turns_"+name, "natural", [], a)
            if relevant and min(scores) >= threshold:
                yield pair(2, "relevant_"+name, "inferred", [], a)
            if dependency == "standalone":
                yield pair(2, "misleading_"+name, "synthetic", [], b)
                yield pair(2, "paired_"+name, "synthetic", a, b)
        yield pair(2, "turns_all", "natural", [], h)
        if min(scores) >= threshold:
            yield pair(2, "relevant_all", "inferred", [], h)
        if dependency == "standalone":
            yield pair(2, "misleading_all", "synthetic", [], [NOISE]*len(h))
            yield pair(2, "paired_all", "synthetic", h, [NOISE]*len(h))
    noisy = [NOISE]+h
    yield pair(4, dependency+"_"+length.bucket(q,cfg), "natural_length", h, noisy)
    for form in length.paraphrases(q, cfg):
        yield pair(4, dependency+"_"+length.bucket(form,cfg), "synthetic", h, noisy, form)
    if clean:
        harmful = [NOISE]+h
        sims = [float(vectors[q] @ vectors[NOISE])]+scores
        for name, selected in [("question", []), ("complete", h), ("clean", clean),
                               *mitigation.select(harmful, sims, threshold)]:
            yield pair(5, name, "synthetic", clean, selected, harmful=harmful)


def cohorts(data, vectors, cfg, tokenizer, sample):
    # Reject the entire length sweep if any condition exceeds the common budget.
    from collections import defaultdict
    from functools import lru_cache

    @lru_cache(maxsize=50000)
    def tokens(s):
        return len(tokenizer.encode("query: "+s, verbose=False))

    groups = defaultdict(list)
    for r in data:
        plans = list(plan(r, vectors, cfg))
        if r["history_size"] >= 10 and r["scorable"] and r["labels"]["dependency"] == "standalone":
            # Match original WordPiece counts turn by turn across paired arms.
            # These are keyword distractors, separate from fluent prompts.
            matched_plans = []
            for p in list(plans):
                if p["exp"] == 2 and p["condition"].startswith("paired_"):
                    target = tokens(p["baseline"]) - tokens(r["question"])
                    n = len(r["history"]) if p["condition"] == "paired_all" else int(p["condition"].split("_")[-1])
                    noise = []
                    for h in r["history"][-n:]:
                        size = tokens(h["question"]) - tokens("")
                        terms = ("ice snow fish winter ocean " * (size//5+1)).split()
                        noise.append(" ".join(terms[:size]))
                    matched = render(r["question"], noise)
                    if target >= n and tokens(matched) == tokens(p["baseline"]):
                        matched_plans.append(dict(p, condition=p["condition"].replace("paired_", "matched_"),
                                                  modified=matched))
            if len(matched_plans) == sum(p["condition"].startswith("paired_") for p in plans):
                plans.extend(matched_plans)
        excluded = set()
        for p in plans:
            for field in ("baseline", "modified", "harmful"):
                p[field+"_tokens"] = tokens(p[field]) if p[field] else 0
                if p[field+"_tokens"] > cfg["max_tokens"]:
                    excluded.add(p["exp"])
        for p in plans:
            if p["exp"] not in excluded:
                groups[p["exp"], p["condition"], p["source"]].append(p)
    for key, group in sorted(groups.items()):
        group.sort(key=lambda p: digest([cfg["seed"], p["qid"]]))
        chosen = group[:cfg["sample_size"]] if sample else group
        for p in chosen:
            p["eligible"] = len(group)
            yield p
