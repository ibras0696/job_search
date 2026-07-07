# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## What this is

JobPilot — a job-search automation platform. A user connects their job-board API keys (hh.ru, etc.) and LLM keys through the UI, then the system searches vacancies, scores them against the user's resume, generates cover letters with AI, and submits applications (real `POST https://api.hh.ru/negotiations`). Product UI and most docs are in **Russian** — keep user-facing strings localized to match.

Monorepo: `backend/` (FastAPI, Python 3.12), `frontend/` (React + Vite + TS), `infra/` (docker compose stack).

`CONVENTIONS.md` is the binding code standard (in Russian); the architecture rules below summarize it. `TZ.md` is the full spec; sections are cited in code as `TZ §N`. `PROJECT_STATUS.md` / `PROGRESS.md` track what is real vs. stubbed.

## Commands

Everything runs through the dev docker-compose stack via the root `Makefile` (services: api, worker, beat, frontend, postgres, redis, rabbitmq, minio).

```
make init        # create .env from .env.example (edit secrets before first run)
make up          # build + run full dev stack (foreground)
make up-exposed  # same, detached, with ports published to localhost
make down        # stop stack
make logs-api    # follow a single service's logs (also logs, logs-front)

make migrate              # alembic upgrade head (inside api container)
make migration m="msg"    # autogenerate a new revision
make test                 # pytest -v --tb=short (inside api container)
make lint / lint-fix      # ruff check src/ tests/  (--fix variant)
make shell-api / shell-db # sh in api / psql in postgres
```

Backend directly (from `backend/`, requires running Postgres + env vars; see CI env in `.github/workflows/ci.yml`):
```
pip install ".[dev]"
ruff check src/ tests/
pytest -v --tb=short
pytest src/modules/ai/tests/test_ai_flow.py::test_name   # single test
```
Tests use a **real** PostgreSQL: `backend/conftest.py` creates a fresh uuid-suffixed database per session, runs Alembic migrations against it, and truncates tables between tests. External APIs (hh, LLM) are mocked only at the adapter boundary.

Frontend (from `frontend/`):
```
npm run dev        # vite dev server (:5173, proxies /api to api container)
npm run build      # tsc -b && vite build
npm run lint       # eslint
npm run typecheck  # tsc --noEmit
npx playwright test            # e2e in frontend/e2e/ — needs the dev stack running
```

## Backend architecture

Strict one-directional layering per module, dependency arrow points **down only**:

```
routes → service (application) → domain (business) → repository → models (ORM)
schemas (Pydantic) sit at the routes ↔ service boundary
```

- **routes.py** — HTTP only: parse request, call service, return `ApiResponse[T]`. No business logic, no SQL.
- **schemas.py** — Pydantic request/response models; format validation only.
- **service.py** / **services/** — orchestrate a use-case (call domain + repository + external adapters; own the transaction via `UnitOfWork`). Answers *"in what order?"*. No pure business rules, no SQL.
- **domain/** — pure business rules, no I/O (e.g. match scoring, 152-ФЗ consent validity, apply limits). Answers *"what rule?"*. Unit-testable without DB or network.
- **repository.py** — SQLAlchemy queries only.
- **models.py** — ORM models extending `BaseDBModel`.

Each domain module lives under `backend/src/modules/<name>/` (ai, analytics, applications, auth, autopilot, chat, compliance, credentials, interview, notifications, resumes, search, sources, superadmin, users) and owns its own router. `src/router.py` aggregates all module routers under `/api/v1`. `src/main.py` is the app factory; middleware order matters (see its docstring) and some middleware (rate limit, security headers) is **prod-only** because `BaseHTTPMiddleware` corrupts POST bodies in dev.

Shared layers: `src/common/` (`base_model`, `encryption`, `exceptions`, `metrics`, `schemas`), `src/infrastructure/` (`database`, `redis_client`, `uow`, `celery_app`/`celery_base`), `src/config.py` + `src/config_contract.py`.

### Key cross-cutting patterns

- **Response envelope:** every endpoint returns `ApiResponse[T]` = `{ok, data, error, meta}`.
- **Errors:** raise typed exceptions (`NotFoundError`→404, `ConflictError`→409, `ForbiddenError`→403, `UnauthorizedError`→401, `BadRequestError`→400). Never raise raw `HTTPException` from services. Handlers registered in `common/exceptions.py`.
- **Adapter/registry extensibility (OCP):** new job source or AI provider = a new adapter file + registry entry, no core changes.
  - Sources implement the `SourceConnector` contract in `modules/sources/connectors/` (`base.py`, `hh.py`, `remoteok.py`, `registry.py`).
  - LLM providers implement `LLMProvider` in `modules/ai/llm/`. Most providers (OpenAI, DeepSeek, Timeweb, local) are OpenAI-compatible → one `openai_compatible` adapter; Anthropic/Claude is separate.
- **Secrets:** infra/code secrets (DB DSN, `SECRET_ENCRYPTION_KEY`, JWT) live in `.env`. **Job-board tokens and LLM API keys are stored encrypted in the DB and entered via the UI** — never in env or code, and tokens are encrypted (never hashed, since they must be read back).
- **API contracts** are mirrored in `docs/api/*.md` as the source of truth for the frontend.
- **Migrations:** Alembic files named `NNNN_YYYYMMDD_HHMM_<slug>.py` in `backend/alembic/versions/`.

## Frontend architecture

`frontend/src/`: `pages/` (thin route screens), `features/`, `components/` (+ `ui/` primitives), `layouts/`, `lib/api/` (per-domain client) + `lib/hooks/` (TanStack Query), `contexts/` (Auth, Theme, Device), `i18n/`.

- **One codebase, two UI layers:** `useDevice()` selects `DesktopLayout` vs `MobileLayout`. Business hooks and the API layer are shared (DRY); the mobile layer is a real mobile UX, not a squeezed desktop. Stack: React Router, TanStack Query, axios, Phosphor icons.
- Strict typing — `any` is banned. Keep API types in sync with `docs/api/`.

## Conventions that fail review

File > ~300 lines or function > ~50 lines → split (`service.py` grows into `services/<use-case>.py`; one adapter = one file). Tests are **scenario/integration tests** through multiple layers against a real DB (e.g. connect key → search → AI cover letter → apply → funnel update), not many tiny per-function unit tests; unit tests are reserved for branchy domain logic. No business logic in routes or models, no SQL outside repositories, no external API call bypassing an adapter, no batch `# noqa`/type suppression or hardcoded workarounds.

Do not edit files under `dont_touch_style_docs/`.
