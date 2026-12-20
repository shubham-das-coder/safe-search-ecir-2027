import json
import sqlite3

from common import digest
from retrievers.bm25 import BM25
from retrievers.dense import Dense, Encoder
from retrievers.rrf import fuse


class Search:
    def __init__(self, corpus, root, cfg, small):
        self.corpus, self.root, self.cfg = corpus, root, cfg
        self.encoders = {"e5small":small}
        self.backends = {}
        root.mkdir(parents=True, exist_ok=True)
        self.cache = sqlite3.connect(root/"search.sqlite")
        self.cache.execute("CREATE TABLE IF NOT EXISTS hits(k TEXT PRIMARY KEY, v TEXT)")

    def documents(self, keys):
        # Byte offsets avoid loading either full passage collection into RAM.
        db = self.cache
        if not db.execute("SELECT 1 FROM sqlite_master WHERE name='offsets'").fetchone():
            def positions():
                with self.corpus.open("rb") as f:
                    while True:
                        pos = f.tell()
                        line = f.readline()
                        if not line:
                            break
                        yield json.loads(line)["doc_id"], pos
            with db:
                db.execute("BEGIN")
                db.execute("CREATE TABLE offsets(id TEXT PRIMARY KEY, pos INTEGER) WITHOUT ROWID")
                db.executemany("INSERT INTO offsets VALUES (?,?)",positions())
        docs = {}
        with self.corpus.open("rb") as f:
            for key in keys:
                pos, = db.execute("SELECT pos FROM offsets WHERE id=?",(key,)).fetchone()
                f.seek(pos)
                docs[key] = json.loads(f.readline())
        return docs

    def query(self, name, texts):
        if name == "rrf":
            a = self.query("bm25", texts)
            b = self.query("e5base", texts)
            return {t:fuse(a[t],b[t],self.cfg["rrf_k"]) for t in texts}
        version = name
        if name != "bm25":
            if name not in self.encoders:
                self.encoders[name] = Encoder(self.cfg,name)
            version += "_"+str(self.encoders[name].revision)
        result, missing = {}, []
        for t in dict.fromkeys(texts):
            hit = self.cache.execute("SELECT v FROM hits WHERE k=?", (digest([version,t]),)).fetchone()
            if hit:
                result[t] = json.loads(hit[0])
            else:
                missing.append(t)
        if missing:
            if name not in self.backends:
                self.backends[name] = (BM25(self.corpus,self.root) if name=="bm25" else
                    Dense(self.corpus,self.root/version,self.encoders[name]))
            for i,(t,hits) in enumerate(zip(missing,self.backends[name].search(missing),strict=True)):
                result[t] = hits
                self.cache.execute("INSERT OR REPLACE INTO hits VALUES(?,?)",
                                   (digest([version,t]),json.dumps(hits)))
                if i%250 == 0:
                    self.cache.commit()
            self.cache.commit()
        return result
