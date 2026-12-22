"""Retrieval-only E7-E9 replay of completed original-history runs."""

import argparse
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path

import torch
from .gpu import DEVICE, require_cuda, top_indices, total

from .analysis import write
from .common import R, read, rows, save
from .download import sha
from .evaluation import METRICS, scale, score
from .retrieval import Index, build, tokens

GRID = (0.0, 0.05, 0.1, 0.2, 0.3, 0.4, 0.5, 0.75, 1.0)


def selective(index, positive, negatives):
    """Score rejected-only terms, requiring context when the topic overlaps."""
    words = set(tokens(positive))
    fixed = torch.zeros(len(index.ids), device=DEVICE, dtype=torch.float64)
    adaptive = torch.zeros_like(fixed)
    details = []
    for topic in negatives:
        terms = tokens(topic)
        shared = words.intersection(terms)
        rejected = [w for w in terms if w not in words]
        factor = len(set(rejected)) / max(1, len(set(terms)))
        details.append(
            dict(topic=topic, shared=sorted(shared), rejected=rejected, factor=factor)
        )
        if not rejected:
            continue
        evidence = index.scores(" ".join(rejected))
        if shared:
            context = index.scores(" ".join(sorted(shared)))
            evidence = torch.where(context > 0, evidence, 0)
        peak = evidence.max()
        if peak > 0:
            evidence = evidence / peak
            torch.maximum(fixed, evidence, out=fixed)
            torch.maximum(adaptive, factor * evidence, out=adaptive)
    return fixed, adaptive, details


def rank(index, positive, down, penalty):
    """Match E5's stable top ten, including its zero-score fallback rules."""
    active = penalty > 0 and down.max() > 0
    values = positive - penalty * positive.max() * down if active else positive
    return [index.ids[i] for i in top_indices(values, active).tolist()]


def summarize(records):
    groups = defaultdict(list)
    for r in records:
        for tier in ("overall", r["tier"]):
            groups[r["method"], r["penalty"], tier].append(r)
    for (method, penalty, tier), group in groups.items():
        result = dict(method=method, penalty=penalty, tier=tier)
        for metric in METRICS:
            values = [r[metric] for r in group if r[metric] is not None]
            result[metric] = (
                scale(metric) * total(values) / len(values) if values else None
            )
            result[metric + "_n"] = len(values)
        yield result


def choose(summary):
    overall = [r for r in summary if r["tier"] == "overall" and r["method"] == "E7"]
    baseline = next(r for r in overall if r["penalty"] == 0)
    if baseline["SafeGold@5"] is None:
        raise ValueError("Need jointly judged development rows to tune")
    eligible = [r for r in overall if r["GoldHit@5"] >= baseline["GoldHit@5"]]
    return max(
        eligible,
        key=lambda r: (
            r["SafeGold@5"],
            r["GoldHit@5"],
            -r["StaleHit@5"],
            -r["penalty"],
        ),
    )["penalty"]


def replay(run, frozen=None, root=R):
    require_cuda()
    m = read(run / "manifest.json")
    split = m["split"]
    if not (run / "COMPLETE").exists() or split not in ("dev", "test"):
        raise ValueError("Use a completed development or test run")
    if (split == "test") != bool(frozen):
        raise ValueError("Supply --frozen only and always for test runs")
    source = run / "generated_queries.jsonl"
    data = {r["query_id"]: r for r in rows(run / "inputs.jsonl")}
    queries = [r for r in rows(source) if r["method"] == "contrastive"]
    if (
        not data
        or len(queries) != len(data)
        or set(data) != set(m["selected"])
        or {q["query_id"] for q in queries} != set(data)
        or any(r["split"] != split for r in data.values())
    ):
        raise ValueError("Expected one contrastive rewrite per selected question")
    model = m["model"]
    protocol = dict(
        backend=model.get("backend", "local"),
        model={
            k: model.get(k)
            for k in (
                "model",
                "revision",
                "api_model",
                "topic_thinking",
                "topic_tokens",
            )
        },
        retrieval=m["retrieval"],
        gpu=sha(Path(__file__).with_name("gpu.py")),
        scorer=sha(Path(__file__).with_name("retrieval.py")),
        implementation=sha(Path(__file__)),
    )
    if frozen:
        selection = read(frozen)
        if (
            selection["protocol"] != protocol
            or selection["split"] != "dev"
            or selection["penalty"] not in GRID
        ):
            raise ValueError("Incompatible development selection")
        penalty = selection["penalty"]
    path = build()
    current = read(path / "index.json")
    original = dict(m["retrieval"])
    # Only accept the known previous scorer with identical corpus and BM25 parameters.
    if (
        original.get("implementation")
        == "39f2af360759307b914c6ca52941a3739504f22eaaac6c8412cdb328e849d44c"
    ):
        original["implementation"] = current["implementation"]
    if current != original:
        raise ValueError("BM25 index differs from the source run")
    index = Index(path)
    records, audit = [], []

    def record(qid, method, weight, ids):
        r = data[qid]
        records.append(
            dict(
                method=method,
                penalty=weight,
                query_id=qid,
                tier=r["tier"],
                conversation_id=r["conversation_id"],
                **score(r, ids),
                doc_ids=" ".join(ids),
            )
        )

    for q in queries:
        positive = index.scores(q["query"])
        down = torch.zeros_like(positive)
        for topic in q["negatives"]:
            other = index.scores(topic)
            if other.max() > 0:
                torch.maximum(down, other / other.max(), out=down)
        for weight in (penalty,) if frozen else GRID:
            record(q["query_id"], "E7", weight, rank(index, positive, down, weight))
    if not frozen:
        penalty = choose(summarize(records))
    for q in queries:
        positive = index.scores(q["query"])
        fixed, adaptive, topics = selective(index, q["query"], q["negatives"])
        for topic in topics:
            topic["adaptive_penalty"] = penalty * topic["factor"]
        audit.append(
            dict(
                query_id=q["query_id"],
                query=q["query"],
                topics=topics,
                error=q.get("negative_error"),
            )
        )
        for name, down in (("E8", fixed), ("E9", adaptive)):
            record(q["query_id"], name, penalty, rank(index, positive, down, penalty))
            # A zero winning weight disables both methods. Keep the original
            # E5 strength as a prespecified comparison, never a tuning input.
            if penalty != 0.5:
                record(
                    q["query_id"],
                    name + "_reference",
                    0.5,
                    rank(index, positive, down, 0.5),
                )

    out = root / (
        "suppression_"
        + split
        + "_"
        + datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
    )
    out.mkdir(exist_ok=False)
    manifest = dict(
        split=split,
        source=run.name,
        queries_sha=sha(source),
        inputs_sha=sha(run / "inputs.jsonl"),
        protocol=protocol,
        penalty=penalty,
        frozen_sha=sha(frozen) if frozen else None,
    )
    save(out / "manifest.json", manifest)
    write(out / "summary.csv", list(summarize(records)))
    write(out / "per_query_metrics.csv", records)
    save(out / "topics.jsonl", audit, True)
    if not frozen:
        save(out / "selection.json", manifest)
    (out / "COMPLETE").touch()
    return out


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run", required=True, type=Path)
    parser.add_argument("--frozen", type=Path)
    args = parser.parse_args()
    print(replay(args.run, args.frozen))
