"""F4 tool chaos: wrap a tool so it fails on a seeded schedule (timeouts and malformed output)."""
from __future__ import annotations

import random
from typing import Any

from app.faults.catalog import FaultRecord
from app.processing.ocr_base import OCREngine
from app.processing.types import OCRResult


class ToolTimeoutError(TimeoutError):
    """The wrapped tool did not answer in time (injected)."""


class ToolChaos:
    """Wraps an OCR engine. Each call draws from a seeded generator, so a run is reproducible and every injected failure is logged."""

    def __init__(self, engine: OCREngine, *, p_timeout: float = 0.0, p_malformed: float = 0.0, seed: int = 0) -> None:
        self._engine, self.p_timeout, self.p_malformed, self.seed = engine, p_timeout, p_malformed, seed
        self._rng = random.Random(seed)
        self.name = engine.name
        self.log: list[dict[str, Any]] = []

    @property
    def record(self) -> FaultRecord:
        return FaultRecord("tool_chaos", {"p_timeout": self.p_timeout, "p_malformed": self.p_malformed}, self.seed, "F4")

    def read(self, png: bytes) -> OCRResult:
        draw = self._rng.random()
        if draw < self.p_timeout:
            self.log.append({"call": len(self.log) + 1, "injected": "timeout"})
            raise ToolTimeoutError("OCR engine timed out (injected)")
        if draw < self.p_timeout + self.p_malformed:
            self.log.append({"call": len(self.log) + 1, "injected": "malformed"})
            raise ValueError("OCR engine returned malformed output (injected)")
        self.log.append({"call": len(self.log) + 1, "injected": None})
        return self._engine.read(png)
