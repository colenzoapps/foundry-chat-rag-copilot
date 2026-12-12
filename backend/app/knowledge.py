"""Knowledge base backed by a single, reused Azure OpenAI vector store.

Unlike the lab script (which created a new store on every run), the store is
looked up by name and created only if missing, so uploads persist between runs.
"""

from dataclasses import dataclass
from pathlib import PurePath
from threading import Lock

ALLOWED_EXTENSIONS = {".pdf", ".docx", ".md", ".txt"}


class UnsupportedFileType(ValueError):
    pass


@dataclass
class KBFile:
    id: str
    filename: str
    status: str
    bytes: int


class KnowledgeBase:
    def __init__(self, client, name: str):
        self.client = client
        self.name = name
        self._store_id: str | None = None
        self._lock = Lock()

    def store_id(self) -> str:
        with self._lock:
            if self._store_id is None:
                existing = next(
                    (s for s in self.client.vector_stores.list() if s.name == self.name), None
                )
                store = existing or self.client.vector_stores.create(name=self.name)
                self._store_id = store.id
            return self._store_id

    def list_files(self) -> list[KBFile]:
        files = self.client.vector_stores.files.list(vector_store_id=self.store_id())
        return [
            KBFile(
                id=f.id,
                filename=self.client.files.retrieve(f.id).filename,
                status=f.status,
                bytes=f.usage_bytes,
            )
            for f in files
        ]

    def has_files(self) -> bool:
        # Cheap check (no filename lookups) — called on every chat turn.
        return any(True for _ in self.client.vector_stores.files.list(vector_store_id=self.store_id()))

    def upload(self, files: list[tuple[str, bytes]]) -> list[KBFile]:
        bad = [name for name, _ in files if PurePath(name).suffix.lower() not in ALLOWED_EXTENSIONS]
        if bad:
            allowed = ", ".join(sorted(ALLOWED_EXTENSIONS))
            raise UnsupportedFileType(
                f"Unsupported file type: {', '.join(bad)}. Allowed types: {allowed}."
            )
        self.client.vector_stores.file_batches.upload_and_poll(
            vector_store_id=self.store_id(), files=files
        )
        return self.list_files()

    def delete(self, file_id: str) -> None:
        self.client.vector_stores.files.delete(file_id=file_id, vector_store_id=self.store_id())
        self.client.files.delete(file_id)
