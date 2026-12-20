"""Select a topic threshold using TopiOCQA training conversations only."""
import argparse
from itertools import groupby, islice
import random

from common import DATA, rows, checksum
from evaluation.study import detector
from rag import DEFAULT_THRESHOLD, CFG, Encoder, THRESHOLDS
from study import OUTPUT, csv_table


def calibrate(limit=None):
    import torch
    torch.set_num_threads(4)
    source = DATA/"topiocqa"/"train.jsonl"
    groups = [[(r["question"], r["topic_change"]) for r in group]
              for _,group in groupby(rows(source), key=lambda r:r["conversation_id"])]
    random.Random(42).shuffle(groups)
    encoder = Encoder(CFG,"e5small")
    observations = []
    for group in islice(groups, limit):
        vectors = encoder.encode([q for q,_ in group])
        for i, (_, label) in enumerate(group):
            if i and label is not None:
                observations.append((label,float(vectors[i-1] @ vectors[i])))
    scores = detector(observations, THRESHOLDS)
    best = max(scores, key=lambda x: (x["f1"] or 0, -abs(x["threshold"]-DEFAULT_THRESHOLD)))
    name = "train" if limit is None else f"sample_{limit}"
    path = OUTPUT/f"calibration_{name}.csv"
    OUTPUT.mkdir(exist_ok=True)
    sha = checksum(source)
    for r in scores:
        r.update(selected=r is best, conversations=min(limit or len(groups),len(groups)),
                 revision=encoder.revision, train_sha256=sha)
    csv_table(path, scores)
    print(path, "Training F1 selection", best["threshold"])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--conversations",type=int)
    args = parser.parse_args()
    if args.conversations is not None and args.conversations < 1:
        parser.error("Use a positive conversation count.")
    calibrate(args.conversations)
