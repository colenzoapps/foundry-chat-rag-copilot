"""Application settings, loaded from environment variables or backend/.env."""

from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

DEFAULT_SYSTEM_PROMPT = (
    "You are a career assistant for a job candidate. Answer questions about the "
    "candidate using the uploaded documents (their CV). Use web search for context "
    "about companies, technologies or roles. If the documents don't cover something, "
    "say so rather than guessing. Be concise and professional."
)

ENV_FILE = Path(__file__).resolve().parent.parent / ".env"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=ENV_FILE, extra="ignore")

    azure_openai_endpoint: str
    model_deployment: str
    system_prompt: str = DEFAULT_SYSTEM_PROMPT
    vector_store_name: str = "career-copilot-kb"


@lru_cache
def get_settings() -> Settings:
    return Settings()
