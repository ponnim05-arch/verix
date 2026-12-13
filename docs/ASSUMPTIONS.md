# Assumptions

- A1. OCR: Tesseract is primary in development until PaddleOCR is installed and measured (plan Section 7 contingency). Engine sits behind `OCREngine`.
- A2. Until a hosted model key exists, extraction runs on a `FakeProvider`; results from it are labelled as such.
- A3. Docker could not be exercised in the build sandbox; compose files are written to spec but unverified here.
- A4. Upload screen cannot show page count or text-layer notes client-side without parsing PDFs; those notes appear once the live backend returns them (P3).
- A5. Mock uploads reuse the recovered-invoice (or receipt) fixture so the full click-through works; they are labelled Sample data.
- A6. Screenshots for visual QA live in docs/ui-review/; dark theme exists in tokens and the /design gallery but is not wired into the app shell (SHOULD).

## A7. "Not yet checked" field status (added in P3-P4)
Before the verification gate exists (P5), extracted values cannot honestly be called verified or needs_review. The contract gains
`FieldStatus = "unverified"` and `FieldCounts.unverified` (default 0). UI label: "Not yet checked" (neutral, outlined circle).
After P5 every field leaves this state: the gate is the only path to verified or recovered (FR-NI).

## A8. Validator design choices beyond the TRD text (P5)
- **Second reading (`crossengine`).** PaddleOCR is not installed (A1), so the independent reading is Tesseract run on an enhanced copy of the page
  (autocontrast, 1.5x upscale, unsharp mask). For text-layer PDFs it is OCR of the rendered page versus the PDF text, which is genuinely independent.
  Tesseract-on-Tesseract is weaker independence than PaddleOCR; the soft check is therefore not trusted alone (see `legibility`).
- **Exact match for values with digits.** Grounding and cross-engine use fuzzy matching for names but require an exact normalised match for any
  value containing a digit: a fuzzy 0.93 ratio between 10,620.00 and 1,620.00 would otherwise pass.
- **`legibility` (hard, new).** Found by a test: at blur 3.5 both engines read a total as "00" and agreed. The gate now also requires the minimum OCR
  word confidence of the cited words to be at least `validators.legibility_min_conf` (placeholder 0.75, tune on the dev split only). Text-layer words have confidence 1.0.
- **Grounding strictness.** With a bbox the value must be inside it; without one it must appear on the page (stated in the result detail).
- **Absent tax/discount in the arithmetic check.** A tax or discount line that is not on the page contributes nothing to the equation for the check only;
  no value is written or stored. If a printed tax is missing because of an OCR miss, the equation fails and the fields are held for review.
- **Blame rule.** A failing equation blames fields no passing equation supports; if every involved field is supported elsewhere (e.g. a dropped line item)
  all of them are held, because the conflict cannot be localised.
- **Blocking soft checks.** A disagreeing second reading or an invalid GSTIN checksum blocks the gate (`validators.blocking_soft`); GST slab consistency is advisory only.
- **A review "correct" keeps `needs_review`.** A human value is never labelled verified (invariant 6); the review decision is shown as its own badge.

## A9: Workflow order and live-stream configuration (P6)
- The LangGraph workflow runs OCR before classification (`ingest, parse_ocr, classify, extract, validate, source_verify, recovery, report`), because the classifier reads OCR text. The TRD lists classification first; the UI stepper keeps the spec's order and shows each stage's own state, so the order of the stages in the list and the order they run in can differ.
- A `report` stage is emitted by the backend for the final summary. The stepper has no row for it, so the UI ignores it.
- New config keys (all in `configs/default.yaml`): `sse.heartbeat_s` (5), `sse.poll_interval_s`, `sse.max_stream_s`, `jobs.workers`, `jobs.stage_delay_s` (0; a non-zero value only paces stages for demos and screenshots).
- The stream sends a named `heartbeat` event. The client treats 15 s of silence as a dropped connection, because some proxies (including the Vite dev proxy) keep the browser's stream open after the API behind them dies.
- An interrupted job (API restart) is marked failed by `fail_orphaned_jobs`; the user sees "Processing stopped at <stage>" with Try again.

## A10: Fault library, detector and recovery (P7)
- **Where faults live.** The seeded fault library is `apps/api/app/faults` (shared by the demo endpoint and, in P8, the evaluation runner), not `eval/faults`. `eval/faults/README.md` points to it.
- **Detector thresholds are placeholders.** The values in `detector:` were set on synthetic Pillow invoices only. They must be re-tuned on the dev split before P8 numbers are reported, and never on the test split. `blur_score` is a normalised Laplacian variance (variance of the Laplacian over pixel variance, on a 1000 px wide copy), so it is comparable between page sizes.
- **F1 rule.** Any single image-quality signal (blur, contrast, noise, skew, small text, low OCR confidence, disagreement) is enough to call a failure F1. F1 beats F3 when both could apply.
- **Budgets.** `max_retries_per_field` counts attempts. `max_retries_per_document` counts tool runs: one run of an action may serve several fields at once.
- **Joint verification.** Proposals that come from the same new reading substitute for each other in the arithmetic check, so total, tax and subtotal are not rejected for lack of one another. Each field still has to pass the gate on its own. Numeric fields on degraded pages must also pass arithmetic (`require_pass`).
- **Dependent fields.** A field that fails arithmetic next to an explained F1-F4 field takes that field's diagnosis, so a tax or subtotal is healed together with a misread total.
- **R2 "alternative engine".** Only Tesseract is installed (A1), so R2 is a different Tesseract configuration (page-segmentation mode and enhancement), not a different engine. Reports must call it that.
- **R3 (vision model)** is off by default (`healing.vlm_enabled`). Its answer is accepted only if the OCR text of the region contains it. F4 maps to fallback readings (R2, R1, R5).
- **Not attempted.** F5 fields (not on the page) and unresolved fields on clean pages are not retried. A rejected recovery candidate for an unresolved field stays in the history and does not turn that field into `needs_review`.
- **Human decisions.** Accept, correct and reject never change the machine status (invariant 6). Undo appends an `undo` event and restores the field from a snapshot saved with the decision.
- **Stricter checks added after silent failures.** On blurred pages the first real-OCR runs produced wrong values that passed (for example quantity "300" and "Stee! bolts"). Added: amounts with stray leading zeros fail the schema check, tautological zero rows are dropped from the arithmetic check, names and descriptions with unlikely characters fail, and a second reading must match exactly (`crossengine_min_ratio: 1.0`). After this, 7 synthetic runs (clean, and blur 2.0 to 5.0) showed no wrong verified or recovered value. This is a sanity check on 7 synthetic pages. No silent-failure rate exists until P8.
- **Blur limits.** R1 deblurring heals blur up to about sigma 3.5 on the synthetic invoice and fails honestly at sigma 4.5 and above. It is a property of this fixture, not a benchmark result.
- **Open spec question (UI copy).** The UI spec shows "Not found in document" for every unresolved field. After a failed recovery on a blurred page, the value is on the page but unreadable, so that label can mislead. The field's reason ("Could not be read reliably...") is stored and shown in the Recovery ledger. I kept the spec copy; please decide whether the Results row should show the reason too.

## A11: Evaluation harness (P8)
- **Data is synthetic for now.** No public invoice dataset is reachable from this environment, and licences have not been checked. The harness evaluates synthetic invoices drawn from a seed, so the ground truth is exactly what is printed and there is no label noise. The generator also prints no currency and no discount, so any value there is an invention. Results on these pages describe the healing machinery under controlled faults. They say nothing about accuracy on real scans. A public-dataset loader (manifest of file hashes, human-checked labels) must be added before any claim about real documents, and the licences recorded in `docs/DECISIONS.md`.
- **Fault coverage.** The grid has the F1 image faults only (8 faults x 3 severities). F2 (rasterised PDF), F3 (evidence removed), F4 (tool chaos) and F5 (field deleted) exist in the fault library or are simple to add, but are not in the manifest yet. Add them before P10, or the per-category breakdown is incomplete.
- **Splits.** `synth-v1`: 400 clean and 400 faulted documents, split by document (dev 20%, train 40%, test 40%), stratified by fault and severity, seed 20260101. The pilot runs on dev only; the full run on test only; the harness refuses the reverse. Detector thresholds were set on a handful of synthetic pages earlier (A10). They must be re-tuned on dev, and only on dev, before the test split is run.
- **"Accepted" for A and B.** TRD 8.3 says the validators only log for A and B. Without a gate, nothing is flagged, so every output they produce is handed on. A and B are therefore scored as accepting every output. This makes their silent failure rate equal to their error rate over outputs, which is the honest reading of "no verification". It is not an argument that C is better on field accuracy.
- **B reads again with the same settings.** B uses action `R0_blind_retry`: the first-pass OCR engine, the same extractor, the same candidate mapping, up to `healing.max_retries_per_field` attempts per field and the same tool-run budget as C. OCR and extraction are deterministic here, so B can only change an output through a non-deterministic component, and in this setup none exists. Expect B to equal A in accuracy and to cost only time. That is a property of the setup, and it must be stated in any write-up. B's output is the last reading it made, even a reading the gate would reject. A gate-checked blind retry would be a stronger baseline and is worth adding as an ablation.
- **Which value is the output.** A and B: the latest reading of each field. C: the gate's current value, so a field held for review shows its first reading (flagged, not accepted), and an unresolved field shows nothing.
- **Line items are matched to printed rows by content**, not by index (at least two equal cells, else the same position if free, else an extra row). A dropped row is a missing output and an invented row is a wrong output.
- **Detection recall and false alarms** use the gate's verdict on the first reading, which is identical for A, B and C, so the three systems share one detection rate. They differ on what happens after detection.
- **Repetitions = 1.** OCR, extraction and validation are deterministic and no model is called, so repeats add nothing. The TRD requires at least three repetitions once a non-deterministic provider is used.
- **Cost is 0** while no model is called (rule-based extraction, vision action off). Do not present it as a saving.
- **Per-call OCR timeout.** `ocr.call_timeout_s` (30) turns a runaway Tesseract call into a tool failure (F4). Heavily noisy pages otherwise take minutes. A first-pass OCR timeout fails the whole job for every system alike and appears in the run as an error with no outputs.
- **Latency** is wall-clock seconds with several documents processed in parallel on shared CPUs. Use it only to compare orders of magnitude.
- **New dependency.** `matplotlib`, as the optional `eval` extra, for `make figures` only. The statistics (bootstrap, McNemar, Wilcoxon, Holm) are implemented in `eval/metrics/stats.py` and tested against published values, so SciPy is not needed.
- **Detection recall has two forms.** *Documents* (the PRD's "injected failures flagged / injected failures"): a faulted document counts as detected when the first-pass gate flagged at least one of its slots whose first reading was wrong or missing; a flag on another slot does not count. *Slots*: failing slots flagged / failing slots. The slot form is low because most failing slots are line-item cells of rows the extractor never produced, and nothing marks a row that was never read. Report both, and say so.
- **Pilot findings that are not harness bugs** (dev split, 30 clean + 30 faulted; a debugging run, not a result). (1) `customer_gstin` is unresolved on about a third of clean pages: Tesseract reads the printed GSTIN with a wrong character (for example `O4LAWJV0294G12Z9`), the checksum or pattern fails, and the field is correctly left unresolved. (2) Clean-page silent failure: vendor "Iyer" read as "lyer" passes the gate; the gate has no way to tell. (3) Three recovered values were wrong (rotation: vendor read as a GSTIN-like string, and "hawla tools" for "chawla tools"; downscale: unit price 503.25 read as 50325.00). These are real leaks of the gate or the extractor on text that is on the page, not inventions. They are logged here for P10 tuning on dev. They were not patched in P8 so the pilot stays an honest picture of the current code.
- **Final false-alarm rate** is 0 for A and B by construction (they flag nothing), so it is not a like-for-like comparison with C. Read it together with coverage.
