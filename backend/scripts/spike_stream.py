"""Record real Responses API stream events as test fixtures.

Run once against your own Azure deployment:  .venv/bin/python scripts/spike_stream.py
Creates a throwaway vector store and deletes it afterwards.
"""

import json
import sys
from pathlib import Path
from urllib.parse import urlparse

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.azure_client import make_client  # noqa: E402
from app.config import get_settings  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
FIXTURES = ROOT / "tests" / "fixtures"
CV = ROOT.parent / "private" / "Colin_Appiah_CV_FDE_RAG.pdf"


def record(client, settings, path, prompt, tools):
    host = urlparse(settings.azure_openai_endpoint).hostname or ""
    resource = host.split(".")[0]
    seen = set()
    with path.open("w") as out:
        stream = client.responses.create(
            model=settings.model_deployment,
            instructions=settings.system_prompt,
            input=prompt,
            tools=tools,
            stream=True,
        )
        for event in stream:
            seen.add(event.type)
            line = json.dumps(event.model_dump(mode="json"))
            if resource:
                line = line.replace(resource, "example")
            out.write(line + "\n")
    print(path.name, sorted(seen))


def main():
    settings = get_settings()
    client = make_client(settings)
    FIXTURES.mkdir(parents=True, exist_ok=True)

    record(client, settings, FIXTURES / "stream_web.jsonl",
           "What is the latest Azure AI Foundry announcement? Cite sources.",
           [{"type": "web_search"}])

    store = client.vector_stores.create(name="spike-throwaway")
    try:
        with CV.open("rb") as f:
            client.vector_stores.file_batches.upload_and_poll(vector_store_id=store.id, files=[f])
        record(client, settings, FIXTURES / "stream_file.jsonl",
               "What RAG experience does the candidate have?",
               [{"type": "file_search", "vector_store_ids": [store.id]}])
    finally:
        for vf in client.vector_stores.files.list(vector_store_id=store.id):
            client.files.delete(vf.id)
        client.vector_stores.delete(store.id)
        print("cleaned up throwaway store")


if __name__ == "__main__":
    main()
