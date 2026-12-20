from pathlib import Path
from types import SimpleNamespace
import json
import sqlite3
import zipfile

import numpy as np
import pytest

from common import rows,write
from evaluation.metrics import score
from prepare import normalize
from preprocessing.corpus import documents
from rag import DEFAULT_THRESHOLD, adaptive_history, queries,grade
from report import paired
from retrievers.bm25 import BM25
from retrievers.dense import Dense
from retrievers.rrf import fuse
from retrievers.search import Search


def test_common_fields_and_missing_judgments():
    a = dict(Conversation_no=1,Turn_no=1,Question="Film?",Answer="Secret",Topic="Film")
    b = dict(a,Turn_no=2,Question="Who directed it?",Topic="Person",Gold_passage={"id":"wiki:1"})
    x,y = normalize([b,a],"topiocqa","validation")
    z, = normalize([dict(a,Passages=["url_p1","url_p1"])],"qrecc","test")
    assert list(x)==list(z)==list(y)
    assert x["topic_change"] is None and y["topic_change"] is True
    assert y["history"]==["Film?"] and not x["scorable"]
    assert z["relevant_ids"]==["url_p1"]
    assert y["qid"]=="topiocqa:validation:1:2"
    with pytest.raises(ValueError):
        list(normalize([a,a],"qrecc","test"))


class Encoder:
    cfg = {"shard":2}
    def encode(self,texts,prefix="query: "):
        return np.array([[1.,0.] if "red" in t else [0.,1.] for t in texts],dtype="float32")


def test_default_topic_boundary():
    assert DEFAULT_THRESHOLD == 0.80
    for similarity, expected in [(.79, []), (.80, ["old"]), (.81, ["old"])]:
        assert adaptive_history("new", ["old"], DEFAULT_THRESHOLD, [similarity]) == expected


def test_boundary_and_antecedent():
    variants,sims = queries("blue",["red","blue"],DEFAULT_THRESHOLD,Encoder())
    assert variants["adaptive"]=="blue blue" and sims==[0.,1.]
    assert variants["all"]=="blue blue red" and variants["question"]=="blue"
    assert queries("Who is she?",["red"],DEFAULT_THRESHOLD,Encoder())[0]["adaptive"]=="Who is she? red"


def test_archives(tmp_path):
    p = tmp_path/"a.zip"
    with zipfile.ZipFile(p,"w") as archive:
        archive.writestr("part.jsonl",json.dumps(dict(id="url_p0",contents="sample")))
    assert list(documents(p))==[("url_p0",None,"sample")]
    t = tmp_path/"wiki.tsv"
    t.write_text("id\ttext\ttitle\n1\ttext\ttitle\n")
    assert list(documents(t))==[("1","title","text")]


def test_search_and_offsets(tmp_path):
    p = tmp_path/"docs.jsonl"
    write(p,[dict(doc_id=str(i),title="",text=t) for i,t in enumerate(["blue","red","blue"])])
    dense = next(Dense(p,tmp_path/"dense",Encoder()).search(["red"]))
    bm = next(BM25(p,tmp_path).search(["red"]))
    assert dense[0]==("1",1.) and fuse(dense,bm)[0][0]=="1"
    engine = SimpleNamespace(corpus=p,cache=sqlite3.connect(":memory:"))
    assert Search.documents(engine,["1"])["1"]["text"]=="red"
    assert Search.documents(engine,["0"])["0"]["text"]=="blue"


def test_independent_metrics():
    assert score([("y",1.),("x",.3)],["x"])["mrr10"]==.5
    assert grade("The red car",["red car"])["exact_match"]==1
    assert grade("red",["red car"])["token_f1"]==pytest.approx(2/3)
    assert grade(None,["x"]) is None and grade("x",[]) is None


def test_summary_pairs():
    data = [dict(qid="q",mode=m,conversation_id="1",topic_change=None,predicted_change=True,
                 retrieval=dict(mrr10=v,recall100=v,ndcg10=v),generation=None)
            for m,v in [("question",1.),("all",0.)]]
    result = list(paired(data))
    assert len(result)==6 and result[0]["change"]==-1
    assert result[0]["ci_low"] is None and result[-1]["group"]=="predicted_change"
