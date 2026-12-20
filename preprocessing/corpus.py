import csv
import gzip
import io
import json
import random
import zipfile
from itertools import chain

import ijson
from tqdm import tqdm

from common import write


def qrecc(stream):
    if stream.peek(2)[:2] == b"\x1f\x8b":
        stream = io.BufferedReader(gzip.GzipFile(fileobj=stream))
    if stream.peek(128).lstrip().startswith(b"["):
        yield from ijson.items(stream, "item")
    else:
        for line in stream:
            if line.strip():
                yield json.loads(line)


def documents(path):
    if path.suffix == ".tsv":
        csv.field_size_limit(2**27)
        with path.open(encoding="utf-8-sig", newline="") as f:
            reader = csv.reader(f, delimiter="\t")
            first = next(reader)
            header = [s.lower() for s in first]
            if "id" in header and "text" in header:
                order = [header.index(s) for s in ("id", "title", "text")]
            else:
                order = [0, 2, 1]
                reader = chain([first], reader)
            for row in reader:
                if row:
                    yield tuple(row[i] for i in order)
    else:
        with zipfile.ZipFile(path) as z:
            for name in sorted(z.namelist()):
                if name.startswith("__MACOSX") or not name.endswith((".jsonl", ".json", ".gz", ".ndjson")):
                    continue
                with z.open(name) as f:
                    for x in qrecc(io.BufferedReader(f)):
                        yield (x.get("id", x.get("doc_id", x.get("passage_id"))),
                               x.get("title"), x.get("contents", x.get("text", x.get("passage"))))


def build(path, dest, queries, cfg, reduced):
    wanted = {i for q in queries for i in q["relevant_ids"]}
    missing = wanted.copy()
    rng = random.Random(cfg["seed"])
    reservoir = []
    limit = cfg["distractors"]
    count = 0

    def select():
        nonlocal count
        for key, title, text in tqdm(documents(path), desc="Passages"):
            if key is None or not str(key).strip() or not isinstance(text, str):
                raise ValueError(f"Invalid passage in {path}, id={key}")
            key = str(key).strip()
            # The official TSV may omit the source namespace used in Gold_passage.
            if path.suffix == ".tsv" and key.isdigit() and namespace:
                key = "wiki:" + key
            d = dict(doc_id=key, title=title or "", text=text)
            if key in wanted:
                missing.discard(key)
                yield d
            elif not reduced:
                yield d
            else:
                count += 1
                if count <= limit:
                    reservoir.append(d)
                else:
                    j = rng.randrange(count)
                    if j < limit:
                        reservoir[j] = d
        if missing:
            raise ValueError(f"{len(missing)} unmatched qrels. Check ID mapping: {sorted(missing)[:5]}")
        yield from reservoir

    namespace = any(x.startswith("wiki:") for x in wanted)
    if not wanted:
        raise ValueError("No judged queries")
    write(dest, select())
