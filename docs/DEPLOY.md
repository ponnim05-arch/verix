# Deploying VERIX

Frontend on Vercel (`apps/web`), API on Render (`apps/api/Dockerfile`), permanent data on Supabase.

## API environment (Render)

| Variable | Value | Notes |
|---|---|---|
| `PORT` | `8000` | |
| `VERIX_CORS_ORIGINS` | the Vercel origin | Not needed when the browser calls `/api` on the Vercel origin (see rewrite below) |
| `VERIX_DATABASE_URL` | `postgresql+psycopg://postgres.<ref>:<password>@<pooler-host>:5432/postgres` | Use the **pooler** host from Supabase "Connect" (the direct host is IPv6 only). Secret |
| `VERIX_STORAGE_BACKEND` | `supabase` | Default is `local` (disk, lost on restart on Render) |
| `VERIX_SUPABASE_URL` | `https://<ref>.supabase.co` | |
| `VERIX_SUPABASE_SERVICE_KEY` | the project's service-role key | Secret. Server-side only; bypasses row-level security |
| `VERIX_SUPABASE_BUCKET` | `verix-documents` | Private bucket |

Tables are created on start. Never put the two secrets in the repository, in a chat, or in the web app.

## Frontend (Vercel)

`apps/web/vercel.json` forwards `/api/*` to the API, so the browser stays on one origin. Set `VITE_API_MODE=live` for the real backend, `mock` for the labelled sample build.

## Checking a deployment

1. `GET /api/v1/health` returns `{"status":"ok"}`.
2. Upload a document, restart the API service, and confirm it is still listed.
3. Delete it and confirm the file is gone from the bucket (Supabase dashboard, Storage) and the document is gone from the list.

## Known limits

No accounts: anyone with the link can upload and delete. Free Render sleeps when idle (first request can take about a minute).
