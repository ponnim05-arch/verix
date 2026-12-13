"""Disk response cache; required for reproducible evaluation runs (TRD 9.1, NFR-1)."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any

from pydantic import BaseModel

from app.providers.llm_base import LLMProvider, LLMResult


class CachedProvider:
    def __init__(self, inner: LLMProvider, cache_dir: Path, model: str = "") -> None:
        self.inner, self.dir, self.model = inner, Path(cache_dir), model
        self.name = f"cached:{inner.name}"
        self.dir.mkdir(parents=True, exist_ok=True)
        self.hits = 0
        self.misses = 0

    def _key(self, kind: str, payload: Any, schema: type[BaseModel] | None, params: dict[str, Any], image: bytes | None = None) -> str:
        blob = json.dumps({"p": self.inner.name, "m": self.model, "k": kind, "x": payload, "s": schema.__name__ if schema else None,
                           "a": params, "i": hashlib.sha256(image).hexdigest() if image else None}, sort_keys=True, default=str)
        return hashlib.sha256(blob.encode()).hexdigest()

    def _run(self, key: str, schema: type[BaseModel] | None, call: Any) -> LLMResult:
        f = self.dir / f"{key}.json"
        if f.exists():
            self.hits += 1
            d = json.loads(f.read_text())
            parsed = schema.model_validate(d["parsed"]) if schema is not None and d["parsed"] is not None else d["parsed"]
            return LLMResult(parsed=parsed, text=d["text"], tokens_in=d["tokens_in"], tokens_out=d["tokens_out"], cost_usd=d["cost_usd"],
                             latency_ms=d["latency_ms"], model=d["model"], cached=True)
        self.misses += 1
        r: LLMResult = call()
        parsed_json = r.parsed.model_dump(mode="json") if isinstance(r.parsed, BaseModel) else r.parsed
        f.write_text(json.dumps({"parsed": parsed_json, "text": r.text, "tokens_in": r.tokens_in, "tokens_out": r.tokens_out,
                                 "cost_usd": r.cost_usd, "latency_ms": r.latency_ms, "model": r.model}))
        return r

    def complete(self, messages: list[dict[str, str]], *, schema: type[BaseModel] | None = None, temperature: float = 0.0,
                 seed: int | None = None, max_tokens: int = 1024) -> LLMResult:
        params = {"t": temperature, "seed": seed, "mt": max_tokens}
        return self._run(self._key("complete", messages, schema, params), schema,
                         lambda: self.inner.complete(messages, schema=schema, temperature=temperature, seed=seed, max_tokens=max_tokens))

    def vision(self, image: bytes, prompt: str, *, schema: type[BaseModel] | None = None, temperature: float = 0.0,
               seed: int | None = None, max_tokens: int = 1024) -> LLMResult:
        params = {"t": temperature, "seed": seed, "mt": max_tokens}
        return self._run(self._key("vision", prompt, schema, params, image), schema,
                         lambda: self.inner.vision(image, prompt, schema=schema, temperature=temperature, seed=seed, max_tokens=max_tokens))
