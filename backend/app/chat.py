"""Stream an Azure OpenAI Responses API call as a small, normalised SSE protocol.

Events sent to the browser:
  status   {tool, state}            web_search / file_search activity
  delta    {text}                   streamed answer text
  citation {kind:"url", url, title} | {kind:"file", file_id, filename}
  done     {response_id}            used as previous_response_id next turn
  error    {message}
"""

from collections.abc import Callable, Iterator
from dataclasses import dataclass

import openai
from azure.core.exceptions import ClientAuthenticationError

from .config import Settings
from .sse import format_sse

Event = tuple[str, dict]

AUTH_ERROR_MESSAGE = (
    "Azure sign-in failed. Run `az login` in a terminal, then restart the backend."
)

_TOOL_EVENTS = {
    "response.web_search_call.in_progress": ("web_search", "searching"),
    "response.web_search_call.searching": ("web_search", "searching"),
    "response.web_search_call.completed": ("web_search", "done"),
    "response.file_search_call.in_progress": ("file_search", "searching"),
    "response.file_search_call.searching": ("file_search", "searching"),
    "response.file_search_call.completed": ("file_search", "done"),
}


@dataclass
class ChatRequest:
    message: str
    previous_response_id: str | None
    web_search: bool
    file_search: bool


def build_tools(
    web_search: bool, file_search: bool, vector_store_id: str | None, store_has_files: bool
) -> list[dict]:
    tools: list[dict] = []
    if web_search:
        tools.append({"type": "web_search"})
    if file_search and vector_store_id and store_has_files:
        tools.append({"type": "file_search", "vector_store_ids": [vector_store_id]})
    return tools


def translate_event(event, resolve_filename: Callable[[str], str] | None = None) -> list[Event]:
    """Map one SDK stream event to zero or more protocol events."""
    etype = getattr(event, "type", "")

    if etype in _TOOL_EVENTS:
        tool, state = _TOOL_EVENTS[etype]
        return [("status", {"tool": tool, "state": state})]

    if etype == "response.output_text.delta":
        return [("delta", {"text": event.delta})]

    if etype == "response.output_text.annotation.added":
        ann = event.annotation
        atype = getattr(ann, "type", None)
        if atype == "url_citation":
            return [("citation", {"kind": "url", "url": ann.url, "title": getattr(ann, "title", "") or ann.url})]
        if atype == "file_citation":
            filename = getattr(ann, "filename", None)
            if not filename and resolve_filename:
                filename = resolve_filename(ann.file_id)
            return [("citation", {"kind": "file", "file_id": ann.file_id, "filename": filename or ann.file_id})]
        return []

    if etype == "response.completed":
        return [("done", {"response_id": event.response.id})]

    if etype == "response.incomplete":
        details = getattr(event.response, "incomplete_details", None)
        reason = getattr(details, "reason", None) or "unknown reason"
        return [("error", {"message": f"The answer was cut short ({reason})."})]

    if etype == "response.failed":
        err = getattr(event.response, "error", None)
        return [("error", {"message": getattr(err, "message", None) or "The model request failed."})]

    if etype == "error":
        return [("error", {"message": getattr(event, "message", None) or "The model request failed."})]

    return []


def _is_stale_previous_id(exc: Exception) -> bool:
    if isinstance(exc, openai.NotFoundError):
        return True
    return isinstance(exc, openai.BadRequestError) and "previous" in str(exc).lower()


def stream_chat(
    client, settings: Settings, req: ChatRequest, vector_store_id: str | None, store_has_files: bool
) -> Iterator[str]:
    tools = build_tools(req.web_search, req.file_search, vector_store_id, store_has_files)

    def create(previous_response_id):
        return client.responses.create(
            model=settings.model_deployment,
            instructions=settings.system_prompt,
            input=req.message,
            previous_response_id=previous_response_id,
            tools=tools,
            stream=True,
        )

    filenames: dict[str, str] = {}

    def resolve_filename(file_id: str) -> str:
        if file_id not in filenames:
            filenames[file_id] = client.files.retrieve(file_id).filename
        return filenames[file_id]

    try:
        try:
            stream = create(req.previous_response_id)
        except (openai.NotFoundError, openai.BadRequestError) as exc:
            # Conversation state can expire (e.g. after a restart); start afresh.
            if not (req.previous_response_id and _is_stale_previous_id(exc)):
                raise
            stream = create(None)

        seen_citations: set[str] = set()
        try:
            for event in stream:
                for name, data in translate_event(event, resolve_filename):
                    if name == "citation":
                        key = data.get("url") or data.get("file_id")
                        if key in seen_citations:
                            continue
                        seen_citations.add(key)
                    yield format_sse(name, data)
        finally:
            # Runs when the browser disconnects (Stop / New chat) too, so the
            # model stops generating, and billing, straight away.
            close = getattr(stream, "close", None)
            if close:
                close()
    except ClientAuthenticationError:
        yield format_sse("error", {"message": AUTH_ERROR_MESSAGE})
    except Exception as exc:  # surface anything else to the UI rather than a dead stream
        yield format_sse("error", {"message": str(exc)})
