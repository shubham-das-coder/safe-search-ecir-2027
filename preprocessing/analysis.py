import csv
import statistics
from collections import Counter

from common import write, digest
from experiments.length import bucket
from plots.charts import distributions


def analyze(data, plans, output, cfg):
    lengths = Counter(r["conversation_id"] for r in data)
    stats = dict(conversations=len(lengths), queries=len(data),
                 average_turns=statistics.mean(lengths.values()), maximum_turns=max(lengths.values()),
                 scorable=sum(r["scorable"] for r in data),
                 judged_documents=len({i for r in data for i in r["relevant_ids"]}),
                 history_gender_refs=sum(bool(r["labels"]["gender"]) for r in data))
    for key in ("answer","rewrite","topic","topic_change","requirement_change","gender_change"):
        stats["missing_"+key] = sum(x[key] is None for x in data)
    counts = dict(words=Counter(x["question_words"] for x in data),
                  turns=Counter(lengths.values()),
                  length=Counter(bucket(x["question"],cfg) for x in data),
                  topic_change=Counter(str(x["topic_change"]) for x in data),
                  gender_terms=Counter(t for x in data for t in x["labels"]["gender"]))
    for key in ("dependency","inferred_transition","requirement"):
        counts[key] = Counter(str(x["labels"][key]) for x in data)
    groups = {}
    for p in plans:
        k = p["exp"], p["condition"], p["source"]
        row = groups.setdefault(k,dict(exp=k[0], condition=k[1], source=k[2], eligible=p["eligible"], selected=0))
        row["selected"] += 1
    for i in range(1,6):
        stats[f"exp0{i}_selected_unique"] = len({p["qid"] for p in plans if p["exp"]==i})
    flat = [dict(variable=k, value=v, count=n) for k,c in counts.items() for v,n in c.items()]
    for name, values in [("statistics",[stats]),("distributions",flat),("eligibility",list(groups.values()))]:
        write(output/(name+".csv"),values)
        write(output/(name+".json"),values)
    distributions(counts,output)
    review = output/"manual_review.csv"
    if not review.exists():
        selected = sorted((x for x in data if x["history"]), key=lambda x:digest([42,x["qid"]]))
        picked = {}
        for flag in ("addition","replacement",True,False):
            matches = [x for x in selected if (x["labels"]["requirement"] if isinstance(flag,str)
                       else x["labels"]["inferred_transition"]) == flag]
            for x in matches[:10]:
                picked[x["qid"]] = dict(qid=x["qid"], previous=x["history"][-1]["question"],
                    question=x["question"], rewrite=x["rewrite"], **x["labels"],
                    human_transition="",human_requirement="",notes="")
        write(review,picked.values())
    with review.open(encoding="utf8") as f:
        reviewed = list(csv.DictReader(f))
    validation = []
    for human,auto in [("human_transition","inferred_transition"),("human_requirement","requirement")]:
        rated = [x for x in reviewed if x[human].strip()]
        agree = sum(x[human].strip().lower()==(x[auto] or "none").lower() for x in rated)
        validation.append(dict(label=auto, reviewed=len(rated), agreement=agree/len(rated) if rated else None))
    write(output/"validation.csv", validation)
    write(output/"validation.json", validation)
