# Installation Guide

## Prerequisites

- Docker + Docker Compose (recommended path)
- For local (non-Docker) dev: **Python 3.12 specifically** (not newer) — `lxml` and Playwright's `greenlet` dependency don't yet have prebuilt Windows wheels for very new Python versions (e.g. 3.14), which forces a slow from-source build requiring MSVC build tools. If you're on Windows and only have a newer Python, install 3.12 alongside it: `py install 3.12`, then `py -3.12 -m venv .venv`. Also need Node.js 22, Redis.
- A Supabase project (https://app.supabase.com) — free tier is enough. Used only for Postgres + Storage; the tool has no accounts/sign-in, so Supabase Auth is not used.
- Optional: OpenAI API key, Google PageSpeed Insights API key — both the AI recommendations step and the performance audit degrade gracefully (skipped, neutral result) without these, so the full pipeline still runs end-to-end without them

## 1. Configure environment variables

```bash
cp .env.example .env
```

Fill in from your Supabase project (Settings -> API):

- `SUPABASE_URL`, `SUPABASE_SERVICE_ROLE_KEY`

`OPENAI_API_KEY` and `GOOGLE_PAGESPEED_API_KEY` are optional — leave them blank to run everything except live AI/PageSpeed calls.

## 2. Apply the database migrations

Three migrations, applied **in order**: `supabase/migrations/0001_init.sql` (core schema), `0002_ai_and_storage.sql` (AI recommendations section, `reports` storage bucket + policy), `0003_remove_auth.sql` (drops the auth-related tables/columns/policies — the product has no accounts). Apply them either:

**Via Supabase CLI** (recommended once you have the CLI installed and linked to your project):

```bash
supabase link --project-ref <your-project-ref>
supabase db push
```

**Or manually**: open the Supabase SQL editor for your project and paste the contents of each file, in order (`0001`, then `0002`, then `0003`), then run each.

`0001` creates `audits`, `audit_results`, `seo_scores`, `reports`, `usage_logs` and their indexes (plus a `users`/Auth-sync setup that `0003` later removes). `0002` widens `audit_results.section` to allow `'ai_recommendations'`, adds a `UNIQUE` constraint on `reports.audit_id`, and creates the private `reports` Storage bucket. `0003` drops `public.users`, its `auth.users` sync trigger, the `user_id` columns on `audits`/`usage_logs`, and every RLS policy that referenced a user — nothing in this schema is scoped to an account anymore.

## 3. Run everything with Docker

```bash
docker compose up --build
```

This starts: `redis`, `backend` (FastAPI on :8000), `worker` (Arq worker consuming audit jobs), `frontend` (Next.js on :3000).

Check the backend is healthy: `curl http://localhost:8000/health` -> `{"status": "ok"}`.

## 4. Local (non-Docker) development

**Backend:**

```bash
cd backend
py -3.12 -m venv .venv        # or `python -m venv .venv` if 3.12 is your default
.venv/Scripts/activate  # Windows; use `source .venv/bin/activate` on macOS/Linux
pip install -r requirements.txt
playwright install chromium   # downloads the headless Chromium binary the crawler drives
uvicorn app.main:app --reload
```

PDF generation uses headless Chromium (via the same Playwright install above) rather than WeasyPrint, specifically so it needs no extra system libraries beyond what the crawler already requires.

**Worker** (needs Redis running locally, e.g. `docker run -p 6379:6379 redis:7-alpine`):

```bash
cd backend
arq app.workers.worker_settings.WorkerSettings
```

**Frontend:**

```bash
cd frontend
npm install
npm run dev
```

## 5. Run tests

```bash
cd backend
pytest
```

The suite spins up a local fixture HTTP server (`tests/fixture_site.py`) and runs a real Playwright crawl against it, so no live internet access or Supabase project is needed to validate the crawler and audit modules. It also generates a real PDF via Playwright's print-to-PDF (`tests/test_ai_and_pdf.py`) and runs the full `run_audit_job` pipeline — including that PDF generation and upload — against a recording fake standing in for the Supabase client (`tests/test_worker_pipeline.py`). Without `OPENAI_API_KEY`/`GOOGLE_PAGESPEED_API_KEY` set, those two steps exercise their graceful-skip paths; everything else runs for real.

## Deployment (VPS)

See [docs/DEPLOYMENT.md](DEPLOYMENT.md) for the full production walkthrough (`docker-compose.prod.yml`, Caddy/TLS, firewall, redeploys). Note the tool has no authentication in front of it — anyone who can reach the deployed domain can run audits.
