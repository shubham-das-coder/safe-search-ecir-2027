"""Produce small, separate tables from complete runs without loading ranked hits into RAM."""
from collections import Counter, defaultdict
from statistics import mean

from common import rows
from evaluation.contrasts import contrasts


def length_band(n):
    return ("01-03", "04-06", "07-09", "10-12", "13+")[min((n-1)//3, 4)]


def metadata(source):
    counts = Counter()
    info = {}
    for row in rows(source):
        cid = row["conversation_id"]
        info[row["qid"]] = (row["history_size"], row["turn_id"], counts[cid],
                            row["topic_change"], cid)
        counts[cid] += row["topic_change"] is True
    return info


def load_run(path, source, modes):
    info = metadata(source)
    questions = {}
    config = None
    for r in rows(path):
        key = tuple(r[k] for k in ("dataset", "split", "retriever", "collection", "threshold",
                                   "top_k", "llm", "corpus_sha256", "llm_revision"))
        if config is None:
            config = key
        if key != config or r["mode"] not in modes:
            raise ValueError(f"Inconsistent run in {path}")
        qid = r["qid"]
        n, turn, prior, label, cid = info[qid]
        if (n, turn, label, cid) != (r["history_size"], r["turn_id"], r["topic_change"], r["conversation_id"]):
            raise ValueError(f"Source mismatch for {qid}")
        if r["dataset"] == "qrecc":
            prior = r["previous_predicted_changes"]
            label = r["predicted_change"]
        status = "unknown" if label is None else "change" if label else "same"
        q = questions.setdefault(qid, dict(cid=cid, n=n, turn=turn, prior=prior, status=status,
                                           similarity=r["adjacent_cosine"], scores={}))
        if r["mode"] in q["scores"]:
            raise ValueError(f"Duplicate {qid} {r['mode']}")
        q["scores"][r["mode"]] = {k: v for k, v in r["retrieval"].items() if k != "ranks"}
        q["scores"][r["mode"]].update(r["generation"] or {})
    if not questions or any(set(q["scores"]) != set(modes) for q in questions.values()):
        raise ValueError(f"Missing conditions in {path}. Resume the experiment.")
    return questions


def comparisons(q):
    n, status = q["n"], q["status"]
    for mode in ("all", "recent", "adaptive"):
        for group in ("overall", status):
            yield "overview", group, "question", mode
        if mode != "all":
            for group in ("overall", status):
                yield "mitigation", group, "all", mode
    for table, group in [("length", length_band(n)), ("turn", q["turn"]),
                         ("prior_changes", min(3, q["prior"]))]:
        yield table, group, "question", "all"
    yield "length_by_topic", length_band(n)+" / "+status, "question", "all"
    # Identical eligible questions for every history budget, including the full history.
    if n >= 10:
        for mode in ("last_1", "last_2", "recent", "last_5", "last_10", "all"):
            for group in ("overall", status):
                yield "windows", group, "question", mode
    for mode in q["scores"]:
        if mode.startswith("adaptive_"):
            for group in ("overall", status):
                yield "thresholds", group, "all", mode


def summarize(questions, thresholds, draws=10000):
    buckets = defaultdict(list)
    samples = defaultdict(list)
    tables = defaultdict(list)
    for qid, q in questions.items():
        scores = q["scores"]
        for table, group, baseline, mode in comparisons(q):
            for metric, left in scores[baseline].items():
                if metric not in scores[mode]:
                    continue
                right = scores[mode][metric]
                buckets[table, group, baseline, mode, metric].append((q["cid"], left, right))
                if (table, group, mode) == ("overview", "overall", "all"):
                    samples[metric].append((q["cid"], q["n"], q["status"], right-left))
        tables["questions"].append(dict(qid=qid, history=q["n"], turn=q["turn"], topic=q["status"],
            prior_changes=q["prior"], similarity=q["similarity"],
            **{mode: scores[mode]["mrr10"] for mode in ("question","all","recent","adaptive")},
            delta=scores["all"]["mrr10"]-scores["question"]["mrr10"]))
    for (table, group, baseline, mode, metric), pairs in sorted(buckets.items()):
        ids, a, b = zip(*pairs)
        tables[table].append(dict(group=group, baseline=baseline, mode=mode, metric=metric,
            questions=len(ids), conversations=len(set(ids)), baseline_mean=mean(a), mode_mean=mean(b),
            delta=mean(b)-mean(a), harm_pct=100*mean(y<x for x,y in zip(a,b))))
    for metric, observations in samples.items():
        for row in contrasts(observations, draws):
            tables["contrasts"].append(dict(metric=metric, **row))
    if thresholds:
        tables["detector"] = detector([(q["status"]=="change", q["similarity"]) for q in questions.values()
                                      if q["status"] != "unknown"], thresholds)
    return tables


def detector(observations, thresholds):
    result = []
    for t in thresholds:
        labels = [(label, sim<t) for label, sim in observations]
        tp = sum(a and b for a,b in labels)
        positive = sum(a for a,b in labels)
        predicted = sum(b for a,b in labels)
        result.append(dict(threshold=t, labeled=len(labels), changes=positive,
            predicted=predicted, precision=tp/predicted if predicted else None,
            recall=tp/positive if positive else None,
            f1=2*tp/(positive+predicted) if positive+predicted else None))
    return result
