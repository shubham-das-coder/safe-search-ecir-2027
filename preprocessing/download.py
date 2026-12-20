import logging
from urllib.parse import urlsplit

import requests
from tqdm import tqdm

from common import DATA, checksum, write

MD5 = {"qrecc-test.json": "7ad29296a1dfd2f75dafd653a8822269",
       "passages.zip": "16c48fb9c4b9603b8ccc8ba3bd7d69c1"}


def fetch(dataset, url):
    path = DATA / "raw" / dataset / urlsplit(url).path.split("/")[-1]
    path.parent.mkdir(parents=True, exist_ok=True)
    partial = path.with_suffix(path.suffix + ".part")
    if not path.exists():
        logging.info("Download %s", path.name)
        n = partial.stat().st_size if partial.exists() else 0
        headers = {"Accept-Encoding": "identity"}
        if n:
            headers["Range"] = f"bytes={n}-"
        with requests.get(url, stream=True, headers=headers, timeout=(30, 180)) as r:
            r.raise_for_status()
            if r.status_code == 206:
                if not r.headers.get("Content-Range", "").startswith(f"bytes {n}-"):
                    raise ValueError("Invalid resume range")
            else:
                n = 0
            size = int(r.headers.get("Content-Length", 0))
            with partial.open("ab" if n else "wb") as out, tqdm(
                    total=n+size if size else None, initial=n, unit="B", unit_scale=True) as bar:
                for block in r.iter_content(2**20):
                    out.write(block)
                    bar.update(len(block))
            if size and partial.stat().st_size != size+n:
                raise IOError("Incomplete transfer")
        if path.name in MD5 and checksum(partial, "md5") != MD5[path.name]:
            raise ValueError(f"Checksum mismatch. Inspect {partial} before retrying")
        partial.replace(path)
    write(path.with_name(path.name+".manifest.json"),
          {"url": url, "sha256": checksum(path), "bytes": path.stat().st_size})
    return path
