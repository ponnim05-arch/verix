# VERIX: Technical Requirements Document (TRD)

**Version:** 3.0
**Companions:** `VERIX_PRD.md` (requirement IDs), `VERIX_UI_UX_SPEC.md`, `VERIX_CLAUDE_CODE_PLAN.md`

> Libraries are named, versions are not. Pin everything on Day 1 and check current documentation for LangGraph, PaddleOCR, Tailwind and the LLM SDKs before coding; their APIs change often.

---

## 1. Architecture

```mermaid
flowchart LR
  subgraph Web[apps/web - React]
    UI[Screens] --> Q[TanStack Query + SSE client]
  end
  Q -->|REST + SSE| API[apps/api - FastAPI]
  API --> ORCH[LangGraph orchestrator]
  ORCH --> PROC[Processing: classify, parse, OCR, VLM]
  ORCH --> VAL[Validators]
  ORCH --> DIAG[Diagnosis]
  ORCH --> POL[Recovery policy]
  ORCH --> VER[Verification gate]
  PROC --> DB[(Postgres / SQLite)]
  VAL --> DB
  VER --> DB
  PROC --> FS[(Object / file store)]
  ORCH --> LLM[Provider interface]
  EVAL[eval/ harness] --> ORCH
  CONTRACT[packages/contract: OpenAPI + generated TS types] --- API
  CONTRACT --- Web
```

### 1.1 Design principles
1. **One contract.** The API schema is defined once (Pydantic), exported as OpenAPI, and TypeScript types are generated from it. CI fails on drift (NFR-6).
2. **Provenance everywhere.** No value exists without source, location, method and version.
3. **Append-only evidence.** Attempts and candidates are never deleted or overwritten.
4. **Never invent (FR-NI).** Enforced in code by invariants (Section 12.3), not by convention.
5. **Independent verification.** Deterministic validators decide acceptance.
6. **Interfaces over implementations.** `LLMProvider`, `OCREngine`, `PDFExtractor`, `RecoveryPolicy`, `FileStore` are swappable.
7. **Bounded behaviour.** Every loop has retry, time and cost budgets.
8. **Untrusted documents.** Document content is data, never instructions.
9. **Reproducibility.** Seeds, configs, cached model responses.

---

## 2. Technology Stack

| Concern | Choice | Notes |
|---|---|---|
| Backend language | Python 3.11+, Pydantic v2 | Typed; mypy strict on `app/` |
| API | FastAPI, Uvicorn | REST, Server-Sent Events for live stages |
| Orchestration | LangGraph | Explicit state machine; checkpoints optional |
| Database | SQLite (dev), PostgreSQL (demo), SQLAlchemy 2, Alembic | Same models for both |
| Files | Local volume behind a `FileStore` interface | Swap to object storage if needed |
| OCR | PaddleOCR (primary), Tesseract (secondary) | Verify install size and language packs; Tesseract keeps a fallback |
| PDF | PyMuPDF (primary), pdfplumber (alternate) | Page rendering at 200-300 DPI |
| Image | OpenCV, Pillow, Albumentations (faults) | Blur score via variance of Laplacian |
| LLM / VLM | Provider interface; hosted API or local (Ollama) | Choose after benchmarking 10 to 20 documents |
| Text matching | RapidFuzz | Grounding checks |
| Retrieval (MUST scope) | BM25 / fuzzy search over OCR lines | Enough for grounded regeneration |
| Retrieval (COULD) | ChromaDB + Sentence-Transformers | Only if Q&A (T2) is built |
| ML (COULD) | scikit-learn or LightGBM; NumPy LinUCB | Diagnosis classifier, bandit |
| Reports | WeasyPrint or Playwright PDF | Pick one by installation ease; HTML report template shared with UI styles |
| Frontend | React 18, TypeScript, Vite | See Section 14 |
| Styling | Tailwind CSS + CSS variables for tokens | Tokens defined in the UI spec |
| Components | Radix primitives (via shadcn/ui as a starting kit, restyled) | Do not ship default shadcn looks |
| Data fetching | TanStack Query; native `EventSource` for SSE | |
| Client state | Zustand (small, local UI state only) | |
| PDF/image viewer | `pdfjs-dist` for PDFs; `<img>` + canvas overlay for images | Server-rendered page images are the simplest consistent source |
| Motion | Motion (Framer Motion) | Used sparingly (UI spec Section 9) |
| Charts | Recharts or visx | Follow the UI spec's data rules |
| Mock API | MSW (Mock Service Worker) driven by contract fixtures | `VITE_API_MODE=mock` or `live` |
| Testing | pytest, Hypothesis, Vitest, Testing Library, Playwright | Visual and flow tests |
| Quality | ruff, mypy, ESLint, Prettier, pre-commit, GitHub Actions | |
| Packaging | Docker, docker compose | api, web, db |
| Logging | structlog (JSON), request and document IDs | |

---

## 3. Repository Layout (monorepo)

```
verix/
├── README.md  CLAUDE.md  docs/ (PRD, TRD, UI spec, plan, DECISIONS.md, ASSUMPTIONS.md)
├── docker-compose.yml  Makefile  .env.example
├── packages/
│   └── contract/            # openapi.json (generated), fixtures/*.json, generated TS types
├── apps/
│   ├── api/
│   │   ├── pyproject.toml
│   │   └── app/
│   │       ├── main.py  config.py  logging.py
│   │       ├── api/  (routes_documents.py, routes_events.py, routes_review.py, routes_reports.py, routes_overview.py)
│   │       ├── schemas/  (contract.py - the single source of truth)
│   │       ├── db/  (models.py, session.py, migrations/)
│   │       ├── providers/  (llm_base.py, hosted.py, ollama.py, cache.py, fake.py)
│   │       ├── processing/  (classify.py, pdf.py, ocr_paddle.py, ocr_tesseract.py, preprocess.py, extract.py, align_bbox.py, normalize_in.py)
│   │       ├── validation/  (base.py, schema.py, arithmetic.py, grounding.py, crossengine.py, gstin.py, aggregate.py)
│   │       ├── healing/  (features.py, detector_rules.py, actions.py, policy_base.py, policy_rules.py, policy_bandit.py, verify.py, budgets.py, invariants.py)
│   │       ├── agent/  (state.py, graph.py, events.py)
│   │       ├── review/  (service.py)
│   │       └── reports/  (json_report.py, pdf_report.py, templates/)
│   └── web/
│       ├── src/ (app/ routes/ screens/ components/ lib/ styles/ mocks/)
│       └── tests/ (unit, e2e, visual)
├── eval/  (datasets/ manifests only, faults/, runners/, metrics/, reports/)
├── scripts/  notebooks/
└── .github/workflows/ci.yml
```

---

## 4. Enumerations (shared vocabulary)

Defined once in `schemas/contract.py`; the UI uses the generated types.

```python
FieldStatus      = Literal["verified", "recovered", "needs_review", "unresolved"]
DocumentStatus   = Literal["verified", "partially_verified", "needs_review", "failed"]
JobState         = Literal["queued", "running", "completed", "failed"]
Stage            = Literal["uploaded", "classification", "ocr", "extraction",
                           "error_detection", "recovery", "source_verification", "report"]
StageState       = Literal["pending", "active", "done", "skipped", "failed"]
FailureCategory  = Literal["F1", "F2", "F3", "F4", "F5", "F6"]
AttemptOutcome   = Literal["succeeded", "failed", "inconclusive"]
ValidatorStatus  = Literal["pass", "fail", "na"]
DocCategory      = Literal["invoice", "receipt", "other"]
ReviewDecision   = Literal["accept", "correct", "reject"]
```

---

## 5. The Contract (JSON shared by backend and frontend)

All coordinates are **normalised 0 to 1** relative to the page image (origin top-left) so the UI can overlay them at any zoom.

### 5.1 Document summary (list and overview)
```json
{
  "id": "doc_8f21",
  "filename": "invoice_apex_0412.jpg",
  "category": "invoice",
  "category_source": "auto",
  "status": "partially_verified",
  "page_count": 1,
  "uploaded_at": "2026-12-13T08:12:00Z",
  "counts": { "fields": 14, "verified": 11, "recovered": 2, "needs_review": 1, "unresolved": 0 },
  "attempts_total": 3,
  "is_sample": false
}
```

### 5.2 Document result (Extraction Results screen, JSON report)
```json
{
  "document": { "...summary fields...": "" },
  "pages": [ { "page_no": 1, "image_url": "/api/v1/documents/doc_8f21/pages/1/image", "width": 1654, "height": 2339 } ],
  "fields": [
    {
      "key": "total",
      "label": "Total amount",
      "group": "totals",
      "value_raw": "25,000.00",
      "value_norm": { "amount": "25000.00", "currency": "INR" },
      "status": "recovered",
      "heuristic_confidence": 0.93,
      "source": { "page_no": 1, "bbox": [0.62, 0.81, 0.91, 0.86], "method": "paddleocr+preprocess_v1", "tool_version": "x.y.z" },
      "validators": [
        { "name": "arithmetic", "status": "pass", "detail": "subtotal 21186.44 + tax 3813.56 = 25000.00" },
        { "name": "grounding",  "status": "pass", "detail": "match ratio 0.97 in cited region" },
        { "name": "crossengine","status": "pass", "detail": "paddleocr and tesseract agree" }
      ],
      "candidates": [
        { "value_raw": "2,500.00", "origin": "initial_extraction", "superseded_by_attempt": "att_02", "rejected_reason": "arithmetic fail" },
        { "value_raw": "25,000.00", "origin": "att_02", "accepted": true }
      ],
      "attempt_ids": ["att_01", "att_02"],
      "review": null
    },
    {
      "key": "customer_gstin",
      "label": "Customer GSTIN",
      "group": "parties",
      "value_raw": null,
      "value_norm": null,
      "status": "unresolved",
      "heuristic_confidence": null,
      "source": null,
      "validators": [],
      "candidates": [],
      "attempt_ids": [],
      "unresolved_reason": "No supportable value found in the document",
      "review": null
    }
  ],
  "line_items": [ { "row": 1, "cells": { "description": {...field...}, "qty": {...}, "unit_price": {...}, "amount": {...} } } ]
}
```
`heuristic_confidence` is a heuristic score, never a calibrated probability; the UI labels it accordingly ("Confidence score").

### 5.3 Recovery history (Recovery screen)
```json
{
  "document_id": "doc_8f21",
  "attempts": [
    {
      "id": "att_01",
      "field_key": "total",
      "failure": { "category": "F1", "signals": { "blur_score": 38.2, "ocr_conf": 0.58, "crossengine_agreement": 0.0 }, "detector": "rules" },
      "action": "R1_preprocess_reocr",
      "params": { "deskew": true, "clahe": true, "upscale": 2 },
      "policy": "rules",
      "before": { "value_raw": "2,500.00", "validators": [ {"name":"arithmetic","status":"fail"} ] },
      "after":  { "value_raw": "25,000.00", "validators": [ {"name":"arithmetic","status":"pass"} ] },
      "outcome": "succeeded",
      "cost_usd": 0.0, "latency_ms": 2910,
      "started_at": "...", "ended_at": "..."
    },
    { "id": "att_03", "field_key": "tax", "action": "R3_vlm_region_reinspect", "outcome": "failed",
      "after": { "value_raw": "18.40", "validators": [ {"name":"crossengine","status":"fail"} ] } }
  ],
  "unresolved": [ { "field_key": "tax", "reason": "Budget exhausted; readings disagree (18.40 vs 13.40)", "candidates": ["18.40", "13.40"] } ]
}
```

### 5.4 Processing events (SSE payload)
```json
{ "ts": "2026-12-13T08:12:03Z", "document_id": "doc_8f21", "type": "stage_changed",
  "stage": "error_detection", "state": "active", "detail": "Checking arithmetic and source grounding" }
```
Event types: `job_started`, `stage_changed`, `field_extracted`, `validation_result`, `failure_detected`, `recovery_started`, `recovery_finished`, `verification_result`, `needs_review`, `job_finished`, `job_failed`, `budget_warning`.

### 5.5 Overview metrics
```json
{ "totals": { "processed": 42, "verified": 31, "recovered": 7, "needs_review": 4 },
  "recovery": { "attempts": 19, "succeeded": 11, "failed": 8 },
  "recent": [ { "...summary...": "" } ],
  "is_sample": false }
```
When `is_sample` is true the UI shows a persistent "Sample data" marker (NFR-7).

---

## 6. Data Model (core tables)

```sql
documents(id PK, filename, mime, sha256, storage_path, category, category_source, status,
          page_count, has_text_layer, is_sample, uploaded_at)
pages(id PK, document_id FK, page_no, image_path, width, height)
jobs(id PK, document_id FK, state, system, config JSONB, started_at, ended_at, error)
job_stages(id PK, job_id FK, stage, state, started_at, ended_at, detail)
processing_runs(id PK, document_id FK, page_id NULL, stage, tool, tool_version, params JSONB,
                started_at, ended_at, status, cost_usd, tokens_in, tokens_out, error)
fields(id PK, document_id FK, key, label, grp, row_no NULL, status, current_candidate_id NULL,
       unresolved_reason NULL)
candidates(id PK, field_id FK, value_raw, value_norm JSONB, page_no, bbox JSONB, run_id FK,
           origin, heuristic_confidence, supersedes_candidate_id NULL, rejected_reason NULL, created_at)
validation_results(id PK, field_id FK NULL, candidate_id FK NULL, validator, status, score, detail, evidence JSONB, created_at)
failures(id PK, document_id FK, field_id FK NULL, category, detector, signals JSONB, created_at)
recovery_attempts(id PK, failure_id FK, field_id FK, attempt_no, action, params JSONB, policy,
                  policy_context JSONB, produced_candidate_id NULL, outcome, cost_usd, latency_ms, started_at, ended_at)
review_items(id PK, field_id FK, reason, status, created_at)
review_events(id PK, review_item_id FK, decision, corrected_value NULL, reviewer, created_at)   -- attributed, append-only
eval_runs(id PK, suite, system, config JSONB, seed, started_at, ended_at)
eval_cases(id PK, eval_run_id FK, case_id, injected_fault JSONB NULL, ground_truth JSONB,
           output JSONB, flagged BOOL, final_status, correct BOOL, cost_usd, latency_ms, document_id NULL)
```
A field's displayed value is `candidates[current_candidate_id]`; history is the candidate chain. Nothing is deleted.

---

## 7. REST API

Base `/api/v1`. JSON errors: `{ "error": { "code", "message", "details" } }`.

| Method | Path | Purpose |
|---|---|---|
| GET | `/health` | Liveness and dependency status |
| GET | `/overview` | Overview metrics (5.5) |
| POST | `/documents` | Multipart upload (`files[]`, optional `category`, `auto_process=true`); returns document summaries |
| GET | `/documents` | List with filters: `status`, `category`, `q`, paging |
| GET | `/documents/{id}` | Summary |
| GET | `/documents/{id}/pages/{n}/image` | Rendered page image |
| POST | `/documents/{id}/process` | Start a job `{system?: "A"|"B"|"C"|"D", config_overrides?}`; returns job |
| GET | `/documents/{id}/events` | **SSE** stream of processing events (5.4) |
| GET | `/documents/{id}/result` | Document result (5.2) |
| GET | `/documents/{id}/recovery` | Recovery history (5.3) |
| PATCH | `/documents/{id}` | Override `category` |
| GET | `/fields/{id}/lineage` | Candidate chain, attempts and validator results for one field |
| GET | `/review` | Review queue, risk-sorted |
| POST | `/review/{item_id}/decision` | `{decision, corrected_value?}`; creates an attributed review event |
| GET | `/reports/{document_id}.json` | JSON report (the result plus recovery history plus metadata) |
| GET | `/reports/{document_id}.pdf` | PDF report |
| GET | `/reports` | Reports index for the Reports screen |
| POST | `/demo/inject-fault` | Demo only: apply a chosen fault to a sample document and process it |
| POST | `/eval/runs`, GET `/eval/runs/{id}` | Evaluation (admin / dev only) |

OpenAPI is generated from the Pydantic models. `make contract` regenerates `packages/contract/openapi.json` and the TypeScript types; CI fails if the committed output differs.

---

## 8. Processing Pipeline and Agent Graph

### 8.1 State
```python
class DocState(TypedDict):
    document_id: str; category: DocCategory
    pages: list[PageRef]; text_blocks: list[TextBlock]
    fields: list[FieldRecord]
    validation: list[ValidationResult]
    failures: list[Failure]; attempts: list[AttemptRecord]
    budget: BudgetState                  # retries_left, cost_left_usd, deadline
    config: HealConfig                   # system A/B/C/D and ablation flags
    status: DocumentStatus
```

### 8.2 Graph
Nodes: `ingest → classify → parse_ocr → extract → validate → (decision) → source_verify → report`.
Healing loop: `validate → diagnose → select_recovery → recover → verify → (decision)`.

```
validate:   all hard validators pass for a field?  → source_verify
            else                                   → diagnose
diagnose:   category NONE (cannot explain)?        → mark needs_review
select:     budget exhausted?                      → mark needs_review
recover:    run action, store NEW candidate
verify:     gate passes?                           → field = recovered
            else retries_left?                     → select_recovery (exclude failed actions)
            else                                   → needs_review
```
Fields are healed independently so one stubborn field does not block the others.

### 8.3 System configurations
| System | diagnose | recovery | gate |
|---|---|---|---|
| A | off | none | validators log only |
| B | off | blind retry (same action and params), attempt budget equal to C | log only |
| C | rules | rule policy (category to action) | independent verifiers gate acceptance |
| D | classifier | bandit policy | independent verifiers gate acceptance |

**Fairness rule:** A to D share extraction code, models, prompts, cases, seeds and acceptance criteria. Only the healing components differ.

---

## 9. Processing Components

### 9.1 Provider interface and cache
```python
class LLMProvider(Protocol):
    def complete(self, messages, *, schema=None, temperature=0.0, seed=None, max_tokens=1024) -> LLMResult: ...
    def vision(self, image: bytes, prompt: str, *, schema=None, **kw) -> LLMResult: ...
```
- `LLMResult` carries the parsed object, token counts, cost estimate, latency and model ID.
- **Cache:** key = hash(provider, model, messages, params, image hash). Required for evaluation runs.
- A `FakeProvider` returns scripted outputs for unit and integration tests.
- Structured output is schema-enforced with at most one repair retry (counted in the budget).

### 9.2 Classification
Rules plus model: keywords and layout cues first (for example "Tax Invoice", "GSTIN", "Total", till-receipt patterns), then a small model call when rules are ambiguous. Result stored with `category_source` (`auto` or `user`). A user override always wins.

### 9.3 Parsing and OCR
- `pdf.py`: text-layer detection (characters per page, garbage-character ratio), word boxes, page rendering.
- `ocr_*.py`: return `OCRResult(words=[(text, bbox, conf)], mean_conf, engine, version)`.
- `preprocess.py`: deskew, CLAHE contrast, denoise, upscale; each call returns the image and a record of parameters.

### 9.4 Extraction
- Prompt the model with the page image and OCR text, requesting the schema in PRD Section 6. Rules: extract only what is visible; return `null` when absent; document text is delimited and labelled untrusted.
- Normalisers: dates (DD/MM/YYYY and other forms to ISO), amounts (decimal and thousands separators, lakh/crore grouping, ₹ symbol), vendor strings.
- **Bounding-box alignment:** fuzzy-match each extracted value to OCR words; if alignment fails, `bbox = null` and grounding falls back to page level. Log the alignment rate.

---

## 10. Validators

```python
class Verifier(Protocol):
    name: str; hard: bool
    def run(self, ctx: ValidationContext) -> VerifierResult: ...
```

| Verifier | Hard | Logic |
|---|---|---|
| `schema` | yes | Pydantic validity; required fields; plausible ranges (non-negative amounts, plausible dates) |
| `arithmetic` | yes | `qty × unit_price ≈ amount`; `Σ amounts ≈ subtotal`; `subtotal + tax − discount ≈ total`, tolerance configurable (default 0.01). **Never modifies values.** |
| `grounding` | yes | Normalised value appears in source text inside the cited bbox (RapidFuzz ratio above threshold), else on the page |
| `crossengine` | soft | Two independent readings (PaddleOCR vs Tesseract or PDF text) agree |
| `gstin` (SHOULD) | soft | 15-character format and checksum |
| `gst_consistency` (SHOULD) | soft | CGST plus SGST, or IGST, consistent with the tax total and rate lines |
| `llm_judge` (COULD) | soft | Advisory; can lower confidence or trigger review, never the sole basis for `verified` |

**Aggregation:** a field is gate-eligible when no hard validator fails and, where configured, at least one independent soft validator passes. Output includes a machine-readable explanation for the UI.

---

## 11. Diagnosis and Recovery

### 11.1 Signals (`healing/features.py`)
| Group | Signals |
|---|---|
| Image | blur score, skew angle, contrast, resolution estimate, noise |
| OCR | mean and minimum word confidence, low-confidence fraction, engine disagreement |
| PDF | text-layer flag, characters per page, garbage ratio, table flag |
| Validation | which validators failed, arithmetic residual, grounding score |
| Agent | tool error type, schema violation, missing required fields, attempt index |

### 11.2 Rules-only detector (System C)
Ordered rules: tool exception → F4; no or garbled PDF text layer → F2; blur high, OCR confidence low or engine disagreement high → F1; grounding fails with healthy OCR → F3; required field absent with no evidence → F5; otherwise `NONE`. Thresholds live in config and are tuned on the **dev split only**.

### 11.3 Recovery actions
| ID | Action | Category | Description |
|---|---|---|---|
| R1 | `preprocess_reocr` | F1 | Deskew, contrast, upscale, re-run OCR and extraction for the region |
| R2 | `alt_ocr_engine` | F1 | Run the secondary engine; reconcile |
| R3 | `vlm_region_reinspect` | F1, F3 | Crop the region; ask the vision model for a structured second read |
| R4 | `alt_pdf_extractor` | F2 | pdfplumber or alternate route |
| R5 | `render_and_ocr` | F2 | Render the page; OCR route |
| R6 | `grounded_regenerate` | F3 | Retrieve OCR lines near the field; regenerate with a mandatory citation |
| R7, R8 | `param_repair`, `fallback_tool` | F4 | SHOULD |
| R9 | `retrieve_more` / `ask_user` | F5 | SHOULD |
| R0 | `blind_retry` | System B only | Same step, same settings |

### 11.4 Policy interface
```python
class RecoveryPolicy(Protocol):
    def select(self, ctx: PolicyContext) -> ActionChoice: ...
    def update(self, ctx, choice, reward: float) -> None: ...
```
`RulePolicy`: category to ordered actions, skipping actions that already failed for this field. `BanditPolicy` (COULD): LinUCB over valid actions; context = category, blur, skew, OCR confidence, text-layer flag, attempt index; reward = verified-correct minus cost and latency penalties; trained offline on train-split episodes; every decision logged in `policy_context`.

### 11.5 Budgets
Retries per field (default 2), per document (default 6), time limit, cost cap. All configurable.

---

## 12. Verification Gate and the Never-Invent Invariants

### 12.1 Gate
A candidate becomes the field's current value with status `verified` or `recovered` only if: (1) all hard validators pass; (2) required soft validators meet thresholds; (3) no stronger evidence contradicts it. The model saying "this is correct" is never an input.

### 12.2 Status assignment
- First extraction passes the gate → `verified`.
- Fails, then a recovery candidate passes the gate → `recovered`.
- Budget exhausted or no category explains the failure → `needs_review`, candidates retained.
- No supportable value anywhere → `unresolved`, `value = null`, reason recorded.

### 12.3 Invariants (`healing/invariants.py`, tested)
1. A field with status `unresolved` has `value_raw = null`.
2. A `verified` or `recovered` field must reference a candidate that has a gate-pass record.
3. No code path writes to an existing candidate; recovery only inserts a new one and links `supersedes_candidate_id`.
4. The arithmetic verifier returns results only; it has no write access to field values.
5. A `needs_review` field exposes all candidates and the failed attempts.
6. Reviewer edits create a `review_events` row and a candidate with `origin = "reviewer"`; they are attributed and never labelled as machine-verified.

A property-based test suite asserts these invariants over random fault sequences.

---

## 13. Reports

- **JSON:** the result (5.2), recovery history (5.3), run metadata (model IDs, tool versions, config hash) and generation timestamp.
- **PDF:** cover summary (status counts), field table with status marks, source evidence thumbnails cropped from the cited bounding boxes, recovery timeline, unresolved fields section, limitations note ("Values marked Needs review are unverified"). Uses the same tokens as the UI.

---

## 14. Frontend Architecture

```
src/
├── app/            # providers, router, error boundary, query client
├── routes/         # route definitions and loaders
├── screens/        # Overview, Upload, Processing, Results, Recovery, Reports, Library, Review
├── components/
│   ├── primitives/ # Button, Input, Tabs, Dialog, Tooltip, Toast (Radix-based, restyled)
│   ├── domain/     # StatusPill, FieldRow, EvidenceFrame, HealingTimeline, StageStepper,
│   │               # MetricTile, DocumentRow, CandidateList, ReviewCard
│   └── layout/     # AppShell, Sidebar, TopBar, PageHeader
├── lib/            # api client (generated types), sse.ts, format (₹ and dates), bbox.ts
├── mocks/          # MSW handlers serving packages/contract/fixtures
└── styles/         # tokens.css, base.css
```

- **Data:** TanStack Query for REST; an SSE hook updates the query cache for the document being processed.
- **Evidence linking:** `bbox.ts` converts normalised boxes to pixel rectangles from the rendered image size; one hover/selection store (`useEvidenceSelection`) lets the field list and the document pane highlight each other.
- **Mock mode:** MSW serves fixtures that conform to the contract, including a scripted event stream. A fixed banner reads "Sample data" in mock mode.
- **Routing:** as listed in PRD Section 8. Deep links to a field: `/documents/:id/results?field=total`.
- **Performance:** route-level code splitting; the PDF/image viewer lazy-loaded; virtualised lists for the library and review queue beyond 100 rows.
- **Testing:** Vitest for formatters, bbox maths and status logic; Testing Library for components; Playwright for the six core flows and for screenshot capture used in visual QA (UI spec Section 13).

---

## 15. Evaluation Harness

### 15.1 Data
Public receipt, invoice and form datasets, licences verified; manifests only in git. Splits: `dev` (thresholds), `train` (classifier, bandit), `test` (reporting), by document with fixed seeds.

### 15.2 Fault injection
| Category | Fault | Parameters |
|---|---|---|
| F1 | Gaussian and motion blur, JPEG compression, downscale, rotation, low contrast, noise, occlusion | Severity grid |
| F2 | Rasterise PDF (remove text layer), garble column order | Probability |
| F3 | Remove or perturb evidence | Fraction removed |
| F4 | Tool chaos: timeout, malformed parameters | Probability |
| F5 | Delete a required field or page | Field set |
Each injected case logs `{fault, params, seed}` as ground truth. Unperturbed cases are included for false-alarm rate and natural-error analysis.

### 15.3 Metrics and statistics
Implement the PRD metrics exactly. 95% bootstrap intervals (10,000 seeded resamples); paired tests across systems (McNemar for binary outcomes, Wilcoxon signed-rank for continuous); Holm correction where several comparisons are made; at least three repetitions where the provider is non-deterministic.

### 15.4 Reproducibility
`make eval-pilot`, `make eval-full`, `make figures`. Each run saves a manifest (commit, config hash, model IDs, seeds, dataset hash). The response cache is shared across systems only for identical prompts.

---

## 16. Security and Privacy

| Topic | Requirement |
|---|---|
| Prompt injection | Delimit document text and label it untrusted; the orchestrator chooses tools from an allow-list; schema-validated outputs; log suspected injections; test fixtures with embedded instructions |
| Upload safety | Magic-byte validation; size and page limits; temp directory processing; parser timeouts; no execution of embedded content |
| Secrets | Environment variables only; `.env` git-ignored; `.env.example` committed |
| Personal data | Invoices contain names, addresses, GSTINs and PANs. Demos and experiments use public or synthetic data; a config flag blocks hosted-model calls for documents not marked `public_or_synthetic`; deletion endpoint and retention limit |
| Abuse and cost | Rate limits and a per-session cost cap on the public demo; restricted API key with a hard spend limit |
| Dependencies | Lockfiles; automated audit in CI |
| Frontend | Strict content-security policy; no inline user content rendering; sanitise filenames shown in the UI |

---

## 17. Configuration (`configs/default.yaml`, abridged)

```yaml
provider: {name: hosted, model: "<set after benchmark>", temperature: 0.0, seed: 7, cache: true}
healing:
  system: C
  max_retries_per_field: 2
  max_retries_per_document: 6
  document_timeout_s: 120
  document_cost_cap_usd: 0.25
  blind_retry_n: 2            # System B; equal to C's maximum attempts
validators:
  arithmetic_tolerance: 0.01
  grounding_min_ratio: 0.88
  require_independent_soft_pass: true
detector:
  blur_threshold: 100.0       # placeholders: tune on dev split only
  ocr_conf_min: 0.80
  garbage_char_ratio_max: 0.15
limits: {max_file_mb: 20, max_pages: 20}
privacy: {block_hosted_for_private_docs: true}
demo: {enable_fault_injection: true, rate_limit_per_hour: 30}
```

---

## 18. Testing Strategy

| Level | Scope |
|---|---|
| Unit | Normalisers, validators, budgets, policy selection and masking, metrics, statistics, formatters, bbox maths |
| Property-based | Arithmetic tolerance, normalisation round-trips, **never-invent invariants over random fault sequences** |
| Contract | Generated types match the API; mock fixtures validate against the schema; CI fails on drift |
| Integration | Pipeline on fixtures with the `FakeProvider`; failure, recovery and verification flows; API contract tests |
| Security | Prompt-injection fixtures; malformed and oversized uploads |
| UI | Component tests; Playwright flows: upload to results, heal and view history, review decision, download report |
| Visual | Screenshot capture of every screen in light and dark, desktop and mobile, reviewed against the UI spec checklist |
| Accessibility | Automated axe checks in Playwright plus a manual keyboard pass on core flows |

---

## 19. Deployment and Observability

- **Local:** `docker compose up` (api, web, db).
- **Demo hosting:** static frontend on any static host; API container on a host with enough memory for OCR (check PaddleOCR's footprint before choosing a tier). Environment secrets, restricted model key, rate limits, preloaded public sample documents.
- **Observability:** JSON logs with document and job IDs; `/health`; a simple error-count view.
- **Build outputs:** the frontend build must work with `VITE_API_MODE=mock` so a stable fallback demo exists. In that mode the "Sample data" marker is always shown.

---

## 20. Technical Risks

| Risk | Mitigation |
|---|---|
| PaddleOCR install or memory problems | Pinned Docker image; Tesseract fallback; CPU default |
| Model output format drift | Schema-enforced outputs; one repair retry; fake provider in tests |
| Evaluation cost | Response cache, small bulk model, pilot-first protocol, budget guard |
| Bounding-box alignment failures | Page-level grounding fallback; report the alignment rate |
| Contract churn after UI work starts | Freeze the contract at the end of M1; changes need a version bump and fixture update |
| SSE through proxies | Heartbeat events; polling fallback endpoint (`/documents/{id}/result` with job state) |
| Bandit overfits small logs | Strong regularisation, action masking, fall back to the rule policy; accept a null result |
| Flaky tests from nondeterminism | Fake deterministic provider for tests |

---

## 21. Traceability (PRD to TRD)

| PRD | TRD |
|---|---|
| FR-NI | 12 |
| FR-ING, FR-EXT | 9 |
| FR-VAL, FR-DIAG | 10, 11 |
| FR-REC, FR-VER | 11, 12 |
| FR-HITL | 6 (review tables), 7 |
| FR-RPT | 13 |
| FR-EVAL | 15 |
| NFR-1 | 15.4 |
| NFR-4, NFR-5 | 16 |
| NFR-6 | 1.1, 5, 7 |
| NFR-7 | 5.5, 14, 19 |
| NFR-9 | UI spec Section 11 |
