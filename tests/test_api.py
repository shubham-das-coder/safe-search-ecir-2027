import json

import pytest

from src import api


class Reply:
    def __init__(self, data):
        self.data = data
        self.content = data if isinstance(data, bytes) else b""

    def json(self):
        return self.data


def body(text, finish="stop"):
    return dict(
        choices=[dict(message=dict(content=text), finish_reason=finish)],
        usage=dict(prompt_tokens=3, completion_tokens=2),
    )


@pytest.fixture
def engine(tmp_path, monkeypatch):
    monkeypatch.setattr(api, "C", tmp_path)
    monkeypatch.setattr(api, "Tokenizer", lambda path: None)
    monkeypatch.setenv("IDA_LLM_API_KEY", "test")
    cfg = dict(
        base_url="http://test/v1",
        api_model="m",
        model="m",
        revision="r",
        batch_min=2,
        concurrency=2,
    )
    return api.Engine(cfg)


def prompt(text):
    ids = api.Prompt([1])
    ids.messages = [dict(role="user", content=text)]
    return ids


def test_batch_matches_ids_and_retries_failures_live(engine, monkeypatch):
    sent = {}
    calls = []

    def call(method, path, **kwargs):
        calls.append(path)
        if path == "/files":
            lines = kwargs["files"]["file"][1].decode().splitlines()
            sent.update((r["custom_id"], r["body"]) for r in map(json.loads, lines))
            return Reply(dict(id="f"))
        if path == "/batches":
            return Reply(dict(id="b"))
        if path == "/batches/b":
            counts = dict(completed=3, failed=1, total=4)
            return Reply(
                dict(status="completed", request_counts=counts, output_file_id="o")
            )
        if path == "/files/o/content":
            out = [
                dict(
                    custom_id=k,
                    response=dict(
                        status_code=200, body=body("re " + b["messages"][0]["content"])
                    ),
                )
                for k, b in sent.items()
                if b["messages"][0]["content"] != "d"
            ]
            # Out of order, as the API allows.
            return Reply("\n".join(map(json.dumps, reversed(out))).encode())
        return Reply(body("re " + kwargs["json"]["messages"][0]["content"]))

    monkeypatch.setattr(engine, "call", call)
    wanted = [(prompt(t), 64) for t in "abcda"]
    engine.prefetch(wanted, "test", lambda m: None)
    assert len(sent) == 4 and calls.count("/chat/completions") == 1
    n = len(calls)
    for t in "abcd":
        assert engine.generate([(prompt(t), "raw")])[0]["query"] == "re " + t
    engine.prefetch(wanted, "test", lambda m: None)
    assert len(calls) == n


@pytest.mark.parametrize(
    "text,finish,status",
    [
        ("Paris", "stop", "generated"),
        ("Paris", "length", "truncated"),
        ("", "stop", "empty"),
        ("Unanswerable.", "stop", "abstained"),
    ],
)
def test_statuses(engine, monkeypatch, text, finish, status):
    monkeypatch.setattr(engine, "call", lambda *a, **k: Reply(body(text, finish)))
    assert engine.generate([(prompt("x"), "q")], answer_tokens=9)["status"] == status
    if finish == "length":
        rewrite = engine.generate([(prompt("x"), "q")])[0]
        assert rewrite == dict(query="q", fallback="length limit")


def test_thinking_is_limited_to_topics(engine, monkeypatch):
    from src.controls import identify

    class Tok:
        def apply_chat_template(self, messages, **kwargs):
            return prompt(messages[-1]["content"])

    sent = []

    def call(method, path, **kwargs):
        sent.append(kwargs["json"])
        return Reply(body('\n\n[{"topic": "old", "turns": [1]}]'))

    monkeypatch.setattr(engine, "call", call)
    engine.tokenizer = Tok()
    row = dict(current_question="q", history=[dict(question="old", answer="a")])
    engine.cfg.update(topic_thinking=True, topic_tokens=99)
    assert identify(row, engine)["groups"] == [dict(topic="old", turns=[1])]
    collector = api.Collector(engine)
    identify(row, collector)
    assert engine.body(*collector.wanted[0]) == sent[0]
    engine.generate([(prompt("x"), "q")], answer_tokens=9)
    thinking = [b["chat_template_kwargs"]["enable_thinking"] for b in sent]
    assert thinking == [True, False] and sent[0]["max_tokens"] == 99


def test_thinking_switch_can_be_omitted(engine):
    assert "chat_template_kwargs" in engine.body(prompt("x"), 9)
    engine.cfg["thinking_switch"] = False
    assert "chat_template_kwargs" not in engine.body(prompt("x"), 9)


def test_ida_http_transport(engine, monkeypatch):
    def request(method, url, headers, **kwargs):
        assert method == "GET" and url == "http://test/v1/models"
        assert headers["Authorization"] == "Bearer test"
        return type("Response", (), {"status_code": 200, "ok": True})()

    monkeypatch.setattr(api.requests, "request", request)
    assert engine.call("GET", "/models").ok
