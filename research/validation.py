from .common import *


def validate():
    report = {}
    errors = []
    ids = {}
    for s in C["sources"]:
        seen = ids[s] = set()
        texts = set()
        stats = Counter()
        for d in corpus(s):
            key = d["doc_id"]
            stats["rows"] += 1
            for field in ["title", "text", "section", "doc_id"]:
                if not d.get(field):
                    stats["empty_" + field] += 1
            if not key or key in seen or not d["text"].strip():
                errors.append([s, key])
            seen.add(key)
            texts.add(hashlib.sha256(d["text"].encode()).digest())
        stats["duplicate_text"] = len(seen) - len(texts)
        report[s] = stats
    if sum(map(len, ids.values())) != 670821:
        errors.append("corpus count")
    conv = set()
    for split, n in [("train", 1790), ("dev", 1783), ("test", 4429)]:
        xs = benchmark(split)
        tiers = Counter(x["tier"] for x in xs)
        if len(xs) != n or len({x["id"] for x in xs}) != n:
            errors.append(split)
        if split == "test" and tiers != Counter(
            {
                "Correction": 1239,
                "Self-repair": 608,
                "Value revision": 234,
                "Return-1": 1233,
                "Return-2+": 815,
                "Follow-up": 300,
            }
        ):
            errors.append(dict(tiers))
        stats = Counter()
        conversations = set()
        for x in xs:
            conversations.add(x["conversation_id"])
            g = x["gold_passages"]
            st = x.get("stale_passages")
            stats["missing" if st is None else "labelled" if st else "empty_list"] += 1
            st = st or []
            if (
                not x["id"]
                or not x["conversation_id"]
                or not x["question"].strip()
                or not g
                or set(g) & set(st)
                or not set(g + st) <= ids[x["source"]]
                or len(g + st) != len(set(g + st))
            ):
                errors.append([split, x["id"]])
            for i, t in enumerate(x["history"]):
                if i and t["turn"] <= x["history"][i - 1]["turn"]:
                    errors.append([split, x["id"], "order"])
                for k in ["question", "answer"]:
                    if not t.get(k):
                        stats["missing_" + k] += 1
        stats["overlapping_conversations"] = len(conv & conversations)
        conv.update(conversations)
        report[split] = dict(
            tiers=tiers,
            stats=stats,
            duplicate_questions=n - len({x["question"] for x in xs}),
        )
    report["errors"] = errors
    report["sha256"] = {str(p): digest(p) for p in Path("data").glob("*/*.jsonl")}
    save("results/validation.json", report)
    print(str(report)[:1500])
    if errors:
        raise ValueError(f"{len(errors)} validation failures")


if __name__ == "__main__":
    validate()
