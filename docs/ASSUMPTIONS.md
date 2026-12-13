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
