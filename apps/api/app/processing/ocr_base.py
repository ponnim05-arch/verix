from __future__ import annotations

from typing import Protocol

from app.processing.types import OCRResult, Word


class OCREngine(Protocol):
    name: str

    def read(self, png: bytes) -> OCRResult: ...


class FakeOCR:
    """Scripted OCR for tests: returns the words it was given."""
    name = "fake_ocr"

    def __init__(self, words: list[Word], conf: float = 0.95, width: int = 1000, height: int = 1000) -> None:
        self._words, self._conf, self._w, self._h = words, conf, width, height
        self.calls = 0

    def read(self, png: bytes) -> OCRResult:
        self.calls += 1
        return OCRResult(words=list(self._words), mean_conf=self._conf, engine=self.name, version="1", width=self._w, height=self._h)
