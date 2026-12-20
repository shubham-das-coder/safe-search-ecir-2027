"""Build split-safe JSONL turns and retrieval collections from the release files."""
from collections import Counter

import json

import sys

from common import DATA, rows, write, checksum
from fetch import CACHE, CHECK
from preprocessing.corpus import documents

SPLITS = {
    "topiocqa": {"train":"topiocqa_train.jsonl", "validation":"topiocqa_valid.jsonl"},
    "qrecc": {"train":"qrecc-training.json", "test":"qrecc-test.json"},
}
ARCHIVES = {"topiocqa":"full_wiki_segments.tsv", "qrecc":"passages.zip"}


def normalize(raw, ds, split):
    last = {}
    for x in sorted(raw,key=lambda r:(int(r["Conversation_no"]),int(r["Turn_no"]))):
        cid, t = str(x["Conversation_no"]), int(x["Turn_no"])
        previous, topic, history = last.get(cid,(0,None,[]))
        if t <= previous:
            raise ValueError((ds,split,cid,t))
        q = x["Question"].strip()
        current = x.get("Topic") or None
        gold = x.get("Gold_passage") or {}
        ids = [gold["id"]] if gold else x.get("Passages",x.get("Answer_passages")) or []
        if isinstance(ids,str):
            ids = [ids]
        refs = list(dict.fromkeys(str(i).strip() for i in ids if i is not None and str(i).strip()))
        change = current != topic if current and topic and t==previous+1 else None
        yield dict(dataset=ds, split=split, qid=f"{ds}:{split}:{cid}:{t}", conversation_id=cid,
                   turn_id=t, question=q, history=history.copy(), history_size=len(history),
                   context=x.get("Context") or [], answer=x.get("Answer"),
                   additional_answers=x.get("Additional_answers") or [], rewrite=x.get("Rewrite"),
                   answer_url=x.get("Answer_URL"), topic=current, previous_topic=topic,
                   topic_change=change, topic_section=x.get("Topic_section"), rationale=x.get("Rationale"),
                   is_nq=x.get("is_nq"), conversation_source=x.get("Conversation_source"),
                   relevant_ids=refs, scorable=bool(refs))
        history.append(q)
        last[cid] = t,current,history


def build(ds):
    embedded = {}
    for split,name in SPLITS[ds].items():
        src = CACHE/"sources"/name
        if name in CHECK and checksum(src,"md5") != CHECK[name]:
            raise ValueError(f"Unexpected source checksum for {src}")
        raw = list(rows(src)) if name.endswith(".jsonl") else json.loads(src.read_text(encoding="utf-8-sig"))
        for x in raw:
            g = x.get("Gold_passage")
            if g:
                doc = dict(doc_id=str(g["id"]),title=g.get("title") or "",text=g["text"].replace(chr(8217), chr(39)))
                if embedded.setdefault(doc["doc_id"],doc)!=doc:
                    raise ValueError(doc["doc_id"])
        out = DATA/ds/(split+".jsonl")
        write(out,normalize(raw,ds,split))
        print(out, len(raw),checksum(src),flush=True)
    if embedded:
        write(DATA/ds/"passages_preview.jsonl",embedded.values())


def preview():
    """Read a fixed prefix of the first QReCC member for offline wiring tests only."""
    import struct
    import zlib
    path = CACHE/"sources"/"passages.zip"
    if not path.exists():
        path = path.with_suffix(".zip.part")
    with path.open("rb") as f:
        while True:
            header = f.read(30)
            if not header.startswith(b"PK\x03\x04"):
                raise ValueError("Missing ZIP local header")
            length,extra = struct.unpack_from("<HH",header,26)
            name = f.read(length)
            f.read(extra)
            if not name.endswith(b"/"):
                break
        if not name.endswith(b"0.jsonl") or header[8:10]!=b"\x08\x00":
            raise ValueError(name)
        payload = zlib.decompressobj(-15).decompress(f.read(5*1024**2)).splitlines()[:-1]
    if len(payload)<5000:
        raise ValueError("Wait for at least 5 MiB of passages.zip")
    docs = [json.loads(line) for line in payload[:5000]]
    write(DATA/"qrecc"/"passages_preview.jsonl",
          (dict(doc_id=r["id"],title="",text=r["contents"]) for r in docs))


def corpus(ds):
    path = CACHE/"sources"/ARCHIVES[ds]
    wanted = {i for split in SPLITS[ds] for r in rows(DATA/ds/(split+".jsonl")) for i in r["relevant_ids"]}
    def stream():
        n = 0
        for key,title,text in documents(path):
            if key is None or not str(key).strip() or not isinstance(text,str):
                raise ValueError(f"Malformed document {key}")
            key = str(key).strip()
            if ds=="topiocqa" and key.isdigit():
                key="wiki:"+key
            wanted.discard(key)
            n+=1
            if n%1000000==0:
                print(ds,n,flush=True)
            yield dict(doc_id=key,title=title or "",text=text)
        if not n or wanted:
            raise ValueError(f"{n} passages, {len(wanted)} missing IDs, e.g. {sorted(wanted)[:3]}")
        print(ds,n,"verified",flush=True)
    write(DATA/ds/"passages.jsonl",stream())


def audit():
    fields = None
    for ds,splits in SPLITS.items():
        for split,name in splits.items():
            path = DATA/ds/(split+".jsonl")
            last,counts = {},Counter()
            for r in rows(path):
                fields = fields or list(r)
                h = last.setdefault(r["conversation_id"],[])
                if (list(r)!=fields or r["history"]!=h or r["history_size"]!=len(h)
                    or r["dataset"]!=ds or r["split"]!=split or not r["question"]
                    or bool(r["relevant_ids"])!=r["scorable"]):
                    raise ValueError(r["qid"])
                h.append(r["question"])
                counts["turns"]+=1
                counts["judged"]+=r["scorable"]
                counts["changes"]+=r["topic_change"] is True
            print(ds,split,len(last),"conversations",dict(counts))
    print(len(fields),"common fields")


if __name__=="__main__":
    for action in sys.argv[1:] or ["topiocqa","qrecc","audit"]:
        if action=="audit":
            audit()
        elif action=="preview":
            preview()
        elif action in SPLITS:
            build(action)
        elif action in ("topiocqa-corpus","qrecc-corpus"):
            corpus(action.split("-")[0])
        else:
            raise SystemExit("Unknown preparation stage: "+action)

