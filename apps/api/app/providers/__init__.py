from __future__ import annotations

from app.config import REPO_ROOT, Settings, get_settings, load_yaml_config
from app.providers.cache import CachedProvider
from app.providers.fake import FakeProvider
from app.providers.hosted import HostedProvider
from app.providers.llm_base import LLMProvider


def build_provider(settings: Settings | None = None) -> LLMProvider:
    """Provider selection is configuration only (NFR-11)."""
    s = settings or get_settings()
    cfg = load_yaml_config().get("provider", {})
    inner: LLMProvider
    if s.provider == "hosted":
        inner = HostedProvider(s.hosted_api_key, s.hosted_model or str(cfg.get("model", "")))
    else:
        inner = FakeProvider()
    if cfg.get("cache", True) and s.provider != "fake":
        return CachedProvider(inner, REPO_ROOT / ".llm_cache", model=s.hosted_model)
    return inner
