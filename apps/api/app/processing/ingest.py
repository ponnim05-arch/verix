"""Upload validation by content, size and page count (FR-ING-1)."""
from __future__ import annotations

import io
from dataclasses import dataclass

import pymupdf
from PIL import Image, UnidentifiedImageError

Image.MAX_IMAGE_PIXELS = 60_000_000  # decompression-bomb guard (TRD 16)


class UploadError(Exception):
    def __init__(self, code: str, message: str, status: int = 400, details: dict[str, object] | None = None) -> None:
        super().__init__(message)
        self.code, self.message, self.status, self.details = code, message, status, details


@dataclass(frozen=True)
class Inspection:
    kind: str  # pdf | jpeg | png
    mime: str
    page_count: int


MIME = {"pdf": "application/pdf", "jpeg": "image/jpeg", "png": "image/png"}


def sniff(data: bytes) -> str | None:
    if data[:4] == b"%PDF":
        return "pdf"
    if data[:3] == b"\xff\xd8\xff":
        return "jpeg"
    if data[:8] == b"\x89PNG\r\n\x1a\n":
        return "png"
    return None


def inspect_upload(data: bytes, *, max_bytes: int, max_pages: int) -> Inspection:
    if len(data) > max_bytes:
        raise UploadError("file_too_large", f"This file is larger than {max_bytes // (1024 * 1024)} MB. Compress it or split it, then upload again.", 413)
    kind = sniff(data)
    if kind is None:
        raise UploadError("unsupported_type", "This file type is not supported. Upload a PDF, JPG, JPEG or PNG.", 415)
    if kind == "pdf":
        try:
            with pymupdf.open(stream=data, filetype="pdf") as doc:
                if doc.needs_pass:
                    raise UploadError("encrypted_pdf", "This PDF is password protected. Remove the password, then upload again.", 422)
                n = doc.page_count
        except UploadError:
            raise
        except Exception as exc:
            raise UploadError("corrupt_file", "This file could not be read. Check that it opens on your computer, then upload again.", 422) from exc
        if n < 1:
            raise UploadError("corrupt_file", "This PDF has no pages.", 422)
        if n > max_pages:
            raise UploadError("too_many_pages", f"This file has {n} pages. The limit is {max_pages}. Split it, then upload again.", 413, {"pages": n})
        return Inspection("pdf", MIME["pdf"], n)
    try:
        with Image.open(io.BytesIO(data)) as im:
            im.verify()
    except (UnidentifiedImageError, OSError, Image.DecompressionBombError) as exc:
        raise UploadError("corrupt_file", "This file could not be read. Check that it opens on your computer, then upload again.", 422) from exc
    return Inspection(kind, MIME[kind], 1)
