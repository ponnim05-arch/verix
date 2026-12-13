"""Provider interface (TRD 9.1). Business logic never calls an SDK directly (CLAUDE.md rule 7)."""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Protocol

from pydantic import BaseModel


@dataclass
class LLMResult:
    parsed: Any = None
    text: str = ""
    tokens_in: int = 0
    tokens_out: int = 0
    cost_usd: float = 0.0
    latency_ms: int = 0
    model: str = ""
    cached: bool = False
    meta: dict[str, Any] = field(default_factory=dict)


class LLMProvider(Protocol):
    name: str

    def complete(self, messages: list[dict[str, str]], *, schema: type[BaseModel] | None = None, temperature: float = 0.0,
                 seed: int | None = None, max_tokens: int = 1024) -> LLMResult: ...

    def vision(self, image: bytes, prompt: str, *, schema: type[BaseModel] | None = None, temperature: float = 0.0,
               seed: int | None = None, max_tokens: int = 1024) -> LLMResult: ...


class ProviderError(Exception):
    """Raised for transport/format failures; counted as an F4 tool failure by the healing loop."""
