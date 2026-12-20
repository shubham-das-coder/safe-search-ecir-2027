"""Download official sources into a resumable cache. No download at inference time."""
import hashlib

import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import requests

CACHE = Path(".cache")
TOP = "https://huggingface.co/datasets/McGill-NLP/TopiOCQA/resolve/main/data/"
Q = "https://zenodo.org/records/5760304/files/"
SOURCES = {
    "topiocqa_train.jsonl": TOP+"topiocqa_train.jsonl",
    "topiocqa_valid.jsonl": TOP+"topiocqa_valid.jsonl",
    "qrecc-training.json": Q+"qrecc-training.json",
    "qrecc-test.json": Q+"qrecc-test.json",
    "full_wiki_segments.tsv": "https://zenodo.org/records/6149599/files/data/wikipedia_split/full_wiki_segments.tsv",
    "passages.zip": Q+"passages.zip",
}
CHECK = {"qrecc-training.json":"72abc475c62b99546f4c61192cd721f3","qrecc-test.json":"7ad29296a1dfd2f75dafd653a8822269","passages.zip":"16c48fb9c4b9603b8ccc8ba3bd7d69c1"}


def download(url, path, digest=None):
    path.parent.mkdir(parents=True,exist_ok=True)
    part = path.with_name(path.name+".part")
    for attempt in range(40):
        try:
            if not path.exists():
                start = part.stat().st_size if part.exists() else 0
                headers = {"Accept-Encoding":"identity"}
                if start:
                    headers["Range"] = f"bytes={start}-"
                with requests.get(url,headers=headers,timeout=(30,120),stream=True) as r:
                    r.raise_for_status()
                    if r.status_code == 206:
                        cr = r.headers["Content-Range"]
                        if not cr.startswith(f"bytes {start}-"):
                            raise ValueError(cr)
                        size = int(cr.split("/")[-1])
                    else:
                        start = 0
                        size = int(r.headers.get("Content-Length",0))
                    print(path.name,start,size,flush=True)
                    with part.open("ab" if start else "wb") as f:
                        for block in r.iter_content(2**20):
                            f.write(block)
                    if size and part.stat().st_size != size:
                        raise IOError("short download")
            file = path if path.exists() else part
            if digest:
                with file.open("rb") as f:
                    if hashlib.file_digest(f,"md5" if len(digest)==32 else "sha256").hexdigest()!=digest:
                        raise ValueError(f"checksum mismatch {file}")
            if file == part:
                file.replace(path)
            print("ready",path,flush=True)
            return
        except (requests.RequestException,IOError) as e:
            print(path.name,str(e)[:150],flush=True)
            if attempt==39 or (isinstance(e,requests.HTTPError) and e.response.status_code in (400,401,403,404,416)):
                raise
            time.sleep(min(60,2**attempt))


def model(repo):
    response = requests.get("https://huggingface.co/api/models/"+repo+"?blobs=true",timeout=60)
    response.raise_for_status()
    info = response.json()
    rev = info["sha"]
    root = CACHE/"hub"/("models--"+repo.replace("/","--"))
    for item in sorted(info["siblings"],key=lambda x:x.get("size",0)):
        name = item["rfilename"]
        if "/" not in name and name.endswith((".json",".safetensors",".txt",".jinja")):
            download(f"https://huggingface.co/{repo}/resolve/{rev}/{name}",root/"snapshots"/rev/name,item.get("lfs",{}).get("sha256"))
    (root/"refs").mkdir(exist_ok=True)
    (root/"refs/main").write_text(rev)


def fetch(name):
    if name in SOURCES:
        download(SOURCES[name],CACHE/"sources"/name,CHECK.get(name))
    else:
        model(name)


if __name__=="__main__":
    with ThreadPoolExecutor(4) as pool:
        list(pool.map(fetch,sys.argv[1:]))


