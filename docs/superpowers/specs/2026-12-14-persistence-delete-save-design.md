# Persistence, delete and save: design

## Intent
The hosted app loses everything on restart (Render free disk is ephemeral), and users cannot remove a
document, download the original file, or export their history. Make "my documents and history" real:
permanent, deletable, exportable.

## Goals
- Documents, fields, evidence, recovery history and original files survive restarts and redeploys.
- Delete one document (file + extracted data + history) with a confirm step; clear all history.
- Save: download original file, export a document's history (JSON), existing JSON/PDF report.

## Non-goals
- Accounts / per-user isolation (still a public demo; documented risk), soft-delete/undo, retention policies.

## Anti-goals
- No invented data, no silent loss: a failed delete or save shows an error; nothing is reported deleted unless it is.
- Mock mode keeps working and stays labelled "Sample data".

## Constraints
- CLAUDE.md: one contract (`contract.py` -> `make contract`), tokens-only UI, UI spec copy, tests with code,
  deps only with a stated reason, no hardcoded keys/paths (env + configs).
- Evidence is append-only: deleting a whole document is a user-initiated erasure, not an edit to a candidate.
  It removes the document's rows together and leaves a content-free tombstone (id, time, counts). Recorded in ASSUMPTIONS.

## Approaches (picked: 1)
1. Supabase Postgres for data + Supabase Storage for files, behind the existing FileStore interface. Permanent, free tier,
   no new SQL dialect issues (psycopg already in the image). Needs the user to put the DB password and a service key into Render env.
2. Render Postgres with files in the DB. One vendor, but free DB expires after ~30 days.
3. Local disk only. Does not fix the hosted data loss.

## Design
- API: `DELETE /documents/{id}`, `DELETE /documents` (clear all), `GET /documents/{id}/file` (original),
  `GET /documents/{id}/history.json`. Delete cascades rows, removes stored file(s), writes tombstone; running jobs are
  refused with a clear error (409) rather than half-deleted.
- Storage: `SupabaseFileStore` implementing `FileStore`, chosen by env (`VERIX_STORAGE_BACKEND=supabase`); local store stays default.
- UI: row menu + document header "Delete" with confirm dialog (spec copy), "Clear all history" in Library, "Download original" and
  "Export history" next to existing report buttons. Mock mode implements the same actions in MSW.
- Tests: API (delete cascade, 409 while running, file download, history export, tombstone), store, vitest, Playwright at 1440/390.

## Left to the builder
Exact dialog copy within the UI spec's tone; Supabase bucket naming; migration for the tombstone table.
