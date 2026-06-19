# JobPilot — root Makefile.
# All compose commands go through infra/compose/docker-compose.dev.yml.

COMPOSE_DEV  := docker compose -f infra/compose/docker-compose.dev.yml
COMPOSE_PROD := $(COMPOSE_DEV) -f infra/compose/docker-compose.prod.yml
COMPOSE_DBG  := $(COMPOSE_DEV) -f infra/compose/docker-compose.debug.yml
COMPOSE_FULL := $(COMPOSE_PROD) -f infra/compose/docker-compose.debug.yml

.PHONY: init up up-exposed up-debug up-full down ps logs logs-api logs-front \
        migrate migration test lint lint-fix shell-api shell-db

## ── First-time setup ───────────────────────────────────────────────────
init:
	@if [ ! -f .env ]; then cp .env.example .env; echo ".env created — edit secrets before running"; \
	else echo ".env already exists, skipping"; fi

## ── Dev stack ──────────────────────────────────────────────────────────
up:
	$(COMPOSE_DEV) up --build

up-exposed:
	$(COMPOSE_DEV) up --build -d
	@echo "Postgres  → localhost:5432"
	@echo "Redis     → localhost:6379"
	@echo "RabbitMQ  → localhost:15672  (management)"
	@echo "MinIO     → localhost:9001   (console)"

up-debug:
	$(COMPOSE_DBG) up --build

up-full:
	$(COMPOSE_FULL) up --build

## ── Stop / status ──────────────────────────────────────────────────────
down:
	$(COMPOSE_DEV) down

ps:
	$(COMPOSE_DEV) ps

## ── Logs ───────────────────────────────────────────────────────────────
logs:
	$(COMPOSE_DEV) logs -f

logs-api:
	$(COMPOSE_DEV) logs -f api

logs-front:
	$(COMPOSE_DEV) logs -f frontend

## ── Database / migrations ──────────────────────────────────────────────
migrate:
	$(COMPOSE_DEV) exec api alembic upgrade head

# Usage: make migration m="add_users"
migration:
	$(COMPOSE_DEV) exec api alembic revision --autogenerate -m "$(m)"

## ── Tests & lint ───────────────────────────────────────────────────────
test:
	$(COMPOSE_DEV) exec api pytest -v --tb=short

lint:
	$(COMPOSE_DEV) exec api ruff check src/ tests/

lint-fix:
	$(COMPOSE_DEV) exec api ruff check --fix src/ tests/

## ── Shells ─────────────────────────────────────────────────────────────
shell-api:
	$(COMPOSE_DEV) exec api sh

shell-db:
	$(COMPOSE_DEV) exec postgres psql -U jobpilot -d jobpilot
