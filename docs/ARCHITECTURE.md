# Architecture

## Overview

```
Next.js (frontend)  ------ HTTP ------>  FastAPI (backend)
                                              |
                                    service-role client
                                              v
                                    Supabase Postgres/Storage
                                              ^
                                              |
                                       Arq worker (Redis queue)
                                              |
                              Playwright/BS4 crawl -> audit services
                              -> OpenAI recommendations -> Chromium print-to-PDF
```

- **No accounts, no sign-in.** The tool is single-tenant/anonymous by design (removed on request — see "No authentication" below): anyone who can reach the frontend can plug in a URL and run an audit. Every audit is visible to anyone who has (or guesses) its ID.
- **Frontend** talks only to the FastAPI backend — no direct Supabase client on the frontend at all.
- **Backend** uses the Supabase **service-role** key (`app/core/supabase_client.py`) for all reads/writes; it's the only thing that ever touches Supabase. RLS is enabled on every table with no policies, so even the anon key can't read/write anything directly.
- **Job queue**: `POST /audit` inserts an `audits` row, then enqueues `run_audit_job` via Arq/Redis. The FastAPI process returns immediately; the Arq worker process (separate container) does the actual crawl/analysis/report generation and writes results back to Supabase as it progresses. This keeps long crawls off the request/response cycle and gives retry/timeout handling for free via Arq.

## No authentication (removed on request)

The project originally spec'd Supabase Auth (sign-up/sign-in, per-user audits, plan-based rate limiting) and that was fully built (Phase 4) and then torn back out when the user was explicit: no accounts, just plug in a website and go. This was a genuine removal, not a disabled feature:

- Every `/audit/*` route (`app/api/routes/audit.py`) is public — no `Authorization` header, no per-request identity.
- `audits.user_id` and `usage_logs.user_id` columns are dropped (`supabase/migrations/0003_remove_auth.sql`), along with `public.users`, its `auth.users` sync trigger, and every RLS policy that referenced `auth.uid()`.
- Plan-based rate limiting (`app/core/rate_limit.py`) is deleted outright — it only made sense with accounts/plans. There's currently no request throttling at all; if this is ever exposed on the open internet rather than run locally/behind your own network, that's worth revisiting (e.g. a simple IP-based limit).
- The frontend has no login page, no session state, no auth-gated redirects — `lib/api.ts` calls the backend with a plain `fetch`, no bearer token.
- PDF storage paths simplified from `{user_id}/{audit_id}/report.pdf` to `{audit_id}/report.pdf`.

## Why FastAPI + Supabase (not Supabase Edge Functions)

FastAPI remains the API/worker layer (needed for Playwright and BeautifulSoup4, which are Python-only and don't run in Supabase's Deno Edge Functions), while Supabase provides Postgres and Storage as the data layer — Auth is no longer part of the picture (see above).

## Other spec deviations (both user-confirmed)

- **AI provider is OpenAI, not Gemini.** The user explicitly asked for this. `services/ai_engine.py` uses `AsyncOpenAI` with Structured Outputs (`response_format: {"type": "json_schema", ...}`) so the model's response is strictly typed and never needs fragile free-text re-parsing.
- **PDF engine is Playwright/Chromium print-to-PDF, not WeasyPrint.** WeasyPrint needs GTK/Pango/Cairo system libraries that were confirmed missing in this Windows dev environment (Phase 2) and would only work once deployed in Docker. Playwright/Chromium was already installed and proven working, so `services/pdf_generator.py` renders the Jinja2-templated report HTML in a headless Chromium page (with a real, locally-vendored Chart.js driving the `<canvas>` charts) and calls `page.pdf()`. This is fully testable in any environment, including this one.

## Directory responsibilities

- `backend/app/core/` — settings, Supabase client factory, SSRF-safe URL validation.
- `backend/app/models/` — Pydantic request/response schemas (API contract).
- `backend/app/db/queries.py` — the only place raw Supabase table calls happen; routes and the worker both call through here.
- `backend/app/api/routes/` — FastAPI route handlers (thin: validate, call `db/queries.py` or enqueue a job, return). `GET /audit/{id}/pdf` mints a fresh Supabase Storage signed URL from `reports.storage_path` on every call rather than trusting a stored URL.
- `backend/app/services/` — the audit + report logic, all real implementations: `crawler.py` (Playwright + BeautifulSoup4 + sitemap/robots discovery), `technical_seo.py`, `onpage_seo.py`, `content_seo.py`, `schema_audit.py`, `security_audit.py`, `mobile_audit.py`, `performance.py` (PageSpeed), `scoring.py`, `ai_engine.py` (OpenAI), `pdf_generator.py` (Jinja2 + Chart.js + Chromium print-to-PDF), and `webhook.py` (optional n8n notification). `report_assets/chart.umd.min.js` is the vendored Chart.js bundle; `app/templates/report.html.jinja` is the report template.
- `backend/app/workers/` — Arq task + worker process entrypoint. `tasks.py:run_audit_job` is the full pipeline orchestrator: crawls (retrying transient failures with backoff via `arq.Retry`), runs the 6 analysis modules concurrently (`asyncio.gather`, mixing native async functions with `asyncio.to_thread` for the sync ones), fetches PageSpeed data (with its own retry/backoff on `429`/`5xx`), computes the weighted score via `scoring.compute_seo_score`, persists everything via `db/queries.py`, generates AI recommendations, generates and uploads the PDF report, then fires the optional webhook. A crawl that exhausts its retries or returns zero pages marks the audit `failed` with `error_message`; a PDF-generation failure is logged but doesn't fail the audit (results/score are already saved).
- `frontend/app/` — Next.js App Router pages. `page.tsx` (landing: URL in, `POST /audit`, redirect to the dashboard), `dashboard/page.tsx` (full results dashboard: polls status, then renders score/chart/sections/AI recommendations/roadmap/PDF download). `frontend/components/dashboard/` holds the dashboard's building blocks (score chart, section cards, recommendations/roadmap panels).

## Audit module output contract

Every `audit_*` function in `services/` returns a dict shaped `{"score": float 0-100, "issues": [...], "passed": [...], ...section-specific detail}`. `run_audit_job` reads `.score` from each to build `scoring.SectionScores`, and persists the whole dict verbatim into `audit_results.data` for that section. `ai_engine.generate_recommendations` consumes exactly that shape (trimmed to score/issues/passed per section to keep the prompt small) and `pdf_generator.build_report_html` consumes the full section dicts plus the AI output to render the report.

## The n8n webhook

`services/webhook.py:notify` — an optional `WEBHOOK_URL`; `run_audit_job` calls it with `audit.completed`/`audit.failed` payloads at both terminal states. No-ops when unset; delivery failures are logged, never fail the audit. Point it at an n8n Webhook-trigger node and any workflow can react to audit outcomes.

## Testing without a live site, live AI key, or Supabase project

`backend/tests/fixture_site.py` serves a small in-memory static site over a real local HTTP server (stdlib `http.server`, random port on `127.0.0.1`), with one deliberately-encoded issue per audit dimension (duplicate title, missing meta description, multiple H1, missing alt text, a 404 link, a redirect, an orphan page reachable only via sitemap.xml). `tests/conftest.py` crawls it once per test session and shares the `CrawlResult` across every audit-module test. `tests/test_worker_pipeline.py` runs the actual `run_audit_job` against it with a small recording fake standing in for the Supabase client, proving the full pipeline — crawl, analysis, AI (skip-path, no key configured), and a real PDF upload — end-to-end without needing real credentials. `tests/test_ai_and_pdf.py` separately asserts the AI skip path and that `render_pdf_bytes` produces a genuine, non-trivial PDF (`%PDF` header, real size) via actual Playwright/Chromium rendering. `tests/test_performance_retry.py`, `test_crawl_retry.py`, and `test_webhook.py` cover the retry/backoff and webhook logic against `httpx.MockTransport`, hand-built arq `ctx` dicts, and a real local HTTP sink, respectively.

## Data model

See `supabase/migrations/0001_init.sql`, `0002_ai_and_storage.sql`, `0003_remove_auth.sql`. One `audits` row per job (no `user_id` — anonymous); one `audit_results` row per section (`overview/technical/onpage/content/schema/security/mobile/performance/ai_recommendations`) keyed by `(audit_id, section)`; one `seo_scores` row per audit with the weighted breakdown; one `reports` row per generated PDF (unique on `audit_id`, upserted on re-runs, stored at `{audit_id}/report.pdf` in the private `reports` Storage bucket); `usage_logs` for a lightweight audit trail (action + metadata, no user attribution).

## Production deployment (`docker-compose.prod.yml`)

Deliberately a **standalone** file, not a `docker-compose.yml` override. Docker Compose's merge rules concatenate (rather than replace) list-valued keys like `ports` across files, so an override layered on top of the dev compose file can't *remove* its exposed Redis port — only a standalone file can guarantee no host port for Redis/backend/worker/frontend. Only `caddy` exposes 80/443; Caddy gets automatic Let's Encrypt HTTPS for two domains (`DOMAIN` -> `frontend:3000`, `API_DOMAIN` -> `backend:8000`, see `Caddyfile`) — chosen over nginx+certbot as the simpler, more turnkey path for a deployment guide (the spec says "nginx/Caddy," either is compliant). The frontend needs `frontend/Dockerfile.prod` (multi-stage `next build`+`next start`) instead of the dev file's `npm run dev`, since `NEXT_PUBLIC_*` values are inlined into the client bundle at build time and must be passed as Docker build args. Full walkthrough: `docs/DEPLOYMENT.md`. Note there's no auth in front of this either — anyone who can reach the domain can run audits; put it behind your own network/VPN or add auth back if that's not acceptable for your deployment.
