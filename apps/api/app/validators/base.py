"""Validator interface (TRD Section 10).

Validators see an immutable snapshot (`ValidationContext`) and return results only. They have no database handle and
no reference to anything mutable, so they cannot change a value (invariant 4, FR-NI).
"""
from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, field
from datetime import date
from types import MappingProxyType
from typing import Any, Literal, Protocol

from app.config import load_yaml_config
from app.processing.types import Word

Status = Literal["pass", "fail", "na"]


@dataclass(frozen=True)
class VerifierResult:
    name: str
    status: Status
    detail: str | None = None
    score: float | None = None


@dataclass(frozen=True)
class ValidatorConfig:
    arithmetic_tolerance: float = 0.01
    grounding_min_ratio: float = 0.88
    grounding_margin: float = 0.01
    crossengine_min_ratio: float = 0.88
    crossengine_margin: float = 0.03
    legibility_min_conf: float = 0.75
    require_independent_soft_pass: bool = True
    blocking_soft: tuple[str, ...] = ("crossengine", "gstin")
    gstin_enabled: bool = True
    gst_consistency_enabled: bool = True
    date_min_year: int = 1990
    date_max_future_days: int = 366
    amount_max: float = 1e11
    edge_margin: float = 0.002
    gst_slabs_percent: tuple[float, ...] = (0, 0.25, 3, 5, 12, 18, 28)
    gst_rate_tolerance_pp: float = 0.2

    @classmethod
    def from_config(cls, cfg: Mapping[str, Any] | None = None) -> ValidatorConfig:
        v = dict((cfg if cfg is not None else load_yaml_config()).get("validators", {}))
        opt = v.get("optional", {}) or {}
        d = cls()
        return cls(
            arithmetic_tolerance=float(v.get("arithmetic_tolerance", d.arithmetic_tolerance)),
            grounding_min_ratio=float(v.get("grounding_min_ratio", d.grounding_min_ratio)),
            grounding_margin=float(v.get("grounding_margin", d.grounding_margin)),
            crossengine_min_ratio=float(v.get("crossengine_min_ratio", d.crossengine_min_ratio)),
            crossengine_margin=float(v.get("crossengine_margin", d.crossengine_margin)),
            legibility_min_conf=float(v.get("legibility_min_conf", d.legibility_min_conf)),
            require_independent_soft_pass=bool(v.get("require_independent_soft_pass", d.require_independent_soft_pass)),
            edge_margin=float(v.get("edge_margin", d.edge_margin)),
            blocking_soft=tuple(v.get("blocking_soft", d.blocking_soft)),
            gstin_enabled=bool(opt.get("gstin", d.gstin_enabled)),
            gst_consistency_enabled=bool(opt.get("gst_consistency", d.gst_consistency_enabled)),
            date_min_year=int(v.get("date_min_year", d.date_min_year)),
            date_max_future_days=int(v.get("date_max_future_days", d.date_max_future_days)),
            amount_max=float(v.get("amount_max", d.amount_max)),
            gst_slabs_percent=tuple(float(x) for x in v.get("gst_slabs_percent", d.gst_slabs_percent)),
            gst_rate_tolerance_pp=float(v.get("gst_rate_tolerance_pp", d.gst_rate_tolerance_pp)),
        )


@dataclass(frozen=True)
class FieldView:
    """Read-only view of one field's candidate value."""
    field_id: str
    key: str
    row_no: int | None
    value_raw: str | None
    value_norm: Mapping[str, Any] | None
    page_no: int | None
    bbox: tuple[float, float, float, float] | None


@dataclass(frozen=True)
class ValidationContext:
    category: str
    fields: tuple[FieldView, ...]
    words: Mapping[int, tuple[Word, ...]]       # primary reading per page
    alt_words: Mapping[int, tuple[Word, ...]]   # independent second reading per page (may be empty)
    config: ValidatorConfig
    today: date
    _by_key: Mapping[str, FieldView] = field(init=False, repr=False, compare=False)

    def __post_init__(self) -> None:
        object.__setattr__(self, "_by_key", MappingProxyType({f.key: f for f in self.fields if f.row_no is None}))

    def header(self, key: str) -> FieldView | None:
        return self._by_key.get(key)

    def rows(self) -> dict[int, dict[str, FieldView]]:
        out: dict[int, dict[str, FieldView]] = {}
        for f in self.fields:
            if f.row_no is not None:
                out.setdefault(f.row_no, {})[f.key] = f
        return out


class Verifier(Protocol):
    name: str
    hard: bool

    def run(self, ctx: ValidationContext) -> dict[str, VerifierResult]:
        """Results keyed by field_id. Fields the check does not apply to are simply absent (treated as `na`)."""
        ...
