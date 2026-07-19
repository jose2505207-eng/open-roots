VENV := .venv
PIP := $(VENV)/bin/pip
PYTEST := $(VENV)/bin/pytest
RUFF := $(VENV)/bin/ruff
MYPY := $(VENV)/bin/mypy

PY_SRC := apps/api/src apps/worker/src packages/module-sdk/src

.PHONY: setup dev dev-web stop logs test lint format typecheck migrate seed module-check

setup: ## Install backend (venv + editable) and frontend (npm) dependencies
	python3 -m venv $(VENV)
	$(PIP) install --quiet --upgrade pip
	$(PIP) install --quiet -e "apps/api[dev]" -e "apps/worker[dev]" -e "packages/module-sdk[dev]"
	cd apps/web && npm install --no-fund --no-audit

dev: ## Start local infrastructure + api + worker
	docker compose up -d --build

dev-web: ## Start the frontend dev server on the host
	cd apps/web && npm run dev

stop:
	docker compose down

logs:
	docker compose logs -f --tail=100

test:
	$(PYTEST)

lint:
	$(RUFF) check .
	$(RUFF) format --check .

format:
	$(RUFF) format .
	$(RUFF) check --fix .

typecheck:
	$(MYPY) $(PY_SRC)

migrate: ## Database migrations (Alembic) — lands in Phase 2
	@echo "Not implemented yet: Alembic migrations arrive in Phase 2 (see docs/architecture/implementation-checklist.md)"; exit 1

seed: ## Development seed data — lands in Phase 2
	@echo "Not implemented yet: seed data arrives in Phase 2"; exit 1

module-check: ## Module boundary guardrails — lands in Phase 3
	@echo "Not implemented yet: module-check arrives in Phase 3"; exit 1
