from __future__ import annotations

from fastapi import APIRouter

router = APIRouter()


@router.get("/health")
def health() -> dict[str, object]:
    """Liveness and dependency status (TRD Section 7)."""
    return {"status": "ok", "service": "verix-api", "dependencies": {"database": "unchecked"}}
