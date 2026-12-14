"""FileStore interface (TRD principle 6). Originals are immutable and hashed (FR-ING-3)."""
from __future__ import annotations

import hashlib
import shutil
from pathlib import Path
from typing import Protocol


class StorageError(Exception):
    """The storage backend could not complete a request (network, auth, server error)."""


class FileStore(Protocol):
    def put(self, key: str, data: bytes, *, overwrite: bool = False) -> str: ...
    def get(self, key: str) -> bytes: ...
    def exists(self, key: str) -> bool: ...
    def delete_prefix(self, prefix: str) -> int: ...  # remove every object whose key starts with prefix; returns how many


class LocalFileStore:
    def __init__(self, root: Path) -> None:
        self.root = Path(root).resolve()
        self.root.mkdir(parents=True, exist_ok=True)

    def path(self, key: str) -> Path:
        p = (self.root / key).resolve()
        if not p.is_relative_to(self.root):  # path traversal guard
            raise ValueError("invalid storage key")
        return p

    def put(self, key: str, data: bytes, *, overwrite: bool = False) -> str:
        p = self.path(key)
        if p.exists() and not overwrite:
            raise FileExistsError(key)  # originals are immutable
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes(data)
        return key

    def get(self, key: str) -> bytes:
        return self.path(key).read_bytes()

    def exists(self, key: str) -> bool:
        return self.path(key).exists()

    def delete_prefix(self, prefix: str) -> int:
        target = self.path(prefix)
        if target == self.root:
            raise ValueError("refusing to delete the storage root")
        if not target.exists():
            return 0
        n = sum(1 for f in target.rglob("*") if f.is_file()) if target.is_dir() else 1
        shutil.rmtree(target) if target.is_dir() else target.unlink()
        return n


def sha256_hex(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()
