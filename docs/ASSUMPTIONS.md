# Assumptions

- A1. OCR: Tesseract is primary in development until PaddleOCR is installed and measured (plan Section 7 contingency). Engine sits behind `OCREngine`.
- A2. Until a hosted model key exists, extraction runs on a `FakeProvider`; results from it are labelled as such.
- A3. Docker could not be exercised in the build sandbox; compose files are written to spec but unverified here.
