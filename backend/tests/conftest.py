import json
from pathlib import Path
from types import SimpleNamespace

import pytest

from app.config import Settings

FIXTURES = Path(__file__).parent / "fixtures"


def to_ns(obj):
    """Recursively turn dicts into attribute-access objects, like SDK models."""
    if isinstance(obj, dict):
        return SimpleNamespace(**{k: to_ns(v) for k, v in obj.items()})
    if isinstance(obj, list):
        return [to_ns(v) for v in obj]
    return obj


def load_events(name):
    return [to_ns(json.loads(line)) for line in (FIXTURES / name).read_text().splitlines()]


@pytest.fixture
def settings():
    return Settings(
        _env_file=None,
        azure_openai_endpoint="https://example/openai/v1",
        model_deployment="test-model",
    )


class FakeResponses:
    def __init__(self, events=None, error=None, fail_when_previous=None):
        self.events = events or []
        self.error = error
        self.fail_when_previous = fail_when_previous
        self.calls = []

    def create(self, **kwargs):
        self.calls.append(kwargs)
        if self.error:
            raise self.error
        if self.fail_when_previous and kwargs.get("previous_response_id"):
            raise self.fail_when_previous
        return iter(self.events)


class FakeFiles:
    def retrieve(self, file_id):
        return SimpleNamespace(id=file_id, filename=f"{file_id}.pdf")


class FakeClient:
    def __init__(self, **kw):
        self.responses = FakeResponses(**kw)
        self.files = FakeFiles()
