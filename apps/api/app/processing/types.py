from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(frozen=True)
class Word:
    """A positioned word. bbox is normalised 0..1, origin top-left."""
    text: str
    bbox: tuple[float, float, float, float]
    conf: float = 1.0  # 0..1; PDF text-layer words carry 1.0


@dataclass
class OCRResult:
    words: list[Word]
    mean_conf: float
    engine: str
    version: str
    width: int = 0
    height: int = 0
    params: dict[str, object] = field(default_factory=dict)

    @property
    def text(self) -> str:
        return " ".join(w.text for w in self.words)
