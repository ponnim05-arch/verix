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
