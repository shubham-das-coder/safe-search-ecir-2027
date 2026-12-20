"""Score adjacent observed questions within each split and conversation."""
from itertools import groupby

from common import DATA, checksum, rows, write
from rag import CFG, Encoder, RESULTS

OUT = RESULTS / "topic_calibration"
SPLITS = ("topiocqa/train", "topiocqa/validation", "qrecc/train", "qrecc/test")


def score_split(encoder, split):
    source = DATA / (split + ".jsonl")
    questions = []
    pairs = []
    seen = set()
    for cid, group in groupby(rows(source), key=lambda r: r["conversation_id"]):
        assert cid not in seen
        seen.add(cid)
        prev = None
        for r in group:
            if prev is not None:
                assert r["turn_id"] > prev["turn_id"]
                pairs.append((len(questions), dict(qid=r["qid"], previous=prev["qid"],
                    gap=r["turn_id"] - prev["turn_id"] > 1, label=r["topic_change"])))
            questions.append(r["question"])
            prev = r
    unique = sorted(set(questions), key=lambda q: (len(q), q))
    vectors = {}
    for i in range(0, len(unique), 4096):
        batch = unique[i:i+4096]
        vectors.update(zip(batch, encoder.encode(batch)))
        print(split, len(vectors), "/", len(unique), flush=True)
    for i, record in pairs:
        record["similarity"] = float(vectors[questions[i-1]] @ vectors[questions[i]])
    write(OUT / (split + ".jsonl"), (r for _, r in pairs))
    return dict(split=split, sha256=checksum(source), revision=encoder.revision,
                turns=len(questions), conversations=len(seen), pairs=len(pairs))


if __name__ == "__main__":
    import torch
    torch.set_num_threads(4)
    model = Encoder(dict(CFG, batch=64), "e5small")
    write(OUT / "manifest.jsonl", [score_split(model, s) for s in SPLITS])
