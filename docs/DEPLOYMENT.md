# Deployment Guide (VPS)

Deploys the full stack — Redis, FastAPI backend, Arq worker, Next.js frontend, and Caddy for automatic HTTPS — behind two domains on a single VPS using `docker-compose.prod.yml`.

## Prerequisites

- A VPS (2 vCPU / 4GB RAM is comfortable) with Docker + the Docker Compose plugin installed
- Two DNS A records pointing at the VPS's IP: one for the app (e.g. `app.yourdomain.com`) and one for the API (e.g. `api.yourdomain.com`) — Caddy needs both reachable on ports 80/443 to issue Let's Encrypt certificates
- A Supabase project with all three migrations applied (see `docs/INSTALLATION.md`)
- Your OpenAI and Google PageSpeed API keys, if you want those features live

## 1. Get the code onto the server

```bash
git clone <your-repo-url> sanddex
cd sanddex
```

## 2. Configure environment

```bash
cp .env.example .env
```

Fill in everything from `docs/INSTALLATION.md`, plus the two new production-only variables:

```bash
DOMAIN=app.yourdomain.com
API_DOMAIN=api.yourdomain.com
```

Also set `CORS_ORIGINS=https://app.yourdomain.com` so the backend only accepts browser requests from your real frontend domain, and (optional, for the n8n integration point) `WEBHOOK_URL` pointing at an n8n Webhook-trigger node URL if you want audit completion/failure events pushed there.

**Don't forget `NEXT_PUBLIC_SUPABASE_URL` / `NEXT_PUBLIC_SUPABASE_ANON_KEY`.** These get baked into the frontend's JS bundle at *build* time (see `frontend/Dockerfile.prod`'s build args), not read at runtime — if they're blank when you build, login/signup will silently fail in production even though the build itself succeeds. Same Supabase project as `SUPABASE_URL` above, but the public anon key, not the service-role key (Supabase dashboard → Project Settings → API).

**Running an audit doesn't require an account** (anonymous audits by design — see the landing page), **but viewing `/audits`, `/keywords`, and creating an account all go through real Supabase Auth now.** Anyone who can reach `DOMAIN` can still run an audit and view its results by ID without logging in — that part is intentional, not a gap. If you want to restrict *that* too, put the whole app behind your own auth layer (Cloudflare Access, a VPN, etc.); there's nothing built in to gate anonymous audit access specifically.

**If Keyword Research's Google Search Console connect is in use**, three more values need to change from their local-dev (`localhost`) defaults or that feature will 400 in production exactly the way it did in local dev the first time it was set up:
- `GOOGLE_OAUTH_REDIRECT_URI=https://api.yourdomain.com/gsc/callback` — and this **exact** URL must also be added to the OAuth client's "Authorized redirect URIs" list in Google Cloud Console (Credentials page), or Google returns `Error 400: redirect_uri_mismatch`.
- `FRONTEND_URL=https://app.yourdomain.com` — where `/gsc/callback` redirects the browser back to after connecting.
- `CORS_ORIGINS` (above) must already be your real frontend origin, not `localhost`.

## 3. Firewall

Only 22 (SSH), 80, and 443 need to be reachable from the internet — Redis, the backend, the worker, and the frontend are only reachable from inside the Docker network in `docker-compose.prod.yml`.

```bash
ufw allow 22
ufw allow 80
ufw allow 443
ufw enable
```

## 4. Build and start

```bash
docker compose -f docker-compose.prod.yml up -d --build
```

This builds the backend/worker image (Playwright + Chromium included, per `backend/Dockerfile`), builds the frontend's **production** image (`frontend/Dockerfile.prod` — `next build` + `next start`, with `NEXT_PUBLIC_*` baked in at build time from your `.env`), and starts Caddy, which will automatically request Let's Encrypt certificates for `DOMAIN` and `API_DOMAIN` on first boot. Check progress with:

```bash
docker compose -f docker-compose.prod.yml logs -f caddy
```

## 5. Verify

- `https://api.yourdomain.com/health` → `{"status": "ok"}`
- `https://app.yourdomain.com` → the landing page, served over HTTPS with a valid certificate
- Enter a URL and run an audit, confirm it completes and the dashboard renders

## 6. Redeploying after changes

```bash
git pull
docker compose -f docker-compose.prod.yml up -d --build
```

`restart: unless-stopped` on every service (plus `systemctl enable docker` on the host, usually already the default) means the stack comes back up automatically after a VPS reboot.

## Operational notes

- **No rate limiting**: there's no accounts system to key a quota off of, so nothing throttles audit creation. Consider adding a simple IP-based limit at the Caddy layer if this is internet-facing.
- **Retries**: transient crawl failures are retried by the Arq worker with exponential backoff (`WorkerSettings.max_tries`); PageSpeed calls retry on `429`/`5xx` before falling back gracefully.
- **Worker resilience (why an audit should never get stuck)**: this used to be a real failure mode — the worker's Redis connection would time out against a hosted/serverless Redis (e.g. Upstash's free tier), crash the whole process, and nothing brought it back, leaving audits stuck at "pending"/"crawling" forever with no error surfaced anywhere. Two layers now guard against this: (1) `app/core/redis_settings.py` gives the worker's Redis connection a real timeout/retry policy instead of arq's 1-second default, so a transient blip no longer kills the process at all; (2) if the worker process dies anyway (OOM-kill, host issue, an unanticipated bug), `restart: unless-stopped` on the `worker` service brings it straight back up — arq's queue is durable in Redis, so any job that was in flight is simply picked up again. Outside Docker (e.g. running the worker directly on a VPS or locally), `backend/scripts/run_worker_supervised.py` does the equivalent job: it launches the worker as a child process and restarts it with backoff if it ever exits non-zero. Separately, `app/workers/tasks.py` wraps the whole analysis/scoring/AI phase in a catch-all that marks the audit `failed` (with a reason) on any unexpected exception or on arq's own `job_timeout` cancellation, so a bug in one analysis module can no longer leave an audit hanging either — worst case the user sees "failed", never an infinite spinner.
- **Logs**: every service logs via the `json-file` driver with rotation caps (`max-size: 10m`, `max-file: 3`) so disk usage stays bounded. To ship logs off-box, point a sidecar (Vector, Promtail, etc.) at Docker's log files or switch the `logging.driver` — that wiring isn't included here, this just keeps logs from growing unbounded in the meantime.
- **Resource limits**: `deploy.resources.limits` (cpus/memory) are set per service. These are honored by `docker compose up` directly (Compose Specification), not just in Swarm mode. Adjust for your VPS size.
- **Not covered here**: multi-server/HA deployment, blue-green deploys, automated backups of the Supabase project (that's on Supabase's side), and secrets management beyond a plain `.env` file — reasonable next steps if this goes from a single-VPS deployment to something larger.

## Note on this guide

This was written and the compose/YAML files were syntax-validated in a sandbox without a Docker daemon available, so an actual `docker compose build`/`up` run of `docker-compose.prod.yml` hasn't been executed end-to-end — same caveat noted for the base `docker-compose.yml` back in Phase 1. The individual pieces (backend Dockerfile, Playwright/Chromium install, frontend production build) have each been verified in isolation.
