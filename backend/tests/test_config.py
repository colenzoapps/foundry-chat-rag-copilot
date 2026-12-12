from app.config import Settings


def _base_env(monkeypatch):
    monkeypatch.setenv("AZURE_OPENAI_ENDPOINT", "https://x/openai/v1")
    monkeypatch.setenv("MODEL_DEPLOYMENT", "gpt-4o")
    monkeypatch.delenv("VECTOR_STORE_NAME", raising=False)
    monkeypatch.delenv("SYSTEM_PROMPT", raising=False)


def test_defaults(monkeypatch):
    _base_env(monkeypatch)
    s = Settings(_env_file=None)
    assert s.vector_store_name == "career-copilot-kb"
    assert s.system_prompt.startswith("You are a career assistant")


def test_override(monkeypatch):
    _base_env(monkeypatch)
    monkeypatch.setenv("VECTOR_STORE_NAME", "demo")
    assert Settings(_env_file=None).vector_store_name == "demo"
