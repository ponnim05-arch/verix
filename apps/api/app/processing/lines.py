"""Reading-order helpers over positioned words."""
from __future__ import annotations

from dataclasses import dataclass

from app.processing.types import Word

SEGMENT_GAP = 0.035  # normalised x gap that splits a line into separate segments (columns)


def union_bbox(words: list[Word]) -> tuple[float, float, float, float] | None:
    if not words:
        return None
    return (min(w.bbox[0] for w in words), min(w.bbox[1] for w in words), max(w.bbox[2] for w in words), max(w.bbox[3] for w in words))


@dataclass
class Line:
    words: list[Word]

    @property
    def y(self) -> float:
        return sum((w.bbox[1] + w.bbox[3]) / 2 for w in self.words) / len(self.words)

    @property
    def height(self) -> float:
        return max(w.bbox[3] - w.bbox[1] for w in self.words)

    @property
    def text(self) -> str:
        return " ".join(w.text for w in self.words)

    def segments(self) -> list[list[Word]]:
        segs: list[list[Word]] = [[self.words[0]]]
        for w in self.words[1:]:
            if w.bbox[0] - segs[-1][-1].bbox[2] > SEGMENT_GAP:
                segs.append([w])
            else:
                segs[-1].append(w)
        return segs


def group_lines(words: list[Word]) -> list[Line]:
    """Cluster words into lines by vertical centre, then sort left-to-right."""
    ws = sorted(words, key=lambda w: (w.bbox[1] + w.bbox[3]) / 2)
    lines: list[list[Word]] = []
    for w in ws:
        cy, h = (w.bbox[1] + w.bbox[3]) / 2, w.bbox[3] - w.bbox[1]
        if lines:
            last = lines[-1]
            ly = sum((x.bbox[1] + x.bbox[3]) / 2 for x in last) / len(last)
            lh = max(x.bbox[3] - x.bbox[1] for x in last)
            if abs(cy - ly) <= 0.6 * max(h, lh):
                last.append(w)
                continue
        lines.append([w])
    return [Line(sorted(ln, key=lambda w: w.bbox[0])) for ln in lines]
