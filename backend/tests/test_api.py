import pytest
from fastapi.testclient import TestClient

import app.main as main
from app.knowledge import KBFile, UnsupportedFileType
from tests.conftest import FakeClient, to_ns


class FakeKB:
    name = "career-copilot-kb"

    def __init__(self):
        self.files = [KBFile(id="file-1", filename="cv.pdf", status="completed", bytes=10)]

    def store_id(self):
        return "vs_1"

    def has_files(self):
        return bool(self.files)

    def list_files(self):
        return list(self.files)

    def upload(self, files):
        for name, _ in files:
            if not name.endswith(".pdf"):
                raise UnsupportedFileType("Unsupported file type: pic.png. Allowed types: .docx, .md, .pdf, .txt.")
        return self.list_files()

    def delete(self, file_id):
        self.files = [f for f in self.files if f.id != file_id]


@pytest.fixture
def api(settings):
    events = [
        to_ns({"type": "response.output_text.delta", "delta": "Hello"}),
        to_ns({"type": "response.completed", "response": {"id": "resp_1"}}),
    ]
    client = FakeClient(events=events)
    return TestClient(main.create_app(client=client, kb=FakeKB(), settings=settings)), client


def test_chat_streams_sse(api):
    http, _ = api
    r = http.post("/api/chat", json={"message": "hi", "web_search": False, "file_search": True})
    assert r.status_code == 200
    assert r.headers["content-type"].startswith("text/event-stream")
    assert "event: delta" in r.text and "event: done" in r.text


def test_chat_uses_file_search_when_store_has_files(api):
    http, client = api
    http.post("/api/chat", json={"message": "hi", "web_search": False, "file_search": True})
    assert client.responses.calls[0]["tools"] == [{"type": "file_search", "vector_store_ids": ["vs_1"]}]


def test_chat_rejects_empty_message(api):
    http, _ = api
    r = http.post("/api/chat", json={"message": "", "web_search": False, "file_search": False})
    assert r.status_code == 422


def test_upload_unsupported_returns_400(api):
    http, _ = api
    r = http.post("/api/knowledge", files=[("files", ("pic.png", b"x", "image/png"))])
    assert r.status_code == 400
    assert ".pdf" in r.json()["detail"]


def test_knowledge_list_shape(api):
    http, _ = api
    body = http.get("/api/knowledge").json()
    assert body["store_name"] == "career-copilot-kb"
    assert body["files"][0] == {"id": "file-1", "filename": "cv.pdf", "status": "completed", "bytes": 10}


def test_delete_knowledge(api):
    http, _ = api
    body = http.delete("/api/knowledge/file-1").json()
    assert body["files"] == []


def test_health_reports_auth_false(api, monkeypatch):
    http, _ = api
    monkeypatch.setattr(main, "check_auth", lambda: False)
    r = http.get("/api/health")
    assert r.status_code == 200
    assert r.json() == {"config_ok": True, "auth_ok": False, "model": "test-model", "store_name": "career-copilot-kb"}


def test_knowledge_auth_failure_returns_503(settings):
    from azure.identity import CredentialUnavailableError

    class BrokenKB(FakeKB):
        def list_files(self):
            raise CredentialUnavailableError("no creds")

    http = TestClient(main.create_app(client=FakeClient(), kb=BrokenKB(), settings=settings))
    r = http.get("/api/knowledge")
    assert r.status_code == 503
    assert "az login" in r.json()["detail"]


def test_azure_api_error_returns_502_with_detail(settings):
    import httpx
    import openai

    class ForbiddenKB(FakeKB):
        def list_files(self):
            raise openai.PermissionDeniedError(
                "Principal does not have access",
                response=httpx.Response(403, request=httpx.Request("GET", "https://example")),
                body=None,
            )

    http = TestClient(main.create_app(client=FakeClient(), kb=ForbiddenKB(), settings=settings))
    r = http.get("/api/knowledge")
    assert r.status_code == 502
    assert "does not have access" in r.json()["detail"]
