# Roadmap

## Phase 1 — Scaffold + DB schema + backend skeleton (this session)

**Real / working:**
- Full repo structure (backend, frontend, supabase, docs)
- Supabase migration: 6 tables, RLS policies, indexes, `auth.users` sync trigger
- FastAPI app with real DB-backed routes: `POST /audit`, `GET /audit/{id}`, `/status`, `/results`, `/pdf`
- Supabase JWT auth dependency (real verification, not a stub)
- SSRF-safe URL validation before any audit is queued
- Arq + Redis job queue wired end-to-end (enqueue -> worker picks up -> status transitions -> writes back to Supabase)
- Weighted scoring engine (`services/scoring.py`) — fully implemented per spec weights
- Next.js landing page that really calls `POST /audit`, and a dashboard placeholder that polls real status
- Docker Compose for redis/backend/worker/frontend

**Stubbed (raises `NotImplementedError`, ready for Phase 2/3 to fill in):**
- `services/crawler.py`, `technical_seo.py`, `onpage_seo.py`, `content_seo.py`, `schema_audit.py`, `security_audit.py`, `mobile_audit.py`, `performance.py`, `ai_engine.py`, `pdf_generator.py`

## Phase 2 — Audit engine (done, verified)

**Real / working:**
- Playwright + BeautifulSoup4 crawler (`services/crawler.py`): bounded BFS crawl, robots.txt + XML sitemap (incl. sitemap-index) discovery, redirect-chain tracking, internal/external link extraction
- Technical SEO (`technical_seo.py`): robots.txt / sitemap status, canonical missing/duplicate detection, redirect chains/loops, concurrent broken-link checking, URL structure scoring
- On-page SEO (`onpage_seo.py`): title/meta-description missing/duplicate/length, H1/heading hierarchy, image alt text, internal link depth + orphan-page detection
- Content SEO + EEAT (`content_seo.py`): word count, Flesch reading ease, keyword density, shingle-based duplicate content detection, About/Contact/Privacy/author signal detection
- Schema.org detection (`schema_audit.py`): JSON-LD + microdata parsing for Organization/LocalBusiness/Article/FAQ/Product/Breadcrumb
- Security audit (`security_audit.py`): real TLS handshake for cert validity/expiry, HSTS/CSP/X-Frame-Options/etc. header checks
- Mobile audit (`mobile_audit.py`): viewport meta tag validation + a live mobile-viewport Playwright pass for horizontal overflow and tap-target sizing
- Performance (`performance.py`): real Google PageSpeed Insights API integration (desktop + mobile); degrades to a neutral "skipped" result when no API key is configured, rather than failing the audit
- `workers/tasks.py:run_audit_job` now runs the real pipeline (crawl -> 6 analysis modules concurrently -> PageSpeed -> weighted score -> persist), replacing the Phase 1 placeholder sleeps

**Verified**: 15 passing tests (`backend/tests/`) including a full end-to-end run of `run_audit_job` against a local fixture site (real Playwright crawl, real analysis, real scoring) with a recording fake in place of Supabase — every audit dimension was proven to detect the specific issue it was designed to catch (duplicate titles, missing meta description, multiple H1, missing alt text, broken links, redirect chains, orphan pages, EEAT signals, schema types, missing security headers, mobile viewport).

**Known gap**: the "Website Overview" section from the original spec (domain age, CMS detection, hosting provider, IP address, indexed-page count) was not part of the approved Phase 2 scope and is not yet implemented — `audit_results.section = 'overview'` is reserved in the schema for it. Also note: this environment's default Python (3.14) lacks prebuilt wheels for `lxml`/`playwright`'s `greenlet` dependency; development was done under Python 3.12 (installed via `py install 3.12`) as the spec requires — see `docs/INSTALLATION.md`.

## Phase 3 — AI + PDF (done, verified)

Two deviations from the original spec, both explicitly requested/confirmed by the user this session:
- **AI provider is OpenAI (`gpt-4o-mini`), not Gemini** — user asked for this switch. `OPENAI_MODEL` is configurable.
- **PDF engine is Playwright/Chromium print-to-PDF, not WeasyPrint** — WeasyPrint needs GTK/Pango/Cairo system libraries that aren't available in this Windows dev environment (confirmed failing on import in Phase 2) and would only work once deployed in Docker. Playwright/Chromium was already installed and proven working. This also strengthens the Chart.js requirement: charts render for real via a locally-vendored Chart.js bundle inside the headless page before printing, rather than needing a screenshot workaround.

**Real / working:**
- `services/ai_engine.py`: OpenAI Structured Outputs (`response_format: json_schema`) — a strictly-typed payload of `high_priority`/`medium_priority`/`low_priority` fixes (issue, explanation, fix, estimated impact) and a `roadmap_30_day`/`60_day`/`90_day` plan (task, impact, difficulty, expected result), plus a summary. Degrades to an empty/`skipped: true` result without a live failure when `OPENAI_API_KEY` isn't configured (same pattern as `performance.fetch_pagespeed`).
- `services/pdf_generator.py`: Jinja2-templated (`app/templates/report.html.jinja`) Sanddex-branded report — cover page, executive summary, one section per audit category, recommendations, 30/60/90 roadmap, final score — with a real Chart.js bar chart of category scores (`app/services/report_assets/chart.umd.min.js`, vendored locally, no CDN call at render time). Printed to PDF via headless Chromium (`page.pdf()`), uploaded to a private Supabase Storage `reports` bucket at `{user_id}/{audit_id}/report.pdf`, `reports` row upserted.
- New `audit_results` section: `'ai_recommendations'` (migration `0002_ai_and_storage.sql`, which also creates the `reports` storage bucket + RLS policy and adds a `UNIQUE` constraint on `reports.audit_id` for idempotent upserts).
- `workers/tasks.py:run_audit_job` now runs AI recommendations and PDF generation after scoring; a PDF failure is logged but doesn't fail the whole audit (results/score are already persisted).
- `GET /audit/{id}/pdf` now mints a fresh signed URL from `storage_path` at request time instead of trusting a stored (and previously never-actually-populated) `pdf_url`.

**Verified**: 18 passing tests total (3 new: AI skip-path, HTML template rendering, and a genuine Playwright-rendered PDF asserted to start with `%PDF` and exceed 1KB). The full `run_audit_job` pipeline test now also asserts an `ai_recommendations` section, a real PDF upload (>1KB) to the `reports` bucket at the expected `{user_id}/{audit_id}/report.pdf` path, and a matching `reports` row — all without any live OpenAI key or real Supabase project, since PDF generation needs no external network access at all (Chart.js is vendored, not CDN-loaded).

## Phase 4 — Dashboard + Auth (done, verified)

**Real / working:**
- `lib/auth-context.tsx`: client-side `AuthProvider`/`useAuth()` tracking the Supabase session via `onAuthStateChange`; no `@supabase/ssr`/cookies/middleware (see `docs/ARCHITECTURE.md` for why that's an acceptable simplification here).
- `app/login/page.tsx`: real sign-in/sign-up form (`supabase.auth.signInWithPassword` / `signUp`), toggles between modes.
- `app/page.tsx`: now requires a session before calling `POST /audit` — redirects to `/login` otherwise.
- `app/dashboard/page.tsx`: full rebuild. Polls `/status` while the audit runs, then fetches `/results` and `/pdf` once complete, handles the `failed` status with `error_message`. Renders score/grade, a real client-side Chart.js bar chart of the 6 weighted category scores, issue/passed/critical counts, a critical-issues list (client-side heuristic: issues from any section scoring below 60 — see `lib/dashboard-utils.ts`), one card per audit section, the AI recommendations panel (tiered fix lists), the 30/60/90 roadmap panel, and a PDF download button using the freshly-signed URL from the backend.
- New primitives: `components/ui/badge.tsx`, `progress.tsx`; new dashboard components under `components/dashboard/`.

**Verified**: `npm run build` passes (type-check + production build, all 4 routes statically generated). Playwright screenshots at 1280px and 390px viewports confirm every dashboard element renders (score chart, critical issues, all 7 section cards, recommendations, roadmap, PDF button) with zero horizontal overflow at either width, using a fetch-mocked `/results` response (the real response shape, contract-tested in Phases 1-3) and a synthesized Supabase session in `localStorage`. Also verified: an unauthenticated visit to `/dashboard` redirects to `/login`, and the landing page correctly shows/hides the sign-in prompt based on auth state.

**Known gap**: there's still no live Supabase project in this environment, so the actual sign-in/sign-up network round-trip and a real browser-driven audit run (URL entry -> login -> polling -> real results) are untested here — only component rendering against realistic mocked data and the build/type-check bar. A cookie-based SSR auth upgrade (`@supabase/ssr` + `middleware.ts`) is deferred to Phase 5 if stronger route protection is needed later.

## Phase 5 — Production hardening (done, verified)

**Real / working:**
- Rate limiting (`app/core/rate_limit.py`): Redis-backed, plan-aware daily audit quota, reusing the `POST /audit` route's existing Arq Redis connection rather than opening a second one. Limits configurable via `RATE_LIMIT_FREE`/`_PRO`/`_AGENCY`, read from the `users.plan` column (present since the Phase 1 migration, unused until now). Returns `429` before an audit row is even created. Also, `usage_logs` (also unused since Phase 1) now gets a row per audit start via `log_usage`.
- Retry/backoff: `workers/tasks.py` retries transient crawl failures via `arq.Retry` with exponential backoff, up to `WorkerSettings.max_tries` (3), before marking an audit permanently `failed`. `services/performance.py`'s PageSpeed calls retry on `429`/`5xx` (2 retries, exponential backoff) before falling back to the existing graceful "skipped" result.
- n8n integration point: `services/webhook.py` — optional `WEBHOOK_URL`; `run_audit_job` POSTs `{event, audit_id, url, ...}` to it on both `audit.completed` and `audit.failed`. No-ops when unset; a delivery failure is logged, never fails the audit.
- Production docker-compose overlay: standalone `docker-compose.prod.yml` (not a merge-override — see `docs/ARCHITECTURE.md` for why) with no exposed Redis/backend/worker/frontend ports (only Caddy's 80/443), `restart: unless-stopped`, `deploy.resources.limits` per service, and rotation-capped `json-file` logging. New `frontend/Dockerfile.prod` (multi-stage `next build` + `next start`, replacing the dev server the base compose file uses) and a `Caddyfile` for automatic HTTPS across two domains (`DOMAIN` for the frontend, `API_DOMAIN` for the backend).
- `docs/DEPLOYMENT.md`: end-to-end VPS deployment guide (DNS, firewall, build/start, verification, redeploys, operational notes).

**Verified**: 30 passing tests total (12 new: rate limiter logic against `fakeredis` — under/at/over quota, per-plan limits, per-user isolation, unknown-plan fallback; webhook delivery against a real local HTTP sink, plus its no-op and failure-swallowing paths; PageSpeed retry-then-succeed and retry-then-give-up against `httpx.MockTransport`; crawl retry-then-`Retry` and retry-exhausted-then-`failed`, called directly with hand-built `ctx` dicts the way arq itself would). Both `docker-compose.yml` and `docker-compose.prod.yml` YAML-parse correctly.

**Known gap**: no Docker daemon in this sandbox, so `docker compose -f docker-compose.prod.yml up --build` itself hasn't been run end-to-end — same caveat as the base compose file since Phase 1. The individual pieces (backend image, Playwright/Chromium, frontend production build) have each been verified in isolation across earlier phases.

## Post-Phase-5 — Authentication removed entirely

The user tried the running app and was explicit: no sign-in/accounts, just plug in a URL. Everything Phase 4 built around Supabase Auth (login page, session-gated routes, per-user JWT checks) and everything Phase 5 built around it (plan-based rate limiting) was removed, not just disabled:

- `app/api/routes/audit.py` — every route is now public, no `Depends(get_current_user)` anywhere. `app/core/security.py` and `app/core/rate_limit.py` are deleted files.
- `supabase/migrations/0003_remove_auth.sql` — drops `audits.user_id`/`usage_logs.user_id`, `public.users`, its `auth.users` sync trigger, and every RLS policy that referenced a user.
- `services/pdf_generator.py` — Storage path simplified from `{user_id}/{audit_id}/report.pdf` to `{audit_id}/report.pdf`.
- Frontend: `app/login/page.tsx`, `lib/auth-context.tsx`, `lib/supabaseClient.ts` deleted; `@supabase/supabase-js` removed from `package.json`; `components/nav.tsx` is now a static brand header; the landing page and dashboard have no auth checks or redirects left.
- `RATE_LIMIT_*` env vars and settings removed. There is currently **no request throttling at all** — worth revisiting with something simpler (e.g. IP-based) if this is ever exposed on the open internet rather than run locally/behind a private network.

**Verified**: full backend `pytest` suite (25 tests — dropped `test_rate_limit.py`, the feature is gone; updated `test_worker_pipeline.py`'s recording fake to match the no-`user_id` schema and the new PDF path) passes. `npm run build` passes with `@supabase/supabase-js` gone and no dangling imports. Confirmed live: `POST /audit` with no `Authorization` header no longer 401s (it now fails only for lack of a configured Supabase project in this sandbox — a real infra gap, not an auth gate); Playwright confirmed the landing page has no sign-in UI, `/login` is a genuine 404, and `/dashboard` no longer redirects anywhere.
