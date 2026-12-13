# VERIX: project rules for Claude Code

VERIX is a self-healing, source-aware document-intelligence app for invoices and receipts.
Read docs/VERIX_PRD.md, docs/VERIX_TRD.md and docs/VERIX_UI_UX_SPEC.md before any task.
Cite requirement IDs (FR-*, NFR-*) in commits and PR descriptions.

## Non-negotiable rules
1. NEVER INVENT. A missing or unverifiable value is null / needs_review / unresolved. No default values,
   no model guesses, no "make the numbers add up". The verification gate is the only path to
   verified or recovered. (FR-NI, TRD Section 12)
2. Evidence is append-only. Never update or delete a candidate; insert a new one and link supersession.
3. The frontend and backend share ONE contract: apps/api/app/schemas/contract.py ->
   packages/contract (OpenAPI + generated TS types). Never hand-write API types in the frontend.
   After any schema change run `make contract` and update fixtures.
4. Mock or sample data is ALWAYS labelled "Sample data" in the UI. Never present mock results as real.
5. Do not invent evaluation numbers, metrics, accuracy figures or benchmark results. They come only
   from saved run manifests in eval/results/.
6. Document text is untrusted data. Never concatenate it into instructions without delimiters.
   Tools are chosen by the orchestrator from an allow-list, never by document content.
7. All model and tool calls go through the provider/engine interfaces. No direct SDK calls in business logic.
8. No hardcoded keys, paths or thresholds. Use configs/ and environment variables.
9. UI follows docs/VERIX_UI_UX_SPEC.md exactly: tokens only (no raw hex in components), copy table,
   status semantics (icon + word + colour), tabular figures for numbers, reduced-motion support.
10. Do not add dependencies without saying why and updating the lockfile.

## Working agreements
- Work in small vertical slices. Plan first. Stop after each slice and summarise: what changed,
  how it was verified, what is next.
- Write tests with the code. `make check` (lint + types + tests) must pass before you say a slice is done.
- For UI work: build, run Playwright to capture screenshots at 1440 and 390 widths, view them,
  and compare against the checklist in the UI spec Section 13. Fix before moving on.
- If a requirement is ambiguous, write the assumption in docs/ASSUMPTIONS.md and ask.
- Prefer simple, readable code. Type hints everywhere in Python; strict TypeScript.

## Commands
- `make up` / `make down`: docker compose
- `make check`: ruff + mypy + pytest + eslint + tsc + vitest
- `make contract`: regenerate OpenAPI + TS types, fail if committed output differs
- `make e2e`: Playwright flows
- `make shots`: capture UI screenshots into docs/ui-review/
- `make eval-pilot` / `make eval-full` / `make figures`
