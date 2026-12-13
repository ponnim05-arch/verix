from __future__ import annotations

from collections.abc import Callable
from typing import Any

from pydantic import BaseModel

from app.providers.llm_base import LLMResult, ProviderError

Script = list[Any] | Callable[[str], Any]


class FakeProvider:
    """Deterministic scripted provider for unit and integration tests (TRD 9.1)."""
    name = "fake"

    def __init__(self, script: Script | None = None, model: str = "fake-1") -> None:
        self.script, self.model = script or [], model
        self.calls: list[dict[str, Any]] = []
        self._i = 0

    def _next(self, prompt: str) -> Any:
        if callable(self.script):
            return self.script(prompt)
        if self._i >= len(self.script):
            raise ProviderError("FakeProvider script exhausted")
        out = self.script[self._i]
        self._i += 1
        if isinstance(out, Exception):
            raise out
        return out

    def _result(self, out: Any, schema: type[BaseModel] | None) -> LLMResult:
        parsed = schema.model_validate(out) if schema is not None and not isinstance(out, BaseModel) else out
        return LLMResult(parsed=parsed, text=str(out), tokens_in=10, tokens_out=10, cost_usd=0.0, latency_ms=1, model=self.model)

    def complete(self, messages: list[dict[str, str]], *, schema: type[BaseModel] | None = None, temperature: float = 0.0,
                 seed: int | None = None, max_tokens: int = 1024) -> LLMResult:
        prompt = "\n".join(m["content"] for m in messages)
        self.calls.append({"kind": "complete", "prompt": prompt})
        return self._result(self._next(prompt), schema)

    def vision(self, image: bytes, prompt: str, *, schema: type[BaseModel] | None = None, temperature: float = 0.0,
               seed: int | None = None, max_tokens: int = 1024) -> LLMResult:
        self.calls.append({"kind": "vision", "prompt": prompt, "image_bytes": len(image)})
        return self._result(self._next(prompt), schema)
