import re
import sqlite3

from tqdm import tqdm
from common import rows


class BM25:
    """One global FTS5 index per corpus. SQLite returns negative BM25 scores."""

    def __init__(self, corpus, root):
        path = root / "bm25.sqlite"
        self.db = sqlite3.connect(path)
        self.db.execute("CREATE VIRTUAL TABLE IF NOT EXISTS docs USING fts5(id UNINDEXED, body)")
        self.db.execute("CREATE TABLE IF NOT EXISTS checkpoint(n INTEGER)")
        done = self.db.execute("SELECT n FROM checkpoint").fetchone()
        if not done:
            with self.db:
                self.db.executemany("INSERT INTO docs VALUES(?,?)",
                                    ((x["doc_id"], x["title"]+" "+x["text"])
                                     for x in tqdm(rows(corpus), desc="BM25")))
                self.db.execute("INSERT INTO checkpoint VALUES(1)")

    def search(self, queries):
        for q in queries:
            terms = re.findall(r"\w+", q.lower())
            match = " OR ".join(f'"{t}"' for t in terms)
            yield list(self.db.execute(
                "SELECT id,-rank FROM docs WHERE docs MATCH ? ORDER BY rank LIMIT 100",
                (match,))) if match else []
