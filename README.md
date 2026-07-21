# News Site Skeleton

Python FastAPI + Jinja news site with Postgres, Redis, and Docker Compose. Pipeline stubs produce sample AI/ML stories on a 2-hour cadence. Last 3 days are public; older content requires a Hugging Face OAuth stub session.

## Quick start

```bash
cp .env.example .env
docker compose up --build
```

Open [http://localhost:8000](http://localhost:8000).

On startup the web service runs migrations, seeds sample data if empty, and serves the app.

## Without Docker

```bash
# Postgres + Redis must be running locally
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
# point DATABASE_URL / REDIS_URL at localhost
alembic upgrade head
python -m app.seed.run
uvicorn app.main:app --reload
```

## Manual pipeline

```bash
curl -X POST http://localhost:8000/api/admin/run-pipeline
```

Or with `PIPELINE_ENABLED=true`, APScheduler runs `pipeline.run.run_cycle()` every 2 hours.

## Replication checklist

| Area | Status |
|------|--------|
| Postgres schema (accounts, posts, clusters, articles, entities, excerpts, users) | **Real** via SQLAlchemy + Alembic |
| Redis TL;DR + trending keys | **Real** (`tldr:latest`, `trending:topics`, `trending:models`) |
| X API crawler | **Stub** — sample posts; real client when `X_BEARER_TOKEN` set (still sample-backed interface) |
| Web scraper | **Stub** — 1–2 hardcoded release notes |
| Clustering / investigate / generate / rank | **Stubs** — keyword overlap + template generation (swap for embeddings / HF later) |
| JSON API + 3-day public window | **Real** |
| HF OAuth | **Stub** — mock session in dev without credentials; real OAuth flow when `HF_CLIENT_ID` / `HF_CLIENT_SECRET` set |
| Jinja frontend | **Real** — home, article, trending, login, archive |
| Production deploy / rate limits / Transformers | **Out of scope** |

## API

- `GET /api/tldr`
- `GET /api/articles?limit=&offset=`
- `GET /api/articles/{slug}`
- `GET /api/trending`
- `POST /api/admin/run-pipeline`

## Pages

- `/` — TL;DR + recent articles
- `/article/{slug}` — full article + excerpts
- `/trending` — topics and models
- `/login` — HF sign-in (stub or OAuth)
- `/archive` — older articles (gated)

## Config

See `.env.example` for `DATABASE_URL`, `REDIS_URL`, `X_BEARER_TOKEN`, `HF_*`, `PIPELINE_ENABLED`, `SESSION_SECRET`, `PUBLIC_WINDOW_DAYS`.
