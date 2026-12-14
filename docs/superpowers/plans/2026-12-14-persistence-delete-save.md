# Persistence, Delete and Save Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Documents and history become permanent (Supabase) and the user can delete, download and export them from the web UI.

**Architecture:** New delete service removes a document's rows with bulk Core `DELETE` statements (this bypasses the per-row append-only guard on purpose; the guard stays for all normal code) and writes a content-free tombstone. New routes expose delete, original-file download and history export. A `SupabaseFileStore` (httpx, no new dependency) implements `FileStore`; Postgres comes from `VERIX_DATABASE_URL`. The web client, MSW mocks and screens get matching actions.

**Tech Stack:** FastAPI, SQLAlchemy 2, Alembic, httpx, Supabase Postgres + Storage, React/TS, MSW, Vitest, Playwright.

**Spec:** `docs/superpowers/specs/2026-12-14-persistence-delete-save-design.md`

## Global Constraints

- CLAUDE.md rule 3: contract is `apps/api/app/schemas/contract.py`; run `make contract` after schema change, never hand-write API types in the frontend.
- Rule 2: evidence is append-only. Only the document-erasure service may delete evidence rows; it must be the single place, and must leave a tombstone (id, time, counts; no filenames or field values).
- Rule 4: mock data is labelled "Sample data" in the UI.
- Rule 8: no hardcoded keys/paths; Supabase URL, key, bucket come from env (`VERIX_STORAGE_BACKEND`, `VERIX_SUPABASE_URL`, `VERIX_SUPABASE_SERVICE_KEY`, `VERIX_SUPABASE_BUCKET`).
- Rule 9: UI tokens only, status = icon + word + colour, reduced-motion, tabular figures.
- Rule 10: no new dependencies (httpx is already declared).
- `make check` must pass before a task is called done. Commit messages cite FR/NFR ids where one exists and end with the attribution lines.
- A failed delete/save must show an error and never report success.

## Review Focus

- Delete while a job is queued/running: refuse with 409 `job_in_progress`, nothing removed.
- Delete a document that does not exist or was already deleted: 404, not 500; second delete is idempotent-safe.
- Storage removal fails after rows were deleted (or the reverse): rows are deleted only after files are removed; a storage error returns 502 and keeps the rows so the user can retry.
- Clear all with zero documents: returns `{deleted: 0}`; with a running job anywhere: 409 and nothing removed.
- Original download of a document whose file is missing from storage: 404 with a clear message, not a stack trace.

---

### Task 1: Erasure service, tombstone table, FileStore deletion

**Files:**
- Create: `apps/api/app/services/erasure.py`, `apps/api/migrations/versions/0004_deletion_tombstones.py`, `apps/api/tests/test_erasure.py`
- Modify: `apps/api/app/db/models.py` (add `DeletionTombstone`), `apps/api/app/storage.py` (add `delete_prefix`; drop `path` from the `FileStore` Protocol since only `LocalFileStore` uses it)

**Interfaces:**
- Produces: `FileStore.delete_prefix(prefix: str) -> int` (number of objects removed, 0 if none); `LocalFileStore.delete_prefix`; model `DeletionTombstone(id: int pk, document_id: str, deleted_at: datetime, fields: int, candidates: int)`; `erasure.delete_document(db: Session, store: FileStore, document_id: str) -> None` raising `NotFound`, `ApiError(409, "job_in_progress", ...)`, `ApiError(502, "storage_unavailable", ...)`; `erasure.delete_all(db, store) -> int`.

- [ ] **Step 1: Write failing tests** in `test_erasure.py` (use the fixtures style of `test_api_documents.py` but call the service directly with an in-memory DB and `LocalFileStore(tmp_path)`; create docs through `ingest_document`): `test_delete_removes_all_rows_and_files` (rows in documents/pages/jobs/job_events/fields/candidates/validation_results/failures/recovery_attempts/review_items/review_events for that doc all 0; `store.exists(original key)` False; other document untouched), `test_delete_writes_tombstone_without_content` (one row, `document_id` set, no filename column), `test_delete_refuses_running_job` (create_job state `running` -> 409, rows and files still present), `test_delete_missing_is_not_found`, `test_storage_failure_keeps_rows` (store whose `delete_prefix` raises -> 502, document row still present), `test_delete_all_counts_and_refuses_when_running`, `test_append_only_guard_still_blocks_orm_delete` (deleting a `Candidate` via `session.delete` still raises `AppendOnlyViolation`).
- [ ] **Step 2: Run** `cd apps/api && pytest tests/test_erasure.py -q` — expect FAIL (module missing).
- [ ] **Step 3: Implement** `DeletionTombstone` + migration 0004 (`test_migrations.py` must still pass), `delete_prefix` on the Protocol and `LocalFileStore` (path-traversal guard like `path()`), and `erasure.py`: check no job in `queued|running` for the document, remove files with `store.delete_prefix(f"documents/{id}/")` first, then delete child tables in FK order with `sqlalchemy.delete(...)` Core statements (review_events → review_items → recovery_attempts → validation_results → candidates → failures → fields → job_events → job_stages → jobs → processing_runs → pages → documents), insert the tombstone, one commit.
- [ ] **Step 4: Run** `pytest tests/test_erasure.py tests/test_migrations.py tests/test_invariants.py -q` — expect PASS.
- [ ] **Step 5: Commit** `feat(api): document erasure service with tombstone (FR-NI, TRD 12.3 note)`.

### Task 2: Delete, download and export routes

**Files:**
- Modify: `apps/api/app/api/routes_documents.py`, `apps/api/app/schemas/contract.py`, `apps/api/app/services/results.py` (only if a helper is needed), `packages/contract/*` (generated), `apps/api/tests/test_api_documents.py` (or new `test_api_delete_save.py`)

**Interfaces:**
- Consumes: `erasure.delete_document`, `erasure.delete_all` from Task 1.
- Produces: `DELETE /api/v1/documents/{id}` -> 204; `DELETE /api/v1/documents` -> `C.DeleteAllResult{deleted: int}`; `GET /api/v1/documents/{id}/file` -> original bytes with `Content-Type` = stored mime and `Content-Disposition: attachment; filename=<safe filename>`; `GET /api/v1/documents/{id}/history.json` -> `C.HistoryExport{exported_at: str, document: DocumentSummary, result: DocumentResult, recovery: RecoveryHistory}` with `Content-Disposition: attachment; filename=<id>-history.json`.

- [ ] **Step 1: Write failing API tests**: `test_delete_document_then_404` (upload png, DELETE -> 204, GET -> 404, list empty); `test_delete_running_returns_409`; `test_download_original_matches_upload_bytes` (bytes equal, header filename); `test_download_missing_file_404`; `test_history_export_has_document_result_recovery`; `test_clear_all_returns_count`; `test_clear_all_empty_returns_zero`.
- [ ] **Step 2: Run** `pytest tests/test_api_delete_save.py -q` — expect FAIL.
- [ ] **Step 3: Implement** the four routes (note: route order — `/{document_id}/file` and `/history.json` are distinct paths so no clash; `DELETE ""` is the collection). Add the two contract models. Run `make contract` and commit regenerated `packages/contract`.
- [ ] **Step 4: Run** `make check-api` — expect all green; confirm `test_contract.py` passes.
- [ ] **Step 5: Commit** `feat(api): delete, original download and history export routes`.

### Task 3: Supabase file store and backend selection

**Files:**
- Create: `apps/api/app/storage_supabase.py`, `apps/api/tests/test_storage_supabase.py`
- Modify: `apps/api/app/config.py` (settings `storage_backend: str = "local"`, `supabase_url: str = ""`, `supabase_service_key: str = ""`, `supabase_bucket: str = "verix-documents"`), `apps/api/app/deps.py` (`get_store` picks by `storage_backend`), `docs/ASSUMPTIONS.md` (A16: erasure exception to append-only; Supabase service key is server-side only)

**Interfaces:**
- Consumes: `FileStore` Protocol (Task 1).
- Produces: `SupabaseFileStore(url: str, key: str, bucket: str, *, client: httpx.Client | None = None)` implementing `put/get/exists/delete_prefix` against the Storage REST API (`POST/GET/HEAD /storage/v1/object/{bucket}/{key}`, list + bulk `DELETE /storage/v1/object/{bucket}` with `{"prefixes": [...]}`); `put` raises `FileExistsError` when the object exists and `overwrite=False`; `get` of a missing key raises `FileNotFoundError`; any other non-2xx raises `StorageError` (new, in `storage.py`). Missing `VERIX_SUPABASE_*` with backend `supabase` raises a clear startup error.

- [ ] **Step 1: Write failing tests** with `httpx.MockTransport`: put/get round-trip, put twice -> `FileExistsError`, get missing -> `FileNotFoundError`, `exists` via 200/404, `delete_prefix` lists then bulk-deletes and returns the count, 500 response -> `StorageError`, `get_store` returns `LocalFileStore` by default and `SupabaseFileStore` when env says so (clear `lru_cache` in the test), misconfigured supabase -> `RuntimeError` naming the missing variable.
- [ ] **Step 2: Run** `pytest tests/test_storage_supabase.py -q` — expect FAIL.
- [ ] **Step 3: Implement** the store (service key sent as `Authorization: Bearer` and `apikey` headers; keys percent-encoded; never log the key) and the `get_store` switch. Erasure (Task 1) must map `StorageError` to the 502 `storage_unavailable` error; add that mapping and its test.
- [ ] **Step 4: Run** `make check-api` — expect green.
- [ ] **Step 5: Commit** `feat(api): Supabase Storage file store behind FileStore (NFR-11)`.

### Task 4: Web client, mocks and screens

**Files:**
- Modify: `apps/web/src/lib/api.ts`, `apps/web/src/lib/hooks.ts`, `apps/web/src/lib/download.ts` (reuse for blob saves), `apps/web/src/mocks/handlers.ts`, `apps/web/src/screens/Library.tsx`, `apps/web/src/screens/Results.tsx`, `apps/web/src/components/domain/DocumentRow.tsx` (row action); generated `packages/contract/types.ts` is the only source of the new types
- Create: `apps/web/src/components/domain/ConfirmDelete.tsx`, tests `apps/web/src/lib/api.delete.test.ts`, `apps/web/src/components/domain/ConfirmDelete.test.tsx`, extend `mocks/handlers.test.ts`

**Interfaces:**
- Consumes: routes from Task 2.
- Produces: `api.deleteDocument(id: string): Promise<void>`, `api.deleteAll(): Promise<{deleted: number}>`, `api.downloadOriginal(id)`, `api.exportHistory(id)` (the last two trigger a browser save); hooks `useDeleteDocument()`, `useClearAll()` that invalidate the documents/overview/reports/review queries; `<ConfirmDelete open title body confirmLabel onConfirm onOpenChange/>` built on `Dialog`.

- [ ] **Step 1: Write failing tests**: api client sends `DELETE /documents/{id}` and surfaces a 409 message; MSW `DELETE /documents/:id` removes the document from `store.results` and later `GET` is 404; `DELETE /documents` clears and returns the count; `ConfirmDelete` — Cancel does nothing, Confirm calls once, focus returns to trigger, destructive button is not coloured by colour alone (has the word "Delete").
- [ ] **Step 2: Run** `cd apps/web && npx vitest run` — expect FAIL.
- [ ] **Step 3: Implement.** Library: a "Delete" button per row (stops row-click navigation; keyboard reachable) and a "Clear all history" button in the page header, both through `ConfirmDelete`. Results header: "Download original", "Export history (JSON)" next to the existing report buttons, plus "Delete document" (navigates to /documents after success). Mock mode: delete works against the in-memory store; originals download is hidden with a tooltip "Sample documents have no original file" when `is_sample`. Copy follows the UI spec tone; any new string is added to the spec's copy table in `docs/VERIX_UI_UX_SPEC.md`. Errors surface in a toast; nothing is removed from the list until the server answers.
- [ ] **Step 4: Run** `make check-web` (eslint, tsc, vitest) — expect green.
- [ ] **Step 5: Commit** `feat(web): delete, clear history, download original, export history`.

### Task 5: Visual and flow verification

**Files:**
- Create: `apps/web/e2e/delete-save.spec.ts` (follow the existing Playwright setup and `make shots` conventions)
- Modify: `docs/ui-review/` screenshots

- [ ] **Step 1: Write the Playwright flow** against live mode (local API + vite proxy): upload an invoice, wait until it appears, export history (download event, JSON parses and has `document.id`), download original (bytes length > 0), delete from Library (confirm dialog -> row gone, toast), clear all with two docs, and the empty state appears.
- [ ] **Step 2: Run** `make e2e` and `make shots`; view the 1440 and 390 screenshots of the dialog and Library against UI spec Section 13.
- [ ] **Step 3: Fix** anything the checklist flags, re-run, commit `test(e2e): delete and save flows`.

### Task 6: Supabase and hosted rollout

**Files:**
- Modify: `apps/api/Dockerfile` (no change expected), `docs/DEPLOY.md` (new, short: env vars, bucket, restore steps)

- [ ] **Step 1: Restore** the unnamed Supabase project (not "Resume-Analyser") with `restore_project`; poll `get_project` until `ACTIVE_HEALTHY`.
- [ ] **Step 2: Create** the private bucket `verix-documents` (via `execute_sql` on `storage.buckets`); confirm with a `select`.
- [ ] **Step 3: Hand off the two secrets to the user.** The database password and service-role key cannot be read by me. Ask the user to set on Render: `VERIX_DATABASE_URL` (Supabase pooler URI, `postgresql+psycopg://...`), `VERIX_SUPABASE_URL`, `VERIX_SUPABASE_SERVICE_KEY`, `VERIX_STORAGE_BACKEND=supabase`. Do not accept them in chat. Until set, the hosted API keeps the local backend.
- [ ] **Step 4: After the user confirms**, check Render logs for a clean start, upload through the public site, restart the service via `trigger_deploy`, confirm the document is still listed, delete it, confirm the bucket object is gone (`select` on `storage.objects`).
- [ ] **Step 5: Push** to `main`, redeploy Vercel (`create_deployment`), report what was verified and what was not.
