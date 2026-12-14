"""FileStore on Supabase Storage (REST). Server-side only: the service key bypasses row-level security and must never reach a browser."""
from __future__ import annotations

from typing import Any
from urllib.parse import quote

import httpx

from app.storage import StorageError

PAGE = 1000  # Storage lists and bulk-deletes at most 1000 objects per request


class SupabaseFileStore:
    def __init__(self, url: str, key: str, bucket: str, *, client: httpx.Client | None = None, timeout_s: float = 30.0) -> None:
        self._base = url.rstrip("/") + "/storage/v1"
        self._bucket = bucket
        self._http = client or httpx.Client(timeout=timeout_s)
        self._headers = {"Authorization": f"Bearer {key}", "apikey": key}

    def _url(self, route: str, key: str = "") -> str:
        return f"{self._base}/{route}/{self._bucket}" + (f"/{quote(key, safe='/')}" if key else "")

    def _send(self, method: str, url: str, *, content: bytes | None = None, json: Any = None, headers: dict[str, str] | None = None) -> httpx.Response:
        try:
            return self._http.request(method, url, content=content, json=json, headers={**self._headers, **(headers or {})})
        except httpx.HTTPError as exc:
            raise StorageError(f"storage unreachable: {type(exc).__name__}") from exc

    @staticmethod
    def _is(resp: httpx.Response, code: int) -> bool:
        """Storage reports some errors as HTTP 400 with the real status in the JSON body."""
        if resp.status_code == code:
            return True
        try:
            return str(resp.json().get("statusCode")) == str(code)
        except (ValueError, AttributeError):
            return False

    def put(self, key: str, data: bytes, *, overwrite: bool = False) -> str:
        r = self._send("POST", self._url("object", key), content=data, headers={"x-upsert": "true" if overwrite else "false", "Content-Type": "application/octet-stream"})
        if self._is(r, 409):
            raise FileExistsError(key)  # originals are immutable
        if r.status_code >= 300:
            raise StorageError(f"upload failed ({r.status_code})")
        return key

    def get(self, key: str) -> bytes:
        r = self._send("GET", self._url("object/authenticated", key))
        if self._is(r, 404):
            raise FileNotFoundError(key)
        if r.status_code >= 300:
            raise StorageError(f"download failed ({r.status_code})")
        return r.content

    def exists(self, key: str) -> bool:
        r = self._send("HEAD", self._url("object/authenticated", key))
        if r.status_code < 300:
            return True
        if self._is(r, 404) or r.status_code == 400:  # HEAD has no body, so Storage's 400-with-404 shows as a bare 400
            return False
        raise StorageError(f"lookup failed ({r.status_code})")

    def _list(self, prefix: str) -> list[str]:
        """Every object key under prefix, walking folders (Storage lists one level at a time)."""
        keys: list[str] = []
        stack = [prefix.rstrip("/")]
        while stack:
            folder = stack.pop()
            offset = 0
            while True:
                r = self._send("POST", self._url("object/list"), json={"prefix": folder, "limit": PAGE, "offset": offset})
                if r.status_code >= 300:
                    raise StorageError(f"list failed ({r.status_code})")
                entries = r.json()
                for e in entries:
                    path = f"{folder}/{e['name']}" if folder else e["name"]
                    (keys.append(path) if e.get("id") else stack.append(path))
                if len(entries) < PAGE:
                    break
                offset += PAGE
        return keys

    def delete_prefix(self, prefix: str) -> int:
        if not prefix.strip("/"):
            raise ValueError("refusing to delete the whole bucket")
        keys = self._list(prefix)
        for i in range(0, len(keys), PAGE):
            r = self._send("DELETE", self._url("object"), json={"prefixes": keys[i:i + PAGE]})
            if r.status_code >= 300:
                raise StorageError(f"delete failed ({r.status_code})")
        return len(keys)
