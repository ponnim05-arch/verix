"""Recovery budgets (TRD 11.5): retries per field, tool runs per document, a time limit and a cost cap. All from configuration."""
from __future__ import annotations

import time
from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any

from app.config import load_yaml_config


@dataclass
class Budget:
    max_per_field: int = 2
    max_actions_per_doc: int = 6   # tool runs: one run may repair many fields at once, so this counts runs, not per-field attempts
    deadline: float | None = None  # time.monotonic() value
    cost_cap_usd: float = 0.25
    actions_used: int = 0
    cost_used: float = 0.0

    @classmethod
    def from_config(cls, cfg: Mapping[str, Any] | None = None, *, deadline: float | None = None) -> Budget:
        h = dict((cfg if cfg is not None else load_yaml_config()).get("healing", {}))
        return cls(max_per_field=int(h.get("max_retries_per_field", 2)), max_actions_per_doc=int(h.get("max_retries_per_document", 6)),
                   deadline=deadline, cost_cap_usd=float(h.get("document_cost_cap_usd", 0.25)))

    def field_ok(self, attempts: int) -> bool:
        return attempts < self.max_per_field

    def exhausted(self) -> str | None:
        """Why no further action may start, or None."""
        if self.actions_used >= self.max_actions_per_doc:
            return "The recovery budget for this document was used up."
        if self.cost_used >= self.cost_cap_usd:
            return "The cost limit for this document was reached."
        if self.deadline is not None and time.monotonic() > self.deadline:
            return "The time limit for this document was reached."
        return None

    def spend(self, cost_usd: float) -> None:
        self.actions_used += 1
        self.cost_used += cost_usd
