"""Summarize paired changes within a single RAG run, clustered by conversation."""
import argparse
from collections import defaultdict
from pathlib import Path
from statistics import mean
from common import rows, write
from evaluation.statistics import bootstrap


def paired(records, baseline="question"):
    groups = defaultdict(dict)
    for r in records:
        label = ("annotated_change" if r["topic_change"] else "annotated_same") if r["topic_change"] is not None else (
            "predicted_change" if r["predicted_change"] else "predicted_same")
        for group in ("overall",label):
            bucket = groups[group,r["qid"]]
            if r["mode"] in bucket:
                raise ValueError("Duplicate query and mode")
            bucket[r["mode"]] = r
    samples = defaultdict(list)
    for (group,_),modes in groups.items():
        if baseline not in modes:
            continue
        a = modes[baseline]
        for name,b in modes.items():
            if name==baseline:
                continue
            for stage,keys in [("retrieval",("mrr10","ndcg10","recall100")),("generation",("exact_match","token_f1"))]:
                if not a[stage] or not b[stage]:
                    continue
                for key in keys:
                    samples[group,name,key].append((a["conversation_id"],a[stage][key],b[stage][key]))
    if not samples:
        raise ValueError("No paired conditions for this baseline")
    for (group,name,key),obs in samples.items():
        ids,left,right = zip(*obs)
        changes = [b-a for a,b in zip(left,right)]
        lo,hi,_ = bootstrap(ids,changes,dict(seed=42,bootstrap=10000))
        yield dict(group=group,baseline=baseline,mode=name,metric=key,n=len(obs),conversations=len(set(ids)),
                   baseline_mean=mean(left),mode_mean=mean(right),change=mean(changes),
                   harm_pct=100*mean(x<0 for x in changes),ci_low=lo,ci_high=hi)


if __name__=="__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("file",type=Path)
    p.add_argument("--baseline",default="question")
    args=p.parse_args()
    dest=args.file.with_suffix("."+args.baseline+".summary.jsonl") if args.baseline in ("question","recent","all","adaptive") else None
    if not dest:
        p.error("Invalid baseline")
    write(dest,paired(rows(args.file),args.baseline))
    print(dest)
