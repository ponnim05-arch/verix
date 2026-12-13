from __future__ import annotations

from fastapi import APIRouter

from app.schemas.contract import Health

router = APIRouter()


@router.get("/health", response_model=Health)
def health() -> Health:
    """Liveness and dependency status (TRD Section 7)."""
    return Health(status="ok", service="verix-api", dependencies={"database": "unchecked"})
