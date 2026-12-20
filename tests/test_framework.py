import gzip
import json
import zipfile

import numpy as np
import pytest

from common import DATA, rows, write
from preprocessing.queries import normalize, validate
from preprocessing.corpus import build
from preprocessing.labels import constraints
from evaluation.metrics import compare, score
from evaluation.statistics import bootstrap
from experiments.design import NOISE, cohorts
from experiments.gender import variants
from experiments.length import paraphrases
from experiments.mitigation import select
from retrievers.bm25 import BM25
from retrievers.rrf import fuse

CFG = dict(seed=42,bootstrap=10000,short_max=5,medium_max=10,similarity=.78,
           max_tokens=512,sample_size=100,distractors=2)


def test_examples():
    for ds in ("topiocqa","qrecc"):
        validate(next(rows(DATA/"examples"/(ds+".jsonl"))))


def test_qrecc_order_and_missing(tmp_path):
    path = tmp_path/"q.json"
    path.write_text(json.dumps([
        dict(Conversation_no=1,Turn_no=2,Question="Where?",Answer="Secret",
             Answer_passages=["p1","p2"],Rewrite="Where is Rome?"),
        dict(Conversation_no=1,Turn_no=1,Question="Rome?",Answer="Italy",Answer_passages=[])]))
    a,b = normalize(path,"qrecc","test")
    assert not a["scorable"] and b["relevant_ids"]==["p1","p2"]
    assert b["history"]==[{"question":"Rome?","answer":"Italy"}]
    path.write_text(json.dumps([dict(Conversation_no=1, Turn_no=1, Question="Rome?",
                                     Passages=["url_p0"], Answer_URL="url")]))
    assert next(normalize(path,"qrecc","test"))["relevant_ids"] == ["url_p0"]
    with pytest.raises(ValueError):
        score([],a["relevant_ids"])


def test_gold_passage(tmp_path):
    path = tmp_path/"t.jsonl"
    write(path,[dict(Conversation_no=1,Turn_no=i,Question="Where?",Topic=str(i),
                     Gold_passage={"id":"wiki:42"}) for i in (1,2)])
    a,b = normalize(path,"topiocqa","validation")
    assert a["topic_change"] is None and b["topic_change"]
    assert a["relevant_ids"]==["wiki:42"]


def test_corpus_and_search(tmp_path):
    path = tmp_path/"docs.zip"
    with zipfile.ZipFile(path,"w") as z:
        lines = [json.dumps(dict(id=str(i),contents="Bicycle" if i==4 else "Boat")) for i in range(8)]
        z.writestr("chunk.jsonl.gz",gzip.compress("\n".join(lines).encode()))
    dest = tmp_path/"out.jsonl"
    build(path,dest,[dict(relevant_ids=["4"])],CFG,True)
    assert len(list(rows(dest)))==3
    assert next(BM25(dest,tmp_path).search(["Bicycle"]))[0][0]=="4"
    with pytest.raises(ValueError):
        build(path,dest,[dict(relevant_ids=["absent"])],CFG,True)


class Tokenizer:
    def encode(self,text,verbose=False):
        return text.split()


def test_cohort_no_leakage():
    q = "Where is Rome?"
    r = dict(qid="one",conversation_id="a",question=q,history_size=10,
             history=[dict(question="Italy?",answer="Hidden")]*10,scorable=True,
             answer="Secret",relevant_ids=["Private"],rewrite="Forbidden",topic_change=False,
             labels=dict(dependency="standalone",gender=[],cosine=.9,
                         inferred_transition=False,requirement=None))
    vec = {q:np.ones(1),"Italy?":np.ones(1),NOISE:np.zeros(1)}
    data = [r,dict(r,qid="two"),dict(r,qid="excluded",scorable=False)]
    plans = list(cohorts(data,vec,dict(CFG,sample_size=1),Tokenizer(),True))
    assert len({p["qid"] for p in plans})==1
    assert {p["exp"] for p in plans}=={1,2,3,4,5}
    assert all(s not in json.dumps(plans) for s in ["Hidden","Secret","Private","Forbidden","excluded"])
    for prefix in ("turns_", "matched_"):
        assert {p["condition"].removeprefix(prefix) for p in plans
                if p["condition"].startswith(prefix)} == {"1","2","3","5","10","all"}
    assert len({p["modified_tokens"] for p in plans if p["condition"].startswith("distance_")})==1
    assert all(p["modified_tokens"]==p["baseline_tokens"] for p in plans if p["condition"].startswith("matched_"))


def test_controls():
    assert not list(variants("Where was he born?",[],"dependent"))
    assert len(list(variants("Where is Rome?",[],"standalone")))==3
    assert len(list(paraphrases("Where is Rome?",CFG)))==3
    assert constraints("gaming laptops under 100") == {"purpose":"gaming","under":"100"}
    assert dict(select(["old","new"],[.1,.9],.8))["transition"]==["new"]


def test_metrics_and_recovery():
    rankings = {"a":[("x",1.)],"b":[("y",1.),("x",.5)],"h":[]}
    p = compare(dict(baseline="a",modified="b",harmful="h"),rankings,["x"])
    assert p["mrr10_damage"]==.5 and p["mrr10_recovery"]==50
    assert p["rank_shift"]==1 and p["jaccard10"]==.5
    assert p["modified_result"]["ndcg10"]==pytest.approx(1/np.log2(3))
    assert score(rankings["a"],["x","y"])["recall100"]==.5
    assert fuse(rankings["a"],rankings["b"])[0][0]=="x"


def test_cluster_bootstrap():
    assert bootstrap(["a","a"],[1.,1.],CFG)==(None,None,None)
    assert bootstrap(["a","a","b"],[1.,1.,1.],CFG)==(1.,1.,True)
    assert bootstrap(["a","a","b"],[1.,1.,-1.],CFG)==(-1.,1.,False)

def test_dense_search_keeps_document_order(tmp_path):
    from retrievers.dense import Dense
    class TinyEncoder:
        cfg = {"shard": 2}
        def encode(self, texts, prefix="query: "):
            return np.asarray([[1., 0.] if "red" in t else [0., 1.] for t in texts],
                              dtype=np.float32)

    corpus = tmp_path/"colors.jsonl"
    write(corpus, [dict(doc_id=k, title="", text=t) for k,t in
                   [("b","blue"), ("a","red"), ("c","blue")]])
    engine = Dense(corpus, tmp_path/"index", TinyEncoder())
    red, blue = engine.search(["red", "blue"])
    assert red == [("a",1.), ("b",0.), ("c",0.)]
    assert blue == [("b",1.), ("c",1.), ("a",0.)]
