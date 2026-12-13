# VERIX: Claude Code Implementation Plan

**Version:** 1.0
**Source documents:** `VERIX_PRD.md`, `VERIX_TRD.md`, `VERIX_UI_UX_SPEC.md`
**Duration:** 12 weeks, one developer, about 10 to 15 hours a week
**Method:** vertical slices, contract and UI first on mock data, then the real backend, then evaluation. Every slice ends with automated checks and a visual or demo check.

> **Claude Code features referenced here** (CLAUDE.md, plan mode, subagents, hooks, custom slash commands, skills) are described from general knowledge of Claude Code. Check the current Claude Code documentation for exact setup syntax before you rely on any of them.

---

## 0. One-Time Setup

### 0.1 Create the repository and bring in the documents
```
verix/
├── CLAUDE.md                      # rules (Section 1)
├── docs/  (PRD, TRD, UI spec, this plan, DECISIONS.md, ASSUMPTIONS.md)
└── (the rest of the structure is created in Phase 0 from TRD Section 3)
```
Put the four VERIX files into `docs/` first. Claude Code reads them from the repo, so every prompt below can say "read docs/VERIX_TRD.md Section 5".

### 0.2 Prerequisites
Python 3.11+, Node 20+, Docker, Git, a hosted-model API key (kept in `.env`, never committed), and 10 to 20 public or synthetic sample invoices and receipts for early testing.

### 0.3 How to work with Claude Code on this project
| Practice | Why |
|---|---|
| **Start every phase in plan mode.** Ask for a plan, read it, correct it, then let it execute | Prevents large, unreviewed changes |
| **One phase (or slice) per session.** Use `/clear` or a fresh session between phases | Keeps context focused; the docs and CLAUDE.md carry the memory |
| **Cite requirement IDs** in prompts and commits | Traceability to the PRD |
| **Commit after every green slice** on a branch per phase (`phase-2-screens`) | Easy rollback |
| **Review every diff yourself** before merging | You must be able to explain all of it in your viva |
| **Use a screenshot loop for UI work**: build, capture with Playwright, view the image, fix | The UI spec is only met if it is checked visually |
| **Use subagents for independent review** (a reviewer agent that reads the diff against the spec and has not seen the build) | Avoids the builder grading its own work |
| **Never let it invent results.** Numbers come from saved runs | Core integrity rule |

---

## 1. `CLAUDE.md` (copy this into the repo root)

```markdown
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
```

### 1.1 Optional Claude Code configuration
- **Custom slash commands** (`.claude/commands/`): `/verify-slice` (runs `make check`, `make e2e`, summarises), `/ui-review` (runs `make shots`, then reads the images against the UI spec checklist), `/spec-diff` (compares the diff to the cited requirement IDs).
- **Hooks** (`.claude/settings.json`): run formatters on file edits and block edits to `packages/contract/*` generated files except via `make contract`.
- **Reviewer subagent:** a read-only agent whose job is to review a diff against `CLAUDE.md` and the spec, especially the never-invent invariants and contract drift.
- **Skills:** the frontend design skill for visual decisions, the file-handling skills for PDF/image test fixtures.

---

## 2. Phase Overview

| Phase | Weeks | Goal | Gate |
|---|---|---|---|
| **P0 Foundations** | 1 | Repo, tooling, CI, Docker, decisions | `make up` shows the shell and API health; CI green |
| **P1 Contract and design system** | 2 | One contract, tokens, core components, mock API | Contract tests pass; `/design` gallery matches the spec |
| **P2 Mock-first screens** | 3 | All screens click through on labelled sample data | Full demo flow works; visual QA done on each screen |
| **P3 Ingestion** | 4 | Upload, validation, rendering, OCR (real) | Real files processed; positions stored |
| **P4 Extraction and provenance** | 5 | Classification, extraction, bbox alignment, results from the real API | Results screen shows real data with working evidence links |
| **P5 Validators** | 6 | Independent validators and status assignment | Seeded errors caught; invariants tested |
| **P6 Agent and live events** | 7 | LangGraph workflow, SSE, live Processing screen | End-to-end traced run in the UI |
| **P7 Faults, recovery, verification** | 8 | Fault injection, detector, recovery, gate, review decisions | **Week-8 checkpoint:** a blurred invoice is healed and verified in the UI |
| **P8 Baselines and harness** | 9 | Systems A, B, C; metrics; statistics | Pilot comparison with intervals |
| **P9 Learning (optional)** | 10 | Diagnosis classifier, bandit, System D | D vs C on held-out data |
| **P10 Full experiments** | 11 | Final runs and ablations | One command reproduces every figure |
| **P11 Release** | 12 | Reports, polish, deploy, demo, writing | Definition of Done met |

**Cut line (end of Week 8):** if the checkpoint fails, drop P9 and every SHOULD/COULD item; spend Weeks 9 to 11 on evaluating Systems A, B and C.

---

## 3. Phases in Detail

Each phase lists: **Goal**, **Prompts to give Claude Code** (in order), **Acceptance checks** and **Your review** (things only you can judge). Prompts are written to be pasted; replace nothing unless in `<angle brackets>`.

---

### P0: Foundations (Week 1)

**Goal:** a working monorepo with tooling, CI and recorded decisions.

**Do yourself first:** decide dataset(s) (check licences), hosted vs local model, VERIX acronym (or none), demo hosting budget, whether GST is in v1. Record in `docs/DECISIONS.md`.

**Prompt 0.1 (plan mode)**
> Read docs/VERIX_PRD.md, docs/VERIX_TRD.md and docs/VERIX_UI_UX_SPEC.md and CLAUDE.md. Propose a plan to create the monorepo from TRD Section 3: apps/api (FastAPI, pyproject, ruff, mypy, pytest), apps/web (Vite, React, TypeScript, Tailwind, Vitest, Playwright), packages/contract, eval/, docker-compose.yml (api, web, db), Makefile with the commands in CLAUDE.md, pre-commit, and GitHub Actions CI. Do not write code yet. List the files you will create and any decisions I need to make.

**Prompt 0.2**
> Execute the approved plan. Add a FastAPI `/api/v1/health` endpoint and a web page that calls it and shows "API connected" in the app shell skeleton (sidebar and top bar only, no styling yet). Make `make up`, `make check` and CI work.

**Acceptance:** `make up` serves both apps; `make check` passes; CI is green on a push; `docs/DECISIONS.md` filled.
**Your review:** read the generated Dockerfiles and CI file; make sure no secrets are committed (`.env` ignored).

---

### P1: Contract and Design System (Week 2)

**Goal:** the one shared contract, design tokens, and the domain components, all viewable in a gallery.

**Prompt 1.1 (contract)**
> Implement the contract from TRD Sections 4 and 5 as Pydantic v2 models in apps/api/app/schemas/contract.py (enums, DocumentSummary, DocumentResult, Field, Candidate, Validator result, RecoveryHistory, RecoveryAttempt, ProcessingEvent, OverviewMetrics). Add `make contract` that exports OpenAPI to packages/contract/openapi.json and generates TypeScript types with a generator. Add a CI step that fails if the generated files differ from committed. Write pytest tests that validate the example JSON from TRD Section 5 against the models.

**Prompt 1.2 (fixtures)**
> Create realistic fixtures in packages/contract/fixtures/ that validate against the schema: (a) a fully verified invoice, (b) an invoice with a recovered Total (before 2,500.00 and after 25,000.00, INR), a failed attempt on Tax that ends needs_review with two candidates, and an unresolved Customer GSTIN, (c) a receipt, (d) a scanned PDF with a text-layer recovery, (e) the overview metrics, (f) a scripted sequence of processing events. Every fixture sets `is_sample: true`. Add a test that loads all fixtures through the Pydantic models.

**Prompt 1.3 (tokens and primitives)**
> Implement the design tokens from docs/VERIX_UI_UX_SPEC.md Section 3 in apps/web/src/styles/tokens.css and map them into Tailwind. Self-host the three fonts. Build primitives (Button, Input, Select, Tabs, Segmented, Dialog, Popover, Tooltip, Toast, Skeleton, EmptyState) on Radix with the spec's styling: no default shadcn look, focus ring per spec, radii per spec. Add an ESLint rule or test that forbids raw hex colours in components.

**Prompt 1.4 (domain components)**
> Build the domain components from UI spec Section 5: StatusPill, ConfidenceMeter, ValidatorChip, FieldRow, CandidateList, StageStepper, HealingTimeline, BeforeAfter, MetricTile, DocumentRow, DropZone, ReviewCard, ReportCard, SampleBadge. Each takes props typed from the generated contract types. Create a hidden `/design` route that renders every component in every state, in light mode. Add Vitest tests for StatusPill (icon + word for each status), money formatting (₹ with lakh/crore grouping, tabular figures), and bbox-to-pixel maths.

**Prompt 1.5 (mock API)**
> Set up MSW so `VITE_API_MODE=mock` serves all endpoints in TRD Section 7 from the fixtures, including an SSE-like scripted event stream for processing. In mock mode, show the SampleBadge in the top bar. Make `VITE_API_MODE=live` call the real API.

**Acceptance:** `make contract` is stable; `/design` shows all components; tests pass; mock mode works.
**Your review:** open `/design` in a browser and compare it with the UI spec by eye. Run `/ui-review` and read the screenshots yourself. Freeze the contract: any later change needs a version bump and fixture update.

---

### P2: Mock-First Screens (Week 3)

**Goal:** every screen works end to end on labelled sample data. This is also your safety-net demo, but it must never be presented as real results.

Build one screen per prompt, in this order, running the screenshot loop after each.

**Prompt 2.1 (shell and Overview)**
> Build the AppShell (sidebar, top bar, responsive rail and bottom tabs) and the Overview screen from UI spec Sections 4 and 6.1 using mock data. Use the copy table in Section 2 exactly. After building, run `make shots`, view the screenshots at 1440 and 390 widths, and fix anything that fails the Section 13 checklist. Report what you fixed.

**Prompt 2.2 (Upload)**
> Build the Upload screen (UI spec 6.2): drop zone, file list with preview, page count and text-layer note, document type selector, rejected-file errors per the copy table, and Process document that navigates to Processing. Validate type and size client-side using magic-byte checks where possible. Screenshot-review as before.

**Prompt 2.3 (Processing)**
> Build the Processing screen (UI spec 6.3) consuming the scripted event stream: page image on the left with evidence rectangles drawing in as `field_extracted` events arrive, StageStepper on the right, the Recovery stage expanding inline with BeforeAfter when `failure_detected` and `recovery_finished` arrive, and the completion banner. Respect reduced motion. Add a Playwright test that plays the scripted stream and asserts the stage order.

**Prompt 2.4 (Results, the hero screen)**
> Build the Extraction Results screen (UI spec 6.4) and the evidence-linking interaction exactly as specified in Section 7: split layout, field groups, StatusPill per row, hover and select linking with the connector line, region-to-row linking, recovered rows showing the original reading, needs-review inline actions, Not found rows, line items, filters, keyboard navigation, no-bbox fallback. Use a canvas or SVG overlay driven by bbox.ts that stays correct under zoom and resize. Screenshot-review and test keyboard navigation with Playwright.

**Prompt 2.5 (Recovery, Reports, Library, Review)**
> Build the Recovery history ledger (6.5) with the timeline reveal (first open only), failed attempts shown with equal weight, and the unresolved entry; then Reports (6.6) with the detail drawer; Library (6.7); Review queue (6.8) with keyboard shortcuts and attributed decision events (mock: store in memory). Screenshot-review each.

**Prompt 2.6 (QA pass)**
> Use a reviewer subagent that has not seen the build to review the whole web app against docs/VERIX_UI_UX_SPEC.md: copy, status semantics, tokens, accessibility (run axe through Playwright on every screen), responsive behaviour at 1440, 1024, 768 and 390, and empty/loading/error states. Return a list of failures; then fix them.

**Acceptance:** a complete click-through (upload, processing, results, recovery, review, report) works in mock mode with the Sample data marker visible; axe shows no serious violations; `make e2e` passes.
**Your review:** do the click-through yourself. Ask: would a finance reviewer trust this? Does anything look decorative? Remove one accessory.

---

### P3: Ingestion (Week 4)

**Goal:** real files in, positioned text out.

**Prompt 3.1 (plan mode)**
> Plan the backend ingestion per TRD Sections 6, 7 and 9.3 and PRD FR-ING-1 to 3: documents, pages and processing_runs tables with Alembic migrations; POST /documents with magic-byte, size and page-count validation; immutable file storage with SHA-256; text-layer detection; page rendering to images; and OCR engine wrappers (PaddleOCR primary, Tesseract secondary) behind an OCREngine interface returning words, boxes and confidences. Include a FakeProvider-style fake OCR for tests. List risks (install size, performance) and the fixtures needed.

**Prompt 3.2**
> Implement the approved plan with tests using fixtures I will place in apps/api/tests/fixtures (clean PDF, scanned PDF, blurry JPG, a corrupt file, an oversized file, a file with a wrong extension). Add GET /documents, GET /documents/{id}, and GET /documents/{id}/pages/{n}/image. Normalise bounding boxes to 0 to 1.

**Acceptance:** all fixtures behave correctly; invalid files are rejected with the contract's error format; the web Upload screen in live mode uploads and lists real documents.
**Your review:** try a real phone photo; record OCR install notes and memory use in `docs/DECISIONS.md`.

---

### P4: Extraction and Provenance (Week 5)

**Goal:** real structured fields with source regions, shown on the real Results screen.

**Prompt 4.1**
> Implement the LLMProvider interface with the disk cache and a FakeProvider (TRD 9.1), plus one hosted provider using the key in `.env`. Add document classification (TRD 9.2) and structured extraction (TRD 9.4) for invoices and receipts with schema-enforced output, `null` for absent values, and untrusted-document delimiters. Add Indian-format normalisers (₹, lakh/crore, DD/MM/YYYY) with unit tests.

**Prompt 4.2**
> Implement bounding-box alignment (fuzzy match extracted values to OCR words; fall back to page-level and log the alignment rate), store fields and candidates with provenance (TRD Section 6), and expose GET /documents/{id}/result matching the contract exactly. All fields start as `unverified` internally; do not assign `verified` yet.

**Prompt 4.3 (wire the UI)**
> Make the Results screen work in live mode against the real result endpoint. Fields without a verified status must not show as Verified: until validators exist, show a neutral "Not yet checked" state (add it to the UI spec as a temporary state and flag it in docs/ASSUMPTIONS.md).

**Acceptance:** 20 real documents extract with provenance; evidence links land on the right regions; alignment rate is recorded.
**Your review:** spot-check 10 documents by eye. Note extraction quality honestly; do not report accuracy yet.

---

### P5: Validators and Status Assignment (Week 6)

**Goal:** independent checks decide status; the never-invent invariants are enforced and tested.

**Prompt 5.1 (plan mode, then implement)**
> Implement the Verifier interface and the schema, arithmetic, grounding and cross-engine validators (TRD Section 10) with aggregation. The arithmetic validator must return results only and have no write access to values. Add the GSTIN checksum and GST consistency validators as SHOULD items behind a config flag. Write unit tests, and Hypothesis property tests for arithmetic tolerance and normalisation round-trips. Seed errors (change a digit, drop a line item) and prove they are caught.

**Prompt 5.2 (status and invariants)**
> Implement status assignment and the verification gate (TRD Section 12) and `healing/invariants.py` with the six invariants. Write property-based tests that run random sequences of extraction, failure and recovery stubs and assert the invariants hold, including: unresolved means null, verified requires a gate-pass record, candidates are never mutated. Expose statuses through the result endpoint and show them in the live UI.

**Acceptance:** seeded errors are detected; invariants hold under random sequences; the UI shows real statuses.
**Your review:** read `invariants.py` and its tests line by line. This is the core integrity rule; you must be able to explain it.

---

### P6: Agent and Live Events (Week 7)

**Goal:** the pipeline runs as a LangGraph workflow, and the Processing screen is live.

**Prompt 6.1**
> Implement the LangGraph workflow (TRD Section 8) for ingest, classify, parse and OCR, extract, validate, source verify and report, with per-field handling. Persist jobs and job_stages. Emit the events in TRD 5.4 and expose them as Server-Sent Events at GET /documents/{id}/events with heartbeats, plus a polling fallback. Add POST /documents/{id}/process.

**Prompt 6.2**
> Connect the Processing screen to the live event stream with reconnect and backoff and the polling fallback. Run a real document through the UI and show me screenshots at each stage. Add an integration test using the FakeProvider.

**Acceptance:** a real upload shows live stage progress and ends on Results; a dropped connection recovers.
**Your review:** kill the API mid-run and confirm the UI shows the Network lost copy and recovers.

---

### P7: Faults, Recovery and Verification (Week 8) — the checkpoint

**Goal:** the core claim works in the real product.

**Prompt 7.1 (fault injection)**
> Build the seeded fault library in eval/faults (TRD 15.2): blur, motion blur, JPEG compression, downscale, rotation, low contrast, noise, occlusion, rasterised PDF, and a tool-chaos wrapper. Each fault logs `{fault, params, seed}`. Add `/demo/inject-fault` for the live demo (behind the config flag).

**Prompt 7.2 (detector and actions)**
> Implement the signal features (TRD 11.1), the rules-only detector (11.2), and recovery actions R1 to R6 (11.3), each inserting a NEW candidate and never modifying an existing one. Thresholds come from config and are tuned only on the dev split.

**Prompt 7.3 (policy, budgets, gate)**
> Implement RulePolicy, budgets (11.5), the healing loop edges in the graph (8.2) with per-field recovery, the verification gate, recovery_attempts persistence (including failed attempts), and review events. Implement GET /documents/{id}/recovery and the review endpoints. Make the live Recovery and Review screens work.

**Prompt 7.4 (demo)**
> Create the demo scenario: take a sample invoice, apply a blur fault, process it, and show the Processing screen heal the Total, the Results screen mark it Recovered with the original reading visible, and the Recovery ledger showing the attempt. Capture screenshots for each step.

**Checkpoint (decide honestly):**
- [ ] A blurred invoice is detected, diagnosed, recovered and verified in the live UI
- [ ] An unrecoverable case ends as Needs review with both candidates and the failed attempts shown
- [ ] A field absent from the document shows Not found, never a guess
- If not all three: apply the cut line and finish them before anything else.

---

### P8: Baselines and Harness (Week 9)

**Prompt 8.1**
> Implement Systems A and B and the configuration flags (TRD 8.3), with B's attempt budget equal to C's. Build the evaluation runner, dataset manifests and splits (by document, fixed seeds), metrics (PRD 11.2) and statistics (bootstrap intervals, McNemar, Wilcoxon, Holm). Save a run manifest for every run (commit, config hash, model IDs, seeds, dataset hash). Add `make eval-pilot` on 30 clean and 30 faulted documents and `make figures`.

**Acceptance:** A, B, C run on identical cases with intervals. Fix harness bugs on the pilot before spending budget on the full run.
**Your review:** check that the metrics code matches the definitions exactly, especially silent failure rate and verified-recovery precision.

---

### P9: Learning (Week 10, optional)
Only if the checkpoint passed.

> Generate logged recovery episodes on the train split. Train a diagnosis classifier (LightGBM or scikit-learn) and compare it with the rules detector (macro-F1, confusion matrix, calibration). Implement a LinUCB BanditPolicy with action masking and cost penalties, trained offline on the train split, and System D. Evaluate only on held-out documents. If D does not beat C, keep C and report that.

---

### P10: Full Experiments (Week 11)

> Freeze the code and configs and tag a release candidate. Run `make eval-full` for A, B, C (and D if built) on the test split with repetitions, then the ablations: random recovery selection, LLM-judge-only verification, rules vs trained diagnosis. Produce tables and figures with 95% intervals, per-fault-type breakdowns and a risk-coverage curve. Write docs/RESULTS.md using only numbers from the saved run manifests. Mark each hypothesis supported, not supported, or untested. Write the limitations section.

**Your review:** every number in `RESULTS.md` must trace to a manifest. Re-run one table from scratch to prove it reproduces.

---

### P11: Release (Week 12)

**Prompt 11.1 (reports)**
> Implement the JSON and PDF reports (TRD Section 13) using the UI tokens, with evidence thumbnails cropped from cited bounding boxes, the recovery timeline, the unresolved list and the limitations note. Wire Reports and Downloads to live data. Review the PDF as a printed page.

**Prompt 11.2 (polish and deploy)**
> Run the full visual QA checklist (UI spec 13 and 13.1) on every screen in light mode (and dark mode if built). Fix findings. Add the "break it and watch it heal" demo flow, rate limits and a spend cap for the public demo, and a mock-mode build as a fallback that always shows the Sample data marker. Prepare deployment for the chosen host and document it in the README.

**Prompt 11.3 (documentation)**
> Write the README: one-line pitch, a short GIF-ready demo script, architecture diagram from the TRD, five-command setup, results summary quoted from docs/RESULTS.md only, limitations. Draft the 4 to 6 page report from docs/RESULTS.md. Update the presentation to VERIX.

**Acceptance:** Definition of Done in PRD Section 16 fully ticked.

---

## 4. Weekly Rhythm

| Day | Activity |
|---|---|
| Start of week | Re-read the phase's requirement IDs; start a fresh session; plan mode |
| Midweek | Run `/verify-slice`; screenshot review for UI work; reviewer subagent on the diff |
| End of week | Demo to yourself or a friend; update `docs/DECISIONS.md` and `docs/ASSUMPTIONS.md`; log model spend; commit and tag |

## 5. Quality Gates Checklist (every slice)

- [ ] `make check` green; CI green
- [ ] Contract unchanged, or `make contract` run and fixtures updated
- [ ] Never-invent invariants still pass
- [ ] New UI matches the spec; screenshots reviewed; axe clean
- [ ] No raw hex colours in components; copy from the spec table
- [ ] No invented numbers; mock data labelled
- [ ] Requirement IDs cited in commits
- [ ] You can explain every file that changed

## 6. Prompting Patterns That Work

| Situation | Pattern |
|---|---|
| Starting a big change | "Plan only. List files, risks and open questions. Do not write code." |
| Constraining scope | "Implement only <slice>. Do not touch <areas>. Stop and summarise when `make check` passes." |
| UI fidelity | "Match docs/VERIX_UI_UX_SPEC.md Section <n> exactly. After building, capture screenshots and list every deviation from Section 13." |
| Debugging | "Reproduce first with a failing test. Explain the cause before changing code." |
| Review | "Act as a reviewer who has not seen the build. Check this diff against CLAUDE.md rules 1 to 10 and report violations only." |
| Integrity | "List every place a value could be created or changed without passing the verification gate." |

## 7. Contingency Plans

| Situation | Response |
|---|---|
| Behind at Week 8 | Apply the cut line; evaluate A, B, C only |
| PaddleOCR will not run | Use Tesseract as the primary engine; keep cross-engine checks against PDF text |
| Model cost too high | Cache aggressively; run bulk experiments on a smaller model; reduce document counts and say so |
| Contract needs a change late | Version bump, update fixtures, regenerate types, run all tests |
| UI looks generic | Return to the spec: reduce, align, apply tokens; check the evidence link and ledger; remove decoration |
| Recovery shows no gain | Report the null result and analyse which fault types recover |
| Only 8 weeks | Compress P0 to P2 into 2 weeks, skip P9, run a smaller evaluation |

## 8. Definition of Done

The PRD Definition of Done applies. In addition for this plan: every phase has a tagged commit, every UI screen has a reviewed screenshot in `docs/ui-review/`, `docs/RESULTS.md` traces every number to a manifest, and the demo works in both live and (labelled) mock modes.
