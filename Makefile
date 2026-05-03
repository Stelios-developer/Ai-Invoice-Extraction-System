.PHONY: up down build seed test lint backend-shell db-shell

# ── Docker ────────────────────────────────────────────────────────────────────
up:
	docker compose up --build

down:
	docker compose down

build:
	docker compose build

seed:
	docker compose run --rm seed

logs:
	docker compose logs -f backend

# ── Local development (without Docker) ───────────────────────────────────────
backend-install:
	cd backend && pip install -r requirements.txt

backend-dev:
	cd backend && USE_SQLITE=1 AUTO_CREATE_TABLES=1 uvicorn app.main:app --reload --port 8000

backend-seed-local:
	cd backend && USE_SQLITE=1 python -m app.db.seed

frontend-install:
	cd frontend && npm install

frontend-dev:
	cd frontend && npm run dev

# ── Migrations ────────────────────────────────────────────────────────────────
migrate:
	cd backend && alembic upgrade head

migrate-create:
	cd backend && alembic revision --autogenerate -m "$(msg)"

# ── Tests ─────────────────────────────────────────────────────────────────────
test:
	cd backend && pytest -q

test-v:
	cd backend && pytest -v

# ── Database shells ───────────────────────────────────────────────────────────
db-shell:
	docker compose exec postgres psql -U postgres -d invoice_db

backend-shell:
	docker compose exec backend /bin/bash
