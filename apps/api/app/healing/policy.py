"""Recovery policies (TRD 11.4). A policy chooses an action for a diagnosed failure; it never sees or sets a value."""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Protocol


@dataclass(frozen=True)
class ActionChoice:
    action_id: str
    params: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class PolicyContext:
    field_key: str
    row_no: int | None
    category: str
    signals: dict[str, Any]
    failed_actions: frozenset[str]
    attempt_index: int
    available: frozenset[str]  # actions that can run in this setup (e.g. the vision model is off unless configured)


class RecoveryPolicy(Protocol):
    name: str

    def select(self, ctx: PolicyContext) -> ActionChoice | None: ...

    def update(self, ctx: PolicyContext, choice: ActionChoice, reward: float) -> None: ...


class RulePolicy:
    """Category to an ordered list of actions, skipping actions that already failed for this field or cannot run here."""
    name = "rules"
    ORDER: dict[str, tuple[str, ...]] = {
        "F1": ("R1_preprocess_reocr", "R2_alt_ocr_engine", "R3_vlm_region_reinspect"),
        "F2": ("R4_alt_pdf_extractor", "R5_render_and_ocr"),
        "F3": ("R6_grounded_regenerate", "R3_vlm_region_reinspect"),
        "F4": ("R2_alt_ocr_engine", "R1_preprocess_reocr", "R5_render_and_ocr"),  # a failed tool: fall back to a different route (R8)
    }

    def select(self, ctx: PolicyContext) -> ActionChoice | None:
        for action_id in self.ORDER.get(ctx.category, ()):
            if action_id in ctx.available and action_id not in ctx.failed_actions:
                return ActionChoice(action_id)
        return None

    def update(self, ctx: PolicyContext, choice: ActionChoice, reward: float) -> None:
        return None  # rules do not learn


class BlindRetryPolicy:
    """System B: no diagnosis. Whatever failed, repeat the same step with the same settings until the attempt budget is spent."""
    name = "blind_retry"
    ACTION = "R0_blind_retry"

    def select(self, ctx: PolicyContext) -> ActionChoice | None:
        return ActionChoice(self.ACTION) if self.ACTION in ctx.available else None

    def update(self, ctx: PolicyContext, choice: ActionChoice, reward: float) -> None:
        return None


class ForcedPolicy:
    """Always the same action. Used only to log what each action would have achieved on a training document (P9 episodes)."""

    def __init__(self, action_id: str) -> None:
        self.ACTION, self.name = action_id, f"forced:{action_id}"

    def select(self, ctx: PolicyContext) -> ActionChoice | None:
        return ActionChoice(self.ACTION) if self.ACTION in ctx.available and self.ACTION not in ctx.failed_actions else None

    def update(self, ctx: PolicyContext, choice: ActionChoice, reward: float) -> None:
        return None
