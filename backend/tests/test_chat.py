import httpx
import openai
from azure.identity import CredentialUnavailableError

from app.chat import ChatRequest, build_tools, stream_chat, translate_event
from tests.conftest import FakeClient, load_events, to_ns


def req(**kw):
    base = dict(message="hi", previous_response_id=None, web_search=True, file_search=False)
    base.update(kw)
    return ChatRequest(**base)


def translate_all(events):
    out = []
    for e in events:
        out.extend(translate_event(e))
    return out


def completed(rid="resp_1"):
    return to_ns({"type": "response.completed", "response": {"id": rid}})


def test_build_tools_both():
    assert build_tools(True, True, "vs_1", True) == [
        {"type": "web_search"},
        {"type": "file_search", "vector_store_ids": ["vs_1"]},
    ]


def test_build_tools_empty_store_omits_file_search():
    assert build_tools(False, True, "vs_1", False) == []


def test_translate_fixture_web():
    out = translate_all(load_events("stream_web.jsonl"))
    text = "".join(d["text"] for t, d in out if t == "delta")
    assert text
    assert ("status", {"tool": "web_search", "state": "searching"}) in out
    assert ("status", {"tool": "web_search", "state": "done"}) in out
    dones = [d for t, d in out if t == "done"]
    assert len(dones) == 1 and dones[0]["response_id"].startswith("resp")
    assert any(t == "citation" and d["kind"] == "url" and d["url"] for t, d in out)


def test_translate_fixture_file():
    out = translate_all(load_events("stream_file.jsonl"))
    assert ("status", {"tool": "file_search", "state": "searching"}) in out
    files = [d for t, d in out if t == "citation" and d["kind"] == "file"]
    assert files and files[0]["filename"] and files[0]["file_id"]


def test_translate_file_citation_without_filename_uses_resolver():
    ev = to_ns({"type": "response.output_text.annotation.added",
                "annotation": {"type": "file_citation", "file_id": "f1"}})
    assert translate_event(ev, resolve_filename=lambda fid: "cv.pdf") == [
        ("citation", {"kind": "file", "file_id": "f1", "filename": "cv.pdf"})
    ]


def test_stream_chat_dedupes_citations(settings):
    ann = {"type": "response.output_text.annotation.added",
           "annotation": {"type": "url_citation", "url": "https://a.com", "title": "A"}}
    client = FakeClient(events=[to_ns(ann), to_ns(ann), completed()])
    body = "".join(stream_chat(client, settings, req(), None, False))
    assert body.count("event: citation") == 1
    assert "event: done" in body


def test_stream_chat_auth_error(settings):
    client = FakeClient(error=CredentialUnavailableError("no creds"))
    chunks = list(stream_chat(client, settings, req(), None, False))
    assert len(chunks) == 1
    assert chunks[0].startswith("event: error\n")
    assert "az login" in chunks[0]


def test_stream_chat_retries_stale_previous_id(settings):
    stale = openai.NotFoundError(
        "Previous response not found",
        response=httpx.Response(404, request=httpx.Request("POST", "https://example")),
        body=None,
    )
    client = FakeClient(events=[completed("resp_2")], fail_when_previous=stale)
    body = "".join(stream_chat(client, settings, req(previous_response_id="resp_old"), None, False))
    assert "event: done" in body
    assert client.responses.calls[-1]["previous_response_id"] is None


def test_stream_chat_passes_instructions(settings):
    client = FakeClient(events=[completed()])
    list(stream_chat(client, settings, req(), None, False))
    kw = client.responses.calls[0]
    assert kw["instructions"] == settings.system_prompt
    assert kw["stream"] is True
    assert kw["model"] == settings.model_deployment
    assert kw["tools"] == [{"type": "web_search"}]


def test_stream_chat_unexpected_error_becomes_error_event(settings):
    client = FakeClient(error=RuntimeError("boom"))
    body = "".join(stream_chat(client, settings, req(), None, False))
    assert body.startswith("event: error\n") and "boom" in body


class ClosableStream:
    def __init__(self, events):
        self.events = events
        self.closed = False

    def __iter__(self):
        return iter(self.events)

    def close(self):
        self.closed = True


def test_stream_chat_closes_upstream_when_client_disconnects(settings):
    stream = ClosableStream([to_ns({"type": "response.output_text.delta", "delta": "a"})] * 5)
    client = FakeClient()
    client.responses.create = lambda **kw: stream
    gen = stream_chat(client, settings, req(), None, False)
    next(gen)
    gen.close()  # what Starlette does when the browser aborts
    assert stream.closed is True


def test_translate_incomplete_reports_reason():
    ev = to_ns({"type": "response.incomplete",
                "response": {"id": "resp_9", "incomplete_details": {"reason": "max_output_tokens"}}})
    out = translate_event(ev)
    assert out[0][0] == "error" and "max_output_tokens" in out[0][1]["message"]
