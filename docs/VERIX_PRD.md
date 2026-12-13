# VERIX: Product Requirements Document (PRD)

**Version:** 3.1 (supersedes the HEAL-MA, VERA and earlier VERIX documents)
**Companions:** `VERIX_TRD.md` (technical design and API contract), `VERIX_UI_UX_SPEC.md` (design system and screens), `VERIX_CLAUDE_CODE_PLAN.md` (build plan)
**Project type:** Final-year AI/ML project: research prototype with a deployed, professional-grade web app

> **Reading guide.** Requirements have IDs (`FR-`, `NFR-`) and a priority: **MUST** (needed for the core claim), **SHOULD** (planned, cut first when behind), **COULD** (only if everything else is done). Commits, tests and prompts should cite IDs.

---

## 1. Summary

**VERIX** is a self-healing document-intelligence application for invoices and receipts. It reads PDFs and images, extracts structured fields, and checks every value with independent validators. When a value looks wrong, it diagnoses the cause, applies a recovery matched to that cause, and verifies the result before showing it. Every value is linked to the exact place in the document it came from. Anything VERIX cannot verify is shown as uncertain and sent to a human; it is never invented and never silently replaced.

**One-line pitch:** *Document AI that shows its evidence, repairs its own mistakes, and tells you honestly what it could not verify.*

**What VERIX is not:** another OCR or invoice-extraction demo. Extraction is the starting point. The contribution is the **self-healing, source-aware recovery workflow**: detect, diagnose, recover, verify, with a full audit trail including failed attempts.

> **Name note.** "VERIX" is the project name. The acronym expansion is undecided; do not print one in the product until you pick it (one possible reading is "Verified Extraction with Intelligent Recovery").

### 1.1 Changes from the previous version (VERA)

| Area | Previous | Now |
|---|---|---|
| Name | HEAL-MA, then VERA | **VERIX** |
| Product shape | Backend-heavy research prototype | Research core **plus a six-screen professional web application** |
| Build order | Backend first | **Contract and UI first**, backed by mock data, then wire the real backend |
| Core rule | Verification gate | Verification gate **plus the explicit "never invent, never silently replace" invariant** (FR-NI) |
| Vector store / graph | MUST / SHOULD | **COULD**. VERIX's screens are extraction-centred; provenance is stored relationally. Graph-augmented retrieval stays an optional extension |
| Locale | Generic | **India-aware**: ₹ and lakh/crore formatting, GSTIN checks, GST arithmetic (SHOULD) |
| Design | Basic dashboard list | Full UI/UX specification built around one signature interaction: evidence linking |

---

## 2. Problem and Users

### 2.1 Problem
Multimodal pipelines (OCR, vision-language models, LLMs) fail quietly. A blurred digit becomes a wrong total; a flattened table breaks line items; a model fills a missing field with a plausible guess. Typical systems pass the error downstream or retry blindly with the same settings. In finance documents, one silent error becomes a wrong payment.

### 2.2 Real scenario (illustrative)
An accounts team receives hundreds of supplier invoices a month as phone photos and scanned PDFs. A slightly blurred invoice shows a total of ₹25,000 but is read as ₹2,500. The line items and GST do not add up to that figure. VERIX detects the arithmetic mismatch and low OCR confidence, enhances the image and re-reads the region, confirms the corrected total against the source and the arithmetic, and presents it with its source location and recovery history. If the region cannot be verified, the field is marked *needs review* with both candidate readings and the highlighted source region.

### 2.3 Personas

| ID | Persona | Need |
|---|---|---|
| P1 | **Accounts clerk** (small business) | Fast extraction and a clear list of what to double-check |
| P2 | **Auditor / finance reviewer** | Evidence for every number and the full history of how it was obtained |
| P3 | **Evaluator / recruiter** (demo viewer) | Understand the idea in two minutes and watch a failure being healed live |
| P4 | **Researcher** (the student) | Run controlled experiments comparing configurations and export results |

---

## 3. Product Principles

1. **Never invent, never silently replace (FR-NI).** A missing or unverifiable value is shown as such. Recovery may add candidate values with evidence; it may not overwrite the original or fabricate.
2. **Evidence first.** Every value shows where it came from (page and region), how it was obtained, and what checked it.
3. **Independent verification.** Deterministic checks (arithmetic, grounding, schema, cross-engine agreement) decide acceptance. An LLM opinion is advisory.
4. **Bounded recovery.** Every recovery loop has retry, time and cost limits.
5. **Honest claims.** No numbers in the UI, README or report unless they come from a recorded run. Any mock or sample data is visibly labelled.
6. **Calm, precise interface.** The product should feel like a trustworthy finance tool: restrained, legible, no decoration that does not carry information.

---

## 4. Goals and Non-Goals

### 4.1 Goals
- **G1.** Extract invoice and receipt data with full provenance.
- **G2.** Detect likely failures using independent checks.
- **G3.** Recover with failure-specific actions and verify before accepting.
- **G4.** Show the whole process in a professional web interface (six screens plus a review queue).
- **G5.** Demonstrate with controlled experiments whether verified, targeted recovery beats a baseline agent and a blind-retry agent, at acceptable cost and latency.
- **G6.** Ship recruiter-visible assets: live demo, public repository, benchmark scripts, short report.

### 4.2 Non-goals
- Guaranteed correctness or full autonomy (uncertain cases go to humans).
- Handwriting, video, real-time audio.
- Training a foundation model.
- Multi-tenant security, billing or compliance certification.
- Claiming novelty before a literature comparison is done.
- Copying any reference product's design (see UI spec Section 14).

---

## 5. Research Questions and Hypotheses

Written before experiments; reported even when rejected.

| ID | Hypothesis | Priority |
|---|---|---|
| H1 | VERIX lowers the **silent failure rate** (wrong output returned without a flag) compared with a baseline and a blind-retry agent | MUST |
| H2 | **Targeted** recovery resolves more failures per unit cost than **blind** retry | MUST |
| H3 | **Independent verifiers** produce fewer false "verified" outcomes than an LLM-judge-only verifier | SHOULD |
| H4 | A **learned** diagnosis and recovery policy matches or beats the rule-based one on held-out documents | COULD |

---

## 6. Scope

| Area | MUST | SHOULD | COULD |
|---|---|---|---|
| Inputs | PDF, JPG, JPEG, PNG (digital and scanned, up to 20 pages) | Batch upload; phone-photo auto-rotation | Tamil / Hindi documents |
| Classification | Invoice vs receipt (automatic, with manual override) | Utility bill, purchase order | Other classes |
| Extraction | Vendor, invoice/receipt number, date, currency, subtotal, tax, discount, total, line items | Customer name and address; GSTIN; GST split (CGST / SGST / IGST) | Payment terms, bank details |
| Provenance | Page + bounding box + method + version + timestamp for every value | Alternative candidate values per field | - |
| Validators | Schema, arithmetic, grounding, cross-engine agreement | GSTIN checksum, GST consistency, date plausibility | LLM judge (advisory) |
| Failure types | F1 image/OCR quality, F2 PDF extraction, F3 unsupported answer | F4 tool failure, F5 missing context | F6 cross-document conflict |
| Recovery | Rule-based, targeted, bounded | Learned policy (contextual bandit) | Dynamic model selection |
| Human review | Review queue with accept / correct / reject | Reviewer decisions logged as labelled data | - |
| UI | Six screens + review queue, mock-first | Dark mode, command palette | Multi-user roles |
| Reports | JSON and PDF download | CSV export | - |
| Evaluation | Systems A, B, C; fault injection; metrics with CIs | System D, ablations | Public benchmark repository |
| Retrieval | Lightweight retrieval over OCR text for grounded regeneration | Q&A over documents | ChromaDB, graph-augmented retrieval, Neo4j |

> **Cut line (end of Week 8):** if the core milestones are not complete, drop every SHOULD and COULD item except evaluation.

---

## 7. Functional Requirements

### 7.1 Never-invent invariant (FR-NI)
- **FR-NI-1 (MUST):** A field whose value cannot be verified is stored with status `needs_review` or `unresolved`. Its display must carry that status.
- **FR-NI-2 (MUST):** A missing value stays `null`. No component may fill it with a default or a model guess.
- **FR-NI-3 (MUST):** Recovery output is stored as a new candidate with its own provenance. The original is never overwritten; supersession is recorded.
- **FR-NI-4 (MUST):** The arithmetic verifier never changes values to force a pass.
- **FR-NI-5 (MUST):** A field can reach `verified` or `recovered` only through the verification gate (TRD Section 12).

### 7.2 Ingestion (FR-ING)
- **FR-ING-1 (MUST):** Accept PDF, JPG, JPEG, PNG. Validate type by content (magic bytes), size (default 20 MB) and page count (default 20).
- **FR-ING-2 (MUST):** Detect whether a PDF has an extractable text layer.
- **FR-ING-3 (MUST):** Keep originals immutable; hash every file.
- **FR-ING-4 (SHOULD):** Batch upload.

### 7.3 Classification and extraction (FR-EXT)
- **FR-EXT-1 (MUST):** Classify each document (invoice or receipt) and let the user override.
- **FR-EXT-2 (MUST):** Extract text with positions via PDF parsing and OCR.
- **FR-EXT-3 (MUST):** Produce the structured fields listed in Section 6.
- **FR-EXT-4 (MUST):** Attach provenance to every value (document, page, bounding box if available, method, tool version, timestamp).
- **FR-EXT-5 (SHOULD):** Normalise Indian formats: ₹ amounts, lakh/crore grouping, DD/MM/YYYY dates.

### 7.4 Validation and diagnosis (FR-VAL, FR-DIAG)
- **FR-VAL-1 (MUST):** Run schema, arithmetic, grounding and cross-engine validators on every extraction; each returns pass, fail or not-applicable with evidence.
- **FR-VAL-2 (SHOULD):** GSTIN checksum and GST consistency validators.
- **FR-VAL-3 (COULD):** LLM judge as an advisory signal; never sufficient for `verified`.
- **FR-DIAG-1 (MUST):** Map validator failures and signals (blur, OCR confidence, text-layer flag, grounding score) to a failure category.
- **FR-DIAG-2 (COULD):** Trained diagnosis classifier compared against the rules.

### 7.5 Recovery and verification (FR-REC, FR-VER)
- **FR-REC-1 (MUST):** Select a recovery action by failure category (TRD Section 11).
- **FR-REC-2 (MUST):** Enforce retry, timeout and cost limits (configurable).
- **FR-REC-3 (MUST):** Persist every attempt, including failed ones, with before/after values, signals, validator results, cost and latency.
- **FR-REC-4 (COULD):** Learned policy (contextual bandit) over valid actions.
- **FR-VER-1 (MUST):** Re-run the validators on recovered values; recovery succeeds only if they pass.
- **FR-VER-2 (MUST):** When the budget is exhausted without verification, mark the field `needs_review` and stop.

### 7.6 Human review (FR-HITL)
- **FR-HITL-1 (MUST):** Review queue listing uncertain and unresolved fields with evidence, candidates and failed attempts.
- **FR-HITL-2 (MUST):** Accept, correct or reject, with the reviewer's change recorded as a separate, attributed event.
- **FR-HITL-3 (SHOULD):** Reviewer decisions saved as labelled data for evaluation.

### 7.7 Reports (FR-RPT)
- **FR-RPT-1 (MUST):** Download a JSON report (the contract in TRD Section 5).
- **FR-RPT-2 (MUST):** Download a PDF report: summary, fields with status, source evidence thumbnails, processing history, unresolved fields.
- **FR-RPT-3 (SHOULD):** CSV export of fields and line items.

### 7.8 Evaluation harness (FR-EVAL)
- **FR-EVAL-1 (MUST):** Run Systems A, B, C on identical cases, seeds and acceptance criteria.
- **FR-EVAL-2 (MUST):** Seeded, parameterised fault injection with labelled ground truth.
- **FR-EVAL-3 (MUST):** Metrics in Section 11 with bootstrap confidence intervals.
- **FR-EVAL-4 (MUST):** One command reproduces every reported table and figure.
- **FR-EVAL-5 (SHOULD):** System D and ablations.

---

## 8. Screens and User Stories

Full layouts, tokens and interactions are in `VERIX_UI_UX_SPEC.md`.

| # | Screen | Route | Purpose |
|---|---|---|---|
| 1 | **Overview** (Home / Dashboard) | `/` | Orientation: totals processed, verified, needs review; recent documents; upload action |
| 2 | **Upload** | `/upload` | Drag-and-drop, category (auto or manual), format guidance, process action |
| 3 | **AI Processing** | `/documents/:id/processing` | Live stages: uploaded, classification, OCR, extraction, error detection, recovery, source verification |
| 4 | **Extraction Results** | `/documents/:id/results` | Split view: document with source highlighting, fields with status |
| 5 | **Self-Healing and Recovery History** | `/documents/:id/recovery` | Timeline of detection, diagnosis, recovery, re-extraction, verification; failed attempts and unresolved fields |
| 6 | **Reports and Downloads** | `/reports` | JSON/PDF reports, evidence, history, unresolved fields |
| + | **Document Library** | `/documents` | All documents with status filters |
| + | **Review Queue** | `/review` | Human-in-the-loop decisions |

### User stories and acceptance

| ID | Story | Acceptance |
|---|---|---|
| US-1 | As a clerk, I upload a blurry invoice. | A verified or *needs review* status appears for each field, with the source region highlighted on the page |
| US-2 | As a clerk, I upload a scanned PDF with no text layer. | VERIX detects it (F2), renders pages, applies OCR, and logs the recovery |
| US-3 | As an auditor, I click any value. | I see page, region, method, every attempt (including failed ones) and validator results |
| US-4 | As a clerk, my line items do not sum to the total. | VERIX flags it, tries targeted recovery, and either verifies the result or marks it for review; it never edits numbers to make them add up |
| US-5 | As a reviewer, I open the queue. | Items are sorted by risk with evidence; my decision is saved and attributed |
| US-6 | As a viewer, I open Processing during a run. | I watch stages advance live, and the recovery stage expands when a failure is healed |
| US-7 | As a researcher, I run one command. | All systems run on seeded cases and produce tables and plots with intervals |
| US-8 | As a clerk, a field is absent from the document. | The field shows "Not found in document", not a guess |
| US-9 | As an auditor, I download a report. | The JSON and PDF include evidence, history and the unresolved list |

---

## 9. Failure Taxonomy and Status Model

### 9.1 Failure categories
| ID | Failure | Typical signals | Recovery actions | Priority |
|---|---|---|---|---|
| F1 | Image / OCR quality | Low OCR confidence, high blur, engine disagreement | Preprocess and re-OCR; alternate OCR engine; targeted vision-model region read | MUST |
| F2 | PDF extraction failure | No or garbled text layer, table flattening | Alternate extractor; render page and OCR | MUST |
| F3 | Unsupported answer | Value not found in source, missing citation | Retrieval-grounded regeneration with required citation | MUST |
| F4 | Tool failure | Exception, timeout, schema error | Parameter repair; approved fallback tool | SHOULD |
| F5 | Missing context | Required field absent | Retrieve more evidence; ask the user | SHOULD |
| F6 | Cross-document conflict | Two documents disagree | Flag with both sources | COULD |

### 9.2 Field status (shown beside every value)
| Status | Meaning | Colour role |
|---|---|---|
| `verified` | Passed the verification gate on first extraction | Green |
| `recovered` | Failed first, healed by recovery, then passed the gate | Green with a repair mark |
| `needs_review` | Could not be verified; candidates and evidence attached | Amber |
| `unresolved` | No supportable value found; value is `null` | Neutral, outlined |

### 9.3 Document status
`verified` (all required fields verified or recovered), `partially_verified` (some fields need review), `needs_review` (a required field needs review), `failed` (processing could not complete).

---

## 10. Non-Functional Requirements

| ID | Requirement | Priority |
|---|---|---|
| NFR-1 | **Reproducibility:** every reported result regenerable with one command from pinned dependencies, seeds and cached model responses | MUST |
| NFR-2 | **Bounded cost:** per-task token, cost and time caps; evaluation reports total spend | MUST |
| NFR-3 | **Auditability:** all attempts, validator results and decisions persisted | MUST |
| NFR-4 | **Safety:** document text is untrusted data and cannot change instructions or tool permissions; uploads validated and size-limited | MUST |
| NFR-5 | **Privacy:** demos and experiments use public or synthetic documents; no real personal or financial documents are sent to hosted models without explicit opt-in | MUST |
| NFR-6 | **Contract integrity:** frontend and backend share one generated schema; the build fails on drift | MUST |
| NFR-7 | **Honest labelling:** mock or sample data is visibly marked in the UI | MUST |
| NFR-8 | **Performance targets (to validate):** first meaningful paint under 2 s on broadband; stage events reach the UI within about 1 s; a single-page document processes end to end in roughly 30 s on hosted models | SHOULD |
| NFR-9 | **Accessibility:** WCAG 2.2 AA for core flows; keyboard operable; status never conveyed by colour alone | MUST |
| NFR-10 | **Portability:** `docker compose up` runs the full stack | MUST |
| NFR-11 | **Provider independence:** switching model providers needs configuration only | MUST |
| NFR-12 | **Code quality:** typed code, linting, unit tests for validators, recovery logic, metrics and UI state logic | MUST |

---

## 11. Evaluation Requirements

### 11.1 Systems
| System | Description |
|---|---|
| A | Baseline: single pass, no recovery |
| B | Blind retry: repeat the same step with the same settings, same attempt budget as C |
| C | VERIX: diagnosis, targeted rule-based recovery, independent verification |
| D (COULD) | VERIX with learned diagnosis and bandit policy |

### 11.2 Metrics
| Metric | Definition |
|---|---|
| Field-level F1 | Extraction accuracy against human-checked ground truth |
| Total-amount exact match | Extracted total equals ground truth after normalisation |
| **Silent failure rate** | Wrong outputs presented as `verified` or `recovered` / total outputs (primary) |
| Detection recall | Injected failures flagged / injected failures |
| False-alarm rate | Valid outputs flagged / valid outputs |
| Diagnosis accuracy | Correct category / flagged failures |
| Recovery success rate | Recoverable failures resolved and verified correct / attempted |
| **Verified-recovery precision** | Of recoveries marked verified, share that are actually correct |
| Cost per document, latency overhead | Tokens or API cost; added seconds |
| Risk-coverage curve | Accuracy against share of fields auto-accepted |

### 11.3 Rigor rules
- Public datasets with licences verified; commit manifests, not raw data.
- Target at least 150 clean and 150 fault-injected documents, stratified by fault type and severity; record the actual numbers.
- Split by document, never by perturbation of the same document.
- Report seeds, repetitions, 95% bootstrap intervals and paired tests; report null results.

---

## 12. Milestones (12 Weeks, UI-First)

| Wk | Milestone | Deliverable | Exit criteria |
|---|---|---|---|
| 1 | **M0 Foundations** | Monorepo, CI, Docker, decisions, datasets and licences checked | `docker compose up` shows the app shell and API health |
| 2 | **M1 Contract and design system** | JSON contract, generated types, tokens, core components, mock API | Contract tests pass; component gallery renders |
| 3 | **M2 Mock-first screens** | All six screens plus review queue running on mock data | Full click-through demo works, with a visible "sample data" label |
| 4 | **M3 Ingestion** | Upload, validation, text-layer detection, rendering, OCR | Real documents processed with positions stored |
| 5 | **M4 Extraction and provenance** | Classification, structured extraction, bounding-box alignment | Results screen shows real extracted data with source highlights |
| 6 | **M5 Validators** | Schema, arithmetic, grounding, cross-engine verifiers with tests | Validators catch seeded errors; statuses flow to the UI |
| 7 | **M6 Agent and live events** | LangGraph workflow, stage events (SSE), live Processing screen | End-to-end traced run in the UI |
| 8 | **M7 Faults, recovery, verification** | Fault injection, detector, recovery actions, verification gate, review decisions | **Week-8 checkpoint:** a blurred invoice is detected, healed and verified in the UI |
| 9 | **M8 Baselines and harness** | Systems A and B, evaluation runner, metrics, statistics | A/B/C comparable on a pilot set |
| 10 | **M9 Learning (optional)** | Diagnosis classifier and bandit policy (System D) | D vs C on held-out data |
| 11 | **M10 Full experiments** | Final runs, ablations, results | All tables and figures reproducible |
| 12 | **M11 Release** | Polish, live demo, PDF/JSON reports, README, video, report | Definition of Done met |

---

## 13. Deliverables

- Live demo with preloaded sample documents and a "break it and watch it heal" action.
- Public repository: architecture diagram, demo GIF, short setup.
- Reproducible benchmark folder (fault scripts, configs, results manifests).
- 2 to 3 minute demo video.
- 4 to 6 page report (problem, method, experiments, limitations).
- Presentation deck updated to VERIX with real results.
- Resume bullets with measured results only.

---

## 14. Risks and Mitigations

| Risk | Mitigation |
|---|---|
| Scope overrun | Cut line at Week 8; MUST / SHOULD / COULD discipline |
| A polished UI hides an unfinished backend | Mock data is always labelled (NFR-7); the Week 8 checkpoint requires real healing visible in the UI |
| Model cost and latency in experiments | Response caching, small bulk model, pilot-first runs, spend cap |
| Verifiers share blind spots with the extractor | Prefer deterministic checks; measure verified-recovery precision |
| Fault injection unrealistic | Also evaluate natural errors on clean data; stratify by severity |
| Dataset licences | Verify in M0; publish scripts and IDs, not data |
| Prompt injection via documents | Untrusted-data handling, tool allow-list, schema-enforced outputs |
| Frontend/backend drift | Generated types; CI fails on contract changes |
| Indian-format edge cases (GST rules vary) | Mark GST validators SHOULD; test with real format fixtures; label limits |
| Novelty already exists | Frame as an empirical study of targeted vs blind recovery; complete the literature comparison first |

---

## 15. Assumptions and Open Questions

**Assumptions:** invoices and receipts, English first; hosted model APIs acceptable on public or synthetic data; one developer, 10 to 15 hours a week; a React prototype from an earlier chat exists but has not been reviewed here, so this plan rebuilds the UI from the spec and mines the prototype only if you add its code to the repository.

**Open questions (settle in Week 1):**
1. Dataset(s) and exact subsets, after licence check.
2. Hosted or local model for extraction.
3. VERIX acronym: choose one or leave the name unexpanded.
4. Hosting target for the demo and its monthly spend cap.
5. Is GST handling in scope for v1 (SHOULD) or deferred?

---

## 16. Definition of Done

- [ ] All MUST requirements implemented and tested.
- [ ] The never-invent invariant is enforced in code and covered by tests.
- [ ] Systems A, B, C evaluated with intervals; H1 and H2 reported honestly.
- [ ] Every number shown in the UI, README and report traces to a recorded run or is labelled as sample data.
- [ ] Six screens plus review queue work against the real backend; keyboard and screen-reader checks done on core flows.
- [ ] Live demo stable; heal-on-demand scenario works.
- [ ] Limitations documented, including where human review is required.

---

## Glossary
- **Provenance:** where a value came from (document, page, region, method, version).
- **Silent failure:** a wrong output delivered as final without a flag.
- **Grounding:** confirming a value appears in the source near its cited location.
- **Verification gate:** the only path to `verified` or `recovered`; independent checks must pass.
- **Fault injection:** deliberately degrading inputs or tools in controlled, labelled ways.
