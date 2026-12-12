# Foundry Chat RAG Copilot

A streaming AI assistant that answers questions about a candidate by grounding its answers in their CV (retrieval-augmented generation) and, when it helps, the live web. It is built on the **Azure OpenAI Responses API** in **Azure AI Foundry**, with a **FastAPI** backend and a **React + TypeScript** frontend.

I use it in interviews: I upload my CV, and the interviewer asks it about my experience. Each answer shows which tools the model used and lists its sources.

![Demo: a question that combines the CV with a live web search, streamed token by token](docs/screenshots/demo.gif)

## What this demonstrates

- **Streaming responses.** Tokens stream from the Responses API (`stream=True`) through FastAPI as Server-Sent Events to the browser. Multi-turn context is kept with `previous_response_id`, so no chat history is resent.
- **Tool calling.** The model can call the hosted `web_search` and `file_search` tools. Two switches in the UI decide which tools each request gets.
- **RAG over your own documents.** Files are uploaded to an Azure OpenAI **vector store** and searched with `file_search`. One named store is reused, so uploads persist between runs and no orphaned stores pile up.
- **Grounded answers.** The backend reads `url_citation` and `file_citation` annotations as they stream in and shows them as a de-duplicated source list under each answer.
- **Keyless Azure authentication.** It uses Microsoft Entra ID through `DefaultAzureCredential` and a bearer-token provider. There are no API keys in code or config.
- **Failure handling.** An expired `az login` produces a clear message instead of a stack trace. A stale conversation ID is retried transparently. Unsupported file types are rejected before upload. "New chat" cancels an in-flight stream cleanly.
- **Tests.** The backend is covered with pytest, using recorded real stream events as fixtures. The frontend's stream parser and state are covered with Vitest. No test calls Azure.

## How it works

```mermaid
flowchart LR
    UI["React + TypeScript<br/>(Vite)"] -- "POST /api/chat<br/>SSE stream" --> API["FastAPI"]
    UI -- "upload / list / delete" --> API
    API -- "responses.create(stream=True)<br/>previous_response_id" --> AOAI["Azure OpenAI<br/>Responses API<br/>(Azure AI Foundry)"]
    AOAI --> WS["web_search tool"]
    AOAI --> FS["file_search tool"]
    FS --> VS[("Vector store<br/>career-copilot-kb")]
    API -- "vector_stores.file_batches" --> VS
```

The backend turns the SDK's stream events into a small protocol that the UI renders:

| Event | Payload | Shown as |
|---|---|---|
| `status` | `{tool, state}` | A station on the answer's route line: "Searching the web", "Read your documents" |
| `delta` | `{text}` | Streamed answer text |
| `citation` | `{kind: "url", url, title}` or `{kind: "file", file_id, filename}` | The source list under the answer |
| `done` | `{response_id}` | Saved for the next turn |
| `error` | `{message}` | An inline, actionable error |

## Screenshots

| Answer grounded in the CV only | Combined CV and web answer, with sources |
|---|---|
| ![CV-grounded answer citing the uploaded PDF](docs/screenshots/04-cv-answer.png) | ![Sources list with web pages](docs/screenshots/03-combined-sources.png) |

| Start screen | Dark theme |
|---|---|
| ![Empty state with suggested questions](docs/screenshots/01-empty.png) | ![Dark theme answer](docs/screenshots/05-dark.png) |

## Run it locally

You need an Azure AI Foundry project with a deployed chat model, your account needs a role such as **Azure AI User** on it, and you need the [Azure CLI](https://learn.microsoft.com/cli/azure/install-azure-cli), Python 3.11+ and Node 20+.

1. Sign in to Azure: `az login`
2. Configure: `cp backend/.env.example backend/.env`, then set `AZURE_OPENAI_ENDPOINT` (for example `https://<your-resource>.services.ai.azure.com/openai/v1`) and `MODEL_DEPLOYMENT`.
3. Install the backend: `cd backend && python3 -m venv .venv && .venv/bin/pip install -r requirements.txt`
4. Install the frontend: `cd frontend && npm install`
5. Start both servers: `./scripts/dev.sh`, then open http://localhost:5173 and drop a CV into the sidebar.

Optional settings in `backend/.env`: `VECTOR_STORE_NAME` (default `career-copilot-kb`) and `SYSTEM_PROMPT`. Suggested questions and the candidate's name live in [`frontend/src/config/prompts.ts`](frontend/src/config/prompts.ts).

> **Not hosted, by design.** Every question costs model tokens on my Azure subscription, so the app runs only on my machine for demos. The screenshots and GIF above are from real runs.

## Tests

```bash
cd backend && .venv/bin/pip install -r requirements-dev.txt && .venv/bin/pytest
cd frontend && npm test
```

`backend/scripts/spike_stream.py` re-records the stream fixtures against your own deployment. It uses a throwaway vector store and deletes it afterwards.

## Project layout

```
backend/
  app/config.py         settings from .env
  app/azure_client.py   Entra ID-authenticated OpenAI client
  app/chat.py           Responses API stream → SSE events, tool selection, retries
  app/knowledge.py      vector store lifecycle: find-or-create, upload, list, delete
  app/main.py           FastAPI routes
  tests/                pytest, with recorded stream fixtures
frontend/
  src/api/              fetch client and SSE parser
  src/state/            chat reducer and answer clean-up
  src/components/       sidebar, route line, sources, composer
scripts/
  dev.sh                runs backend and frontend together
  check-public.sh       blocks pushes that would publish .env, private files or real endpoints
```

## Credits

This project grew out of the Microsoft Learn **AI-103** labs ([MicrosoftLearning/mslearn-ai-studio](https://github.com/MicrosoftLearning/mslearn-ai-studio)): the streaming Responses API chat exercise and the web search and file search tools exercise. This version turns them into a full-stack app with a reusable knowledge base, citations, error handling and tests.

## Licence

[MIT](LICENSE)
