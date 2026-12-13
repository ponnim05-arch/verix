# VERIX

Document AI that shows its evidence, repairs its own mistakes, and tells you honestly what it could not verify.

Specs live in `docs/`. Rules for contributors are in `CLAUDE.md`. Setup: `make setup`, then `make check`.

## Running against the real API (P3-P4)

```bash
. .venv/bin/activate
cd apps/api && uvicorn app.main:app --port 8000          # needs system tesseract-ocr
cd apps/web && VITE_API_MODE=live npm run dev             # proxies /api to :8000
```
Upload a PDF/JPG/PNG: pages are rendered, classified, read (PDF text layer or Tesseract) and extracted by the rule extractor.
Extracted values show as "Not yet checked" until the verification gate lands in P5; values not on the page stay "Not found".
