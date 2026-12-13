"""Bounding-box alignment: fuzzy-match extracted values to OCR words (TRD 9.4)."""
from __future__ import annotations

import re
from dataclasses import dataclass

from rapidfuzz import fuzz

from app.processing.lines import union_bbox
from app.processing.types import Word


def _norm(s: str) -> str:
    return re.sub(r"[^\w.]", "", s.replace("₹", "")).lower()


@dataclass(frozen=True)
class Alignment:
    bbox: tuple[float, float, float, float] | None
    ratio: float
    words: tuple[Word, ...] = ()


def align(value: str | None, words: list[Word], min_ratio: float = 0.88) -> Alignment:
    """Best window of consecutive words whose joined text matches `value`. No match => bbox None (page-level fallback)."""
    if not value or not words:
        return Alignment(None, 0.0)
    target = _norm(value)
    n = max(len(value.split()), 1)
    best: tuple[float, list[Word]] = (0.0, [])
    for size in {max(n - 1, 1), n, n + 1}:
        for i in range(0, len(words) - size + 1):
            win = words[i:i + size]
            r = fuzz.ratio(_norm("".join(w.text for w in win)), target) / 100
            if r > best[0]:
                best = (r, win)
    if best[0] >= min_ratio:
        return Alignment(union_bbox(best[1]), best[0], tuple(best[1]))
    return Alignment(None, best[0])


def alignment_rate(alignments: list[Alignment]) -> float:
    return sum(a.bbox is not None for a in alignments) / len(alignments) if alignments else 0.0
