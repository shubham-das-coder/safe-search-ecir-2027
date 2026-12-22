from collections import Counter, defaultdict
from itertools import combinations

from .gpu import vector

from .common import D, R, read, save
from .data import EXPECTED, PROOF, REV, hashes


def distribution(values):
    a = list(values)
    if not a:
        return {}
    x = vector(a)
    return dict(
        mean=x.mean().item(),
        **dict(
            zip(
                ["min", "median", "p95", "max"],
                x.quantile(vector([0, .5, .95, 1])).tolist(),
            )
        ),
    )


def validate():
    import json

    issues = defaultdict(list)
    stats = {}
    docs = set()
    ids = set()
    conversations = {}
    counts = {}

    def checked(s, fields):
        p = D / (s + ".jsonl")
        counts[s] = 0
        if not p.exists():
            issues["missing_file"].append(s)
            return
        with p.open("rb") as f:
            for i, line in enumerate(f, 1):
                counts[s] += 1
                try:
                    r = json.loads(line.decode("utf8"))
                    if not isinstance(r, dict):
                        raise ValueError
                except ValueError:
                    issues["invalid_json"].append([s, i])
                    continue
                missing = [k for k in fields.split() if k not in r or r[k] is None]
                if missing:
                    issues["missing_fields"].append([s, i, missing])
                    continue
                yield r

    for d in checked("corpus", "doc_id title section text"):
        k = d["doc_id"]
        if k in docs:
            issues["duplicate_docs"].append(k)
        docs.add(k)
    stats["corpus"] = dict(unique=len(docs))
    for s in ("train", "dev", "test"):
        conv = Counter()
        tiers = Counter()
        lengths = defaultdict(list)
        refs = Counter()
        for r in checked(
            s,
            "dataset split query_id conversation_id eval_set tier history current_question gold_ids stale_ids",
        ):
            q = r["query_id"]
            if q in ids:
                issues["duplicate_queries"].append(q)
            ids.add(q)
            if (r["dataset"], r["split"], r["eval_set"]) != (
                "topiocqa",
                s,
                s + "_topiocqa",
            ):
                issues["source"].append(q)
            conv[r["conversation_id"]] += 1
            tiers[r["tier"]] += 1
            try:
                h = r["history"]
                turns = [t["turn_id"] for t in h]
                if (
                    not h
                    or not all(isinstance(i, int) for i in turns)
                    or turns != sorted(set(turns))
                ):
                    issues["order"].append(q)
                if not r["current_question"].strip() or not all(
                    t[k].strip() for t in h for k in ("question", "answer")
                ):
                    raise ValueError
                lengths["conversation_turns"].append(len(h) + 1)
                lengths["question_words"].append(len(r["current_question"].split()))
                lengths["history_words"].append(
                    sum(len(t[k].split()) for t in h for k in ("question", "answer"))
                )
            except (AttributeError, ValueError, KeyError, TypeError):
                issues["malformed"].append(q)
            for key in ["gold_ids", "stale_ids"]:
                a = r[key]
                if not isinstance(a, list):
                    issues["invalid_labels"].append(q)
                    continue
                lengths[key].append(len(a))
                refs[key + "_missing_judgment"] += int(not a)
                for doc in a:
                    refs[key + "_total"] += 1
                    refs[key + "_mapped"] += int(doc in docs)
                    if doc not in docs:
                        issues["unmapped"].append([q, doc])
            if set(r["gold_ids"] or []) & set(r["stale_ids"] or []):
                issues["label_overlap"].append(q)
        conversations[s] = set(conv)
        stats[s] = dict(
            queries=counts[s],
            conversations=len(conv),
            tiers=tiers,
            mappings=refs,
            queries_per_conversation=distribution(conv.values()),
            **{k: distribution(v) for k, v in lengths.items()},
        )
    overlap = {
        a + "_" + b: sorted(conversations[a] & conversations[b])
        for a, b in combinations(conversations, 2)
    }
    if counts != EXPECTED:
        issues["counts"].append(EXPECTED)
    if {p.name for p in D.iterdir()} != {s + ".jsonl" for s in EXPECTED}:
        issues["contents"].append("unexpected paths")
    if (
        not PROOF.exists()
        or issues.get("missing_file")
        or read(PROOF) != dict(revision=REV, files=hashes())
    ):
        issues["integrity"].append("check provenance")
    report = dict(counts=counts, issues=issues, overlap=overlap, revision=REV)
    save(R / "dataset_statistics.json", stats)
    save(R / "validation_report.json", report)
    print(
        counts,
        {k: len(v) for k, v in issues.items()},
        {k: len(v) for k, v in overlap.items()},
    )
    return report


if __name__ == "__main__":
    validate()
