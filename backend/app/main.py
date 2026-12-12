"""FastAPI app: chat streaming, knowledge base management and health."""

from functools import cached_property

import openai
from azure.core.exceptions import ClientAuthenticationError
from fastapi import FastAPI, File, HTTPException, Request, UploadFile
from fastapi.concurrency import run_in_threadpool
from fastapi.responses import JSONResponse, StreamingResponse
from pydantic import BaseModel, Field

from .azure_client import check_auth, make_client
from .chat import AUTH_ERROR_MESSAGE, ChatRequest, stream_chat
from .config import Settings, get_settings
from .knowledge import KnowledgeBase, UnsupportedFileType


class ChatBody(BaseModel):
    message: str = Field(min_length=1)
    previous_response_id: str | None = None
    web_search: bool = True
    file_search: bool = True


class Services:
    """Builds Azure-backed services lazily, so importing the app needs no Azure access."""

    def __init__(self, client=None, kb=None, settings: Settings | None = None):
        self._client, self._kb, self._settings = client, kb, settings

    @cached_property
    def settings(self) -> Settings:
        return self._settings or get_settings()

    @cached_property
    def client(self):
        return self._client or make_client(self.settings)

    @cached_property
    def kb(self) -> KnowledgeBase:
        return self._kb or KnowledgeBase(self.client, self.settings.vector_store_name)


def create_app(client=None, kb=None, settings: Settings | None = None) -> FastAPI:
    app = FastAPI(title="Foundry Chat RAG Copilot")
    services = Services(client, kb, settings)

    @app.exception_handler(ClientAuthenticationError)
    async def auth_error(_: Request, __: ClientAuthenticationError):
        return JSONResponse(status_code=503, content={"detail": AUTH_ERROR_MESSAGE})

    @app.exception_handler(openai.APIError)
    async def azure_error(_: Request, exc: openai.APIError):
        # e.g. wrong endpoint or missing role: show Azure's own message in the UI
        return JSONResponse(status_code=502, content={"detail": f"Azure OpenAI error: {exc}"})

    def knowledge_payload() -> dict:
        return {
            "store_name": services.settings.vector_store_name,
            "files": [vars(f) for f in services.kb.list_files()],
        }

    @app.post("/api/chat")
    def chat(body: ChatBody):
        req = ChatRequest(**body.model_dump())
        store_id = has_files = None
        if body.file_search:
            store_id, has_files = services.kb.store_id(), services.kb.has_files()
        return StreamingResponse(
            stream_chat(services.client, services.settings, req, store_id, bool(has_files)),
            media_type="text/event-stream",
            headers={"Cache-Control": "no-cache"},
        )

    @app.get("/api/knowledge")
    def list_knowledge():
        return knowledge_payload()

    @app.post("/api/knowledge")
    async def upload_knowledge(files: list[UploadFile] = File(...)):
        payload = [(f.filename or "upload", await f.read()) for f in files]
        try:
            await run_in_threadpool(services.kb.upload, payload)  # upload_and_poll blocks
        except UnsupportedFileType as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        return await run_in_threadpool(knowledge_payload)

    @app.delete("/api/knowledge/{file_id}")
    def delete_knowledge(file_id: str):
        services.kb.delete(file_id)
        return knowledge_payload()

    @app.get("/api/health")
    def health():
        try:
            s = services.settings
        except Exception:
            return {"config_ok": False, "auth_ok": check_auth(), "model": "", "store_name": ""}
        return {
            "config_ok": True,
            "auth_ok": check_auth(),
            "model": s.model_deployment,
            "store_name": s.vector_store_name,
        }

    return app


app = create_app()
