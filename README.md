# Sanddex SEO Auditor

AI-powered SEO audit tool. No accounts, no sign-in — plug in a website URL and get a crawl, a full technical/on-page/content/schema/security/mobile/performance audit, an AI-generated 30/60/90-day roadmap, and a branded PDF report.

**Status: all 5 build phases done, plus authentication fully removed afterward** at the user's request — the tool is single-tenant/anonymous by design now. Real crawl + 7-category audit engine, AI recommendations + PDF report generation, a results dashboard, and production hardening (retry/backoff, an n8n webhook hook, a VPS deployment guide) are all working end-to-end, covered by 25 passing backend tests. See [docs/ROADMAP.md](docs/ROADMAP.md) for the full phase-by-phase breakdown, including deliberate deviations from the original spec (OpenAI instead of Gemini, Playwright/Chromium print-to-PDF instead of WeasyPrint, and the auth removal) and why.

## Tech Stack

- **Frontend**: Next.js 15, TypeScript, Tailwind CSS, shadcn-style UI components
- **Backend**: FastAPI, Python 3.12
- **Database / Storage**: Supabase (Postgres, Storage — no Auth; there are no accounts)
- **AI**: OpenAI (`gpt-4o-mini` by default, configurable)
- **Crawling**: Playwright + BeautifulSoup4
- **Performance**: Google PageSpeed Insights API
- **PDF**: Playwright/Chromium print-to-PDF, with Chart.js-rendered charts baked into the printed page (see `docs/ROADMAP.md` for why this replaced WeasyPrint)
- **Job queue**: Arq + Redis
- **Deployment**: Docker / docker-compose

## Quick Start

See [docs/INSTALLATION.md](docs/INSTALLATION.md) for full setup. tl;dr:

```bash
cp .env.example .env   # fill in Supabase/OpenAI/PageSpeed keys
docker compose up --build
```

- Backend API: http://localhost:8000 (docs at `/docs`)
- Frontend: http://localhost:3000

## Project Structure

```
.
├── backend/        # FastAPI app, Arq worker, audit services
├── frontend/        # Next.js UI (landing page + results dashboard)
├── supabase/         # SQL migrations
├── docker-compose.prod.yml, Caddyfile  # production stack (docs/DEPLOYMENT.md)
└── docs/             # Installation, architecture, roadmap, deployment
```

See [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) for how the pieces fit together, and [docs/DEPLOYMENT.md](docs/DEPLOYMENT.md) to put it on a VPS. Note there's no authentication anywhere in the app — see the deployment guide for how to gate access if you expose it publicly.
