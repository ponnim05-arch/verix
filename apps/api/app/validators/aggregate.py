"""Aggregation: when is a field gate-eligible? (TRD Section 10, 12.1)"""
from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, field

from app.validators.arithmetic import ArithmeticVerifier
from app.validators.base import ValidationContext, ValidatorConfig, Verifier, VerifierResult
from app.validators.grounding import CrossEngineVerifier, GroundingVerifier, LegibilityVerifier
from app.validators.gst import GstConsistencyVerifier, GstinVerifier
from app.validators.schema import SchemaVerifier

HARD = {"schema", "arithmetic", "grounding", "legibility"}


@dataclass(frozen=True)
class Verdict:
    eligible: bool
    hard_failed: tuple[str, ...] = ()
    soft_failed_blocking: tuple[str, ...] = ()
    soft_passed: tuple[str, ...] = ()
    reasons: tuple[str, ...] = field(default_factory=tuple)

    @property
    def plain_reasons(self) -> list[str]:
        """Reasons without the validator prefix, for people."""
        return [r.split(": ", 1)[1] if ": " in r else r for r in self.reasons]

    def explanation(self) -> dict[str, object]:
        return {"eligible": self.eligible, "hard_failed": list(self.hard_failed), "soft_failed_blocking": list(self.soft_failed_blocking),
                "soft_passed": list(self.soft_passed), "reasons": list(self.reasons)}


def build_verifiers(cfg: ValidatorConfig) -> list[Verifier]:
    v: list[Verifier] = [SchemaVerifier(), ArithmeticVerifier(), GroundingVerifier(), LegibilityVerifier(), CrossEngineVerifier()]
    if cfg.gstin_enabled:
        v.append(GstinVerifier())
    if cfg.gst_consistency_enabled:
        v.append(GstConsistencyVerifier())
    return v


def run_all(ctx: ValidationContext, verifiers: list[Verifier] | None = None) -> dict[str, dict[str, VerifierResult]]:
    """field_id -> validator name -> result."""
    out: dict[str, dict[str, VerifierResult]] = {f.field_id: {} for f in ctx.fields}
    for v in verifiers or build_verifiers(ctx.config):
        for fid, r in v.run(ctx).items():
            out.setdefault(fid, {})[v.name] = r
    return out


def aggregate(results: Mapping[str, VerifierResult], cfg: ValidatorConfig, *, require_pass: tuple[str, ...] = ()) -> Verdict:
    """`require_pass` names validators that must have actually passed (not merely not failed). Recovery uses it so a number read from a
    degraded page is accepted only if it also adds up with the other numbers."""
    hard_failed = tuple(sorted(n for n, r in results.items() if n in HARD and r.status == "fail"))
    blocking = tuple(sorted(n for n, r in results.items() if n in cfg.blocking_soft and r.status == "fail"))
    soft_passed = tuple(sorted(n for n, r in results.items() if n not in HARD and r.status == "pass"))
    reasons = [f"{n}: {r.detail}" for n, r in sorted(results.items()) if r.status == "fail" and r.detail]
    if hard_failed or blocking:
        return Verdict(False, hard_failed, blocking, soft_passed, tuple(reasons))
    if "grounding" not in results or results["grounding"].status != "pass":
        return Verdict(False, hard_failed, blocking, soft_passed, ("grounding: not checked against the source.", *reasons))
    for name in require_pass:
        if name not in results or results[name].status != "pass":
            return Verdict(False, (), (), soft_passed, (f"{name}: this number could not be cross-checked against the others on a page that is hard to read.", *reasons))
    if cfg.require_independent_soft_pass and not soft_passed:
        return Verdict(False, (), (), (), ("No independent check confirmed this value.", *reasons))
    return Verdict(True, (), (), soft_passed, ())
