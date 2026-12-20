import json
import re
from collections import defaultdict

from common import rows


def words(s):
    return re.findall(r"\b\w+(?:['’-]\w+)*\b", s.lower())


def validate(r):
    if not (r["turn_id"] > 0 and r["question"].strip()
            and r["qid"] == f'{r["dataset"]}:{r["split"]}:{r["conversation_id"]}:{r["turn_id"]}'
            and len(r["history"]) == r["history_size"] < r["turn_id"]
            and r["scorable"] == bool(r["relevant_ids"])
            and all(isinstance(x, str) and x.strip() for x in r["relevant_ids"])
            and all(set(h) == {"question", "answer"} for h in r["history"])
            and len(words(r["question"])) == r["question_words"]):
        raise ValueError(f'Invalid query {r["qid"]}')


def normalize(path, ds, split):
    if path.suffix == ".jsonl":
        raw = list(rows(path))
    else:
        raw = json.loads(path.read_text(encoding="utf-8-sig"))
    if not raw or not isinstance(raw, list):
        raise ValueError(f"Unexpected query file {path}")
    key = "Gold_passage" if ds == "topiocqa" else "Answer_passages"
    if ds == "qrecc" and not any(key in x for x in raw):
        key = "Passages"
    if not any(key in x for x in raw):
        raise ValueError(f"Missing {key}. Found {list(raw[0])}")
    history = defaultdict(list)
    topics, seen = {}, set()
    for x in sorted(raw, key=lambda v: (str(v["Conversation_no"]), int(v["Turn_no"]))):
        cid, t = str(x["Conversation_no"]), int(x["Turn_no"])
        qid = f"{ds}:{split}:{cid}:{t}"
        if qid in seen:
            raise ValueError(qid)
        seen.add(qid)
        q = x["Question"].strip()
        a = x.get("Answer")
        topic = x.get("Topic") or None
        prev = topics.get(cid)
        refs = x.get(key) or []
        if not isinstance(refs, list):
            refs = [refs]
        ids = [v.get("id") if isinstance(v, dict) else v for v in refs]
        ids = list(dict.fromkeys(str(i).strip() for i in ids if i is not None and str(i).strip()))
        r = dict(dataset=ds, split=split, qid=qid, conversation_id=cid, turn_id=t,
                 history=history[cid].copy(), history_size=len(history[cid]),
                 question=q, answer=a, rewrite=x.get("Rewrite") or None, question_words=len(words(q)),
                 topic=topic, topic_change=topic != prev if topic and prev else None,
                 requirement_change=None, gender_change=None, relevant_ids=ids, scorable=bool(ids))
        validate(r)
        yield r
        history[cid].append(dict(question=q, answer=a))
        topics[cid] = topic
