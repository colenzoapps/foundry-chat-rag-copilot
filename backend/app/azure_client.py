"""Azure OpenAI client authenticated with Microsoft Entra ID (no API keys)."""

from azure.identity import DefaultAzureCredential, get_bearer_token_provider
from openai import OpenAI

from .config import Settings

TOKEN_SCOPE = "https://ai.azure.com/.default"


def make_client(settings: Settings) -> OpenAI:
    token_provider = get_bearer_token_provider(DefaultAzureCredential(), TOKEN_SCOPE)
    return OpenAI(base_url=settings.azure_openai_endpoint, api_key=token_provider)


def check_auth() -> bool:
    """True if a token can be obtained, i.e. the developer has run `az login`."""
    try:
        DefaultAzureCredential().get_token(TOKEN_SCOPE)
        return True
    except Exception:
        return False
