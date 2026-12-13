"""Document routes. Implemented progressively (P3+); signatures define the contract now (TRD Section 7)."""
from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, File, Form, HTTPException, Query, Response, UploadFile

from app.schemas import contract as C

router = APIRouter(prefix="/documents", tags=["documents"])


def _todo() -> HTTPException:
    return HTTPException(status_code=501, detail="Not implemented yet")


@router.post("", response_model=list[C.DocumentSummary])
async def upload_documents(
    files: Annotated[list[UploadFile], File()],
    category: Annotated[C.DocCategory | None, Form()] = None,
    auto_process: Annotated[bool, Form()] = True,
) -> list[C.DocumentSummary]:
    raise _todo()


@router.get("", response_model=list[C.DocumentSummary])
def list_documents(
    status: C.DocumentStatus | None = None,
    category: C.DocCategory | None = None,
    q: str | None = None,
    limit: Annotated[int, Query(ge=1, le=200)] = 50,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> list[C.DocumentSummary]:
    raise _todo()


@router.get("/{document_id}", response_model=C.DocumentSummary)
def get_document(document_id: str) -> C.DocumentSummary:
    raise _todo()


@router.patch("/{document_id}", response_model=C.DocumentSummary)
def patch_document(document_id: str, body: C.CategoryPatch) -> C.DocumentSummary:
    raise _todo()


@router.get("/{document_id}/pages/{page_no}/image", response_class=Response)
def page_image(document_id: str, page_no: int) -> None:
    raise _todo()


@router.post("/{document_id}/process", response_model=C.Job)
def process_document(document_id: str, body: C.ProcessRequest | None = None) -> C.Job:
    raise _todo()


@router.get("/{document_id}/result", response_model=C.DocumentResult)
def get_result(document_id: str) -> C.DocumentResult:
    raise _todo()


@router.get("/{document_id}/recovery", response_model=C.RecoveryHistory)
def get_recovery(document_id: str) -> C.RecoveryHistory:
    raise _todo()
