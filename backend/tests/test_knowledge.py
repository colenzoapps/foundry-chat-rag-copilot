from types import SimpleNamespace as NS

import pytest

from app.knowledge import KBFile, KnowledgeBase, UnsupportedFileType


class State:
    """In-memory stand-in for Azure: vector stores and uploaded files."""

    def __init__(self, stores):
        self.stores = stores
        self.created = 0
        self.names = {}          # file_id -> filename
        self.store_files = {}    # store_id -> {file_id: size}
        self.uploads = []
        self.vs_deleted = []
        self.files_deleted = []


class FakeVSFiles:
    def __init__(self, st):
        self.st = st

    def list(self, vector_store_id):
        return [NS(id=fid, status="completed", usage_bytes=size)
                for fid, size in self.st.store_files.get(vector_store_id, {}).items()]

    def delete(self, file_id, vector_store_id):
        self.st.vs_deleted.append((vector_store_id, file_id))
        self.st.store_files[vector_store_id].pop(file_id, None)


class FakeBatches:
    def __init__(self, st):
        self.st = st

    def upload_and_poll(self, vector_store_id, files):
        for name, content in files:
            fid = f"file-{len(self.st.names) + 1}"
            self.st.names[fid] = name
            self.st.store_files.setdefault(vector_store_id, {})[fid] = len(content)
            self.st.uploads.append(name)
        return NS(file_counts=NS(completed=len(files)))


class FakeVectorStores:
    def __init__(self, st):
        self.st = st
        self.files = FakeVSFiles(st)
        self.file_batches = FakeBatches(st)

    def list(self):
        return list(self.st.stores)

    def create(self, name):
        self.st.created += 1
        s = NS(id=f"vs_new{self.st.created}", name=name)
        self.st.stores.append(s)
        return s


class FakeFiles:
    def __init__(self, st):
        self.st = st

    def retrieve(self, file_id):
        return NS(id=file_id, filename=self.st.names[file_id])

    def delete(self, file_id):
        self.st.files_deleted.append(file_id)


def make(existing=None):
    st = State(existing or [])
    client = NS(vector_stores=FakeVectorStores(st), files=FakeFiles(st))
    return st, KnowledgeBase(client, "career-copilot-kb")


def test_reuses_existing_store():
    st, kb = make([NS(id="vs_other", name="other"), NS(id="vs_existing", name="career-copilot-kb")])
    assert kb.store_id() == "vs_existing"
    assert st.created == 0


def test_creates_store_once():
    st, kb = make()
    first = kb.store_id()
    assert kb.store_id() == first
    assert st.created == 1


def test_upload_rejects_unsupported():
    st, kb = make()
    with pytest.raises(UnsupportedFileType) as exc:
        kb.upload([("cv.pdf", b"x"), ("pic.png", b"x")])
    assert ".pdf" in str(exc.value) and ".docx" in str(exc.value)
    assert st.uploads == []


def test_upload_then_list_maps_filenames():
    st, kb = make()
    files = kb.upload([("cv.pdf", b"hello")])
    assert files == [KBFile(id="file-1", filename="cv.pdf", status="completed", bytes=5)]
    assert kb.has_files() is True


def test_has_files_false_when_empty():
    _, kb = make()
    assert kb.has_files() is False


def test_delete_removes_store_entry_and_file():
    st, kb = make()
    kb.upload([("cv.pdf", b"hello")])
    kb.delete("file-1")
    assert st.vs_deleted == [(kb.store_id(), "file-1")]
    assert st.files_deleted == ["file-1"]
    assert kb.list_files() == []
