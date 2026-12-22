"""IDA LLM API backend: one Batch API file per stage, with live calls for small or leftover sets.

Every reply is stored in .cache/ida.sqlite under the digest of its request, so the unchanged
pipeline reads its generations from there and an interrupted run never repeats a request.
"""

import json
import os
import sqlite3
import time
from concurrent.futures import ThreadPoolExecutor, as_completed

import requests
import transformers

from .common import C, digest, save
from .inference import checked, model_path

MAX_REQUESTS = 1_000_000  # API limits per file: 1M requests and 1 GB
MAX_BYTES = 900_000_000
REWRITE_TOKENS = 64


class Prompt(list):
    """Token IDs (for budgets and hashes) that remember the messages they came from."""

    messages = None


class Tokenizer:
    def __init__(self, path):
        config = json.loads((path / "tokenizer_config.json").read_text("utf8"))
        if config.get("tokenizer_class") == "TokenizersBackend":
            # A transformers 5 name for a plain tokenizer.json, unknown to version 4.
            self.tok = transformers.PreTrainedTokenizerFast(
                tokenizer_file=str(path / "tokenizer.json"),
                chat_template=(path / "chat_template.jinja").read_text("utf8"),
                bos_token=config["bos_token"],
                eos_token=config["eos_token"],
            )
        else:
            self.tok = transformers.AutoTokenizer.from_pretrained(
                path, local_files_only=True
            )

    def apply_chat_template(self, messages, **kwargs):
        ids = Prompt(self.tok.apply_chat_template(messages, **kwargs))
        ids.messages = messages
        return ids


class Collector:
    """Stands in for the engine to record the requests a stage will make."""

    def __init__(self, engine):
        self.tokenizer, self.cfg = engine.tokenizer, engine.cfg
        self.wanted = []

    def generate(self, batch, *, answer_tokens=None, thinking=False):
        self.wanted += [
            (ids, answer_tokens or REWRITE_TOKENS, thinking) for ids, _ in batch
        ]
        return dict(answer="", status="collected", output_tokens=0)


class Engine:
    def __init__(self, cfg):
        self.cfg = cfg
        self.url = cfg["base_url"].rstrip("/")
        key = os.environ.get("IDA_LLM_API_KEY")
        if not key:
            raise RuntimeError("Set IDA_LLM_API_KEY")
        self.headers = {"Authorization": "Bearer " + key}
        self.tokenizer = Tokenizer(model_path(cfg))
        self.db = sqlite3.connect(C / "ida.sqlite")
        self.db.execute(
            "CREATE TABLE IF NOT EXISTS replies(k TEXT PRIMARY KEY, value TEXT)"
        )

    def body(self, ids, max_tokens, thinking=False):
        body = dict(
            model=self.cfg["api_model"],
            messages=ids.messages,
            max_tokens=max_tokens,
            temperature=0,
            seed=42,
        )
        # Models without a thinking mode reject the switch.
        if self.cfg.get("thinking_switch", True):
            body["chat_template_kwargs"] = dict(enable_thinking=thinking)
        return body

    def call(self, method, path, tries=8, **kwargs):
        for i in range(tries):
            try:
                r = requests.request(
                    method, self.url + path, headers=self.headers, **kwargs
                )
                if r.status_code == 429 or r.status_code >= 500:
                    raise requests.HTTPError(f"{r.status_code} {r.text[:300]}")
            except requests.RequestException as exc:
                if i == tries - 1:
                    raise
                print("retrying", path, repr(exc)[:200], flush=True)
                time.sleep(min(3 * 2**i, 60))
                continue
            if not r.ok:
                raise RuntimeError(f"{path}: {r.status_code} {r.text[:500]}")
            return r

    def get(self, key):
        found = self.db.execute(
            "SELECT value FROM replies WHERE k=?", (key,)
        ).fetchone()
        return found and json.loads(found[0])

    def put(self, key, body):
        choice = body["choices"][0]
        value = dict(
            text=choice["message"]["content"] or "",
            finish=choice["finish_reason"],
            input_tokens=body["usage"]["prompt_tokens"],
            output_tokens=body["usage"]["completion_tokens"],
        )
        self.db.execute(
            "INSERT OR REPLACE INTO replies VALUES (?,?)", (key, json.dumps(value))
        )

    def live(self, todo):
        def one(body):
            return self.call("POST", "/chat/completions", json=body, timeout=600).json()

        with ThreadPoolExecutor(self.cfg["concurrency"]) as pool:
            jobs = {pool.submit(one, body): key for key, body in todo.items()}
            for job in as_completed(jobs):
                self.put(jobs[job], job.result())
                self.db.commit()

    def prefetch(self, wanted, name, log=print):
        todo = {}
        for request in wanted:
            body = self.body(*request)
            todo[digest(body)] = body
        unique = len(todo)
        todo = {k: v for k, v in todo.items() if not self.get(k)}
        log(f"{name}: {len(wanted)} requests, {unique} unique, {len(todo)} to send")
        if len(todo) > self.cfg["batch_min"]:
            self.batch(todo, name, log)
            missing = {k: v for k, v in todo.items() if not self.get(k)}
            if len(missing) > max(50, len(todo) // 20):
                raise RuntimeError(f"{name}: {len(missing)} of {len(todo)} failed")
            if missing:
                log(f"{name}: {len(missing)} failed in the batch, sending live")
            todo = missing
        self.live(todo)

    def batch(self, todo, name, log):
        # The folder is named after its requests, so a rerun picks up the same jobs.
        folder = C / "batches" / (name + "_" + digest(sorted(todo))[:12])
        folder.mkdir(parents=True, exist_ok=True)
        state = folder / "jobs.json"
        if state.exists():
            jobs = json.loads(state.read_text())
        else:
            jobs = {}
            out, size, lines = None, 0, 0
            for key, body in todo.items():
                line = (
                    json.dumps(
                        dict(
                            custom_id=key,
                            method="POST",
                            url="/v1/chat/completions",
                            body=body,
                        )
                    )
                    + "\n"
                ).encode()
                if (
                    out is None
                    or lines >= MAX_REQUESTS
                    or size + len(line) > MAX_BYTES
                ):
                    if out:
                        out.close()
                    path = folder / f"req_{len(jobs):03d}.jsonl"
                    out, size, lines = path.open("wb"), 0, 0
                    jobs[path.name] = None
                out.write(line)
                size += len(line)
                lines += 1
            out.close()
            save(state, jobs)
        for file, job in jobs.items():
            if job:
                continue
            with (folder / file).open("rb") as f:
                data = f.read()
            up = self.call(
                "POST",
                "/files",
                files=dict(file=(file, data)),
                data=dict(purpose="batch"),
                timeout=900,
            ).json()
            made = self.call(
                "POST",
                "/batches",
                json=dict(
                    input_file_id=up["id"],
                    endpoint="/v1/chat/completions",
                    completion_window="24h",
                ),
                timeout=120,
            ).json()
            jobs[file] = made["id"]
            save(state, jobs)
            log(f"{name}: submitted {file} as {made['id']}")
        for file, job in jobs.items():
            last = None
            while True:
                s = self.call("GET", "/batches/" + job, timeout=60).json()
                now = (s["status"], s["request_counts"]["completed"])
                if now != last:
                    log(f"{name}: {file} {s['status']} {s['request_counts']}")
                    last = now
                if s["status"] in ("completed", "failed", "expired", "cancelled"):
                    break
                time.sleep(15)
            if s.get("output_file_id"):
                r = self.call(
                    "GET", f"/files/{s['output_file_id']}/content", timeout=900
                )
                (folder / file.replace("req_", "res_")).write_bytes(r.content)
                for line in r.content.decode("utf8").split("\n"):
                    if not line.strip():
                        continue
                    item = json.loads(line)
                    reply = item.get("response") or {}
                    if reply.get("status_code") == 200 and item["custom_id"] in todo:
                        self.put(item["custom_id"], reply["body"])
                self.db.commit()
            if s["status"] != "completed":
                # Forget the dead job so that --resume submits what is still missing.
                state.rename(folder / f"jobs_{s['status']}_{int(time.time())}.json")
                raise RuntimeError(f"{name}: {job} {s['status']} {s.get('errors')}")

    def generate(self, batch, *, answer_tokens=None, thinking=False):
        """Same return values as inference.Engine.generate."""
        replies = []
        for ids, query in batch:
            body = self.body(ids, answer_tokens or REWRITE_TOKENS, thinking)
            key = digest(body)
            if not self.get(key):
                self.live({key: body})
            replies.append((query, self.get(key)))
        if answer_tokens:
            r = replies[0][1]
            text = r["text"].strip()
            if r["finish"] != "stop":
                status = "truncated"
            elif not text:
                status = "empty"
            elif text.upper().rstrip(".") == "UNANSWERABLE":
                status = "abstained"
            else:
                status = "generated"
            return dict(answer=text, status=status, output_tokens=r["output_tokens"])
        return [
            checked(q, r["text"], None if r["finish"] == "stop" else "length limit")
            for q, r in replies
        ]
