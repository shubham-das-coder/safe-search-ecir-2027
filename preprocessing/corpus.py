import csv
import gzip
import io
import json

import zipfile
from itertools import chain

import ijson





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
