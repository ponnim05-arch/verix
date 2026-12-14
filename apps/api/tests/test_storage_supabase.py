"""SupabaseFileStore against an in-memory fake of the Storage REST API (no network)."""
from __future__ import annotations

import json
from pathlib import Path

import httpx
import pytest

from app import deps
from app.config import Settings
from app.storage import FileStore, LocalFileStore, StorageError
from app.storage_supabase import SupabaseFileStore

BASE = "https://proj.supabase.co/storage/v1"


class FakeStorage:
    """Just enough of Supabase Storage: upload, authenticated get/head, folder-level list, bulk delete."""

    def __init__(self, fail: int | None = None) -> None:
        self.objects: dict[str, bytes] = {}
        self.fail = fail
        self.auth_seen: list[str] = []

    def __call__(self, req: httpx.Request) -> httpx.Response:
        self.auth_seen.append(req.headers.get("authorization", ""))
        if self.fail:
            return httpx.Response(self.fail, json={"message": "boom"})
        path = req.url.path.removeprefix("/storage/v1")
        if req.method == "POST" and path.startswith("/object/list/verix"):
            body = json.loads(req.content)
            prefix = body["prefix"].rstrip("/") + "/"
            names: dict[str, bool] = {}
            for key in self.objects:
                if key.startswith(prefix):
                    head, _, rest = key[len(prefix):].partition("/")
                    names[head] = bool(rest)
            return httpx.Response(200, json=[{"name": n, "id": None if folder else "x"} for n, folder in sorted(names.items())])
        if req.method == "POST" and path.startswith("/object/verix/"):
            key = path.removeprefix("/object/verix/")  # httpx hands us the decoded path, as the real server would
            if key in self.objects and req.headers.get("x-upsert") != "true":
                return httpx.Response(400, json={"statusCode": "409", "error": "Duplicate", "message": "The resource already exists"})
            self.objects[key] = req.content
            return httpx.Response(200, json={"Key": f"verix/{key}"})
        if req.method == "DELETE" and path == "/object/verix":
            for k in json.loads(req.content)["prefixes"]:
                self.objects.pop(k, None)
            return httpx.Response(200, json=[])
        if req.method in ("GET", "HEAD") and path.startswith("/object/authenticated/verix/"):
            key = path.removeprefix("/object/authenticated/verix/")
            if key not in self.objects:
                return httpx.Response(400, json={"statusCode": "404", "error": "not_found", "message": "Object not found"})
            return httpx.Response(200, content=self.objects[key])
        return httpx.Response(404, json={"message": f"unhandled {req.method} {path}"})


def _store(fake: FakeStorage) -> SupabaseFileStore:
    return SupabaseFileStore("https://proj.supabase.co", "service-key", "verix", client=httpx.Client(transport=httpx.MockTransport(fake)))


def test_put_get_round_trip_sends_the_service_key() -> None:
    fake = FakeStorage()
    s = _store(fake)
    s.put("documents/doc_1/original.png", b"\x89PNG")
    assert s.get("documents/doc_1/original.png") == b"\x89PNG"
    assert set(fake.auth_seen) == {"Bearer service-key"}


def test_put_twice_is_refused_and_overwrite_allowed() -> None:
    s = _store(FakeStorage())
    s.put("a/b.png", b"1")
    with pytest.raises(FileExistsError):
        s.put("a/b.png", b"2")
    s.put("a/b.png", b"3", overwrite=True)
    assert s.get("a/b.png") == b"3"


def test_get_missing_raises_file_not_found_and_exists_reports_it() -> None:
    s = _store(FakeStorage())
    with pytest.raises(FileNotFoundError):
        s.get("nope.png")
    assert s.exists("nope.png") is False
    s.put("yes.png", b"1")
    assert s.exists("yes.png") is True


def test_delete_prefix_removes_nested_objects_and_counts_them() -> None:
    fake = FakeStorage()
    s = _store(fake)
    for k in ("documents/doc_1/original.png", "documents/doc_1/pages/1.png", "documents/doc_1/pages/2.png", "documents/doc_2/original.png"):
        s.put(k, b"x")
    assert s.delete_prefix("documents/doc_1/") == 3
    assert list(fake.objects) == ["documents/doc_2/original.png"]
    assert s.delete_prefix("documents/doc_1/") == 0


def test_server_error_becomes_storage_error() -> None:
    s = _store(FakeStorage(fail=500))
    for call in (lambda: s.put("k", b"1"), lambda: s.get("k"), lambda: s.exists("k"), lambda: s.delete_prefix("k/")):
        with pytest.raises(StorageError):
            call()


def test_keys_with_spaces_and_unicode_round_trip() -> None:
    s = _store(FakeStorage())
    s.put("documents/doc_1/my file é.png", b"1")
    assert s.get("documents/doc_1/my file é.png") == b"1"


def test_get_store_defaults_to_local_and_switches_by_setting(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("VERIX_STORAGE_DIR", str(tmp_path))
    deps.get_store.cache_clear()
    from app.config import get_settings
    get_settings.cache_clear()
    assert isinstance(deps.get_store(), LocalFileStore)
    monkeypatch.setenv("VERIX_STORAGE_BACKEND", "supabase")
    monkeypatch.setenv("VERIX_SUPABASE_URL", "https://proj.supabase.co")
    monkeypatch.setenv("VERIX_SUPABASE_SERVICE_KEY", "k")
    deps.get_store.cache_clear()
    get_settings.cache_clear()
    store: FileStore = deps.get_store()
    assert isinstance(store, SupabaseFileStore)
    deps.get_store.cache_clear()
    get_settings.cache_clear()


def test_supabase_backend_without_credentials_names_the_missing_setting() -> None:
    with pytest.raises(RuntimeError, match="VERIX_SUPABASE_SERVICE_KEY"):
        deps.build_store(Settings(storage_backend="supabase", supabase_url="https://proj.supabase.co", supabase_service_key=""))
