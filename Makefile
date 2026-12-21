SHELL := /bin/bash
.DEFAULT_GOAL := help

ROOT_DIR := $(patsubst %/,%,$(dir $(abspath $(lastword $(MAKEFILE_LIST)))))
BACKEND_DIR := $(ROOT_DIR)/backend
FRONTEND_DIR := $(ROOT_DIR)/frontend
VENV_PYTHON := $(BACKEND_DIR)/.venv/bin/python
ALEMBIC := $(BACKEND_DIR)/.venv/bin/alembic
PYTEST := $(BACKEND_DIR)/.venv/bin/pytest
RUFF := $(BACKEND_DIR)/.venv/bin/ruff

BACKEND_HOST ?= 127.0.0.1
BACKEND_PORT ?= 8000
FRONTEND_HOST ?= localhost
FRONTEND_PORT ?= 5173

.PHONY: help setup backend frontend dev stop migrate migrate-test test test-backend test-frontend lint typecheck build clean

help: ## Show available commands
	@printf 'CIRCUIT development commands:\n\n'
	@awk 'BEGIN {FS = ":.*## "} /^[a-zA-Z_-]+:.*## / {printf "  \033[1;32m%-14s\033[0m %s\n", $$1, $$2}' $(MAKEFILE_LIST)
	@printf '\nOverride hosts/ports for foreground targets, e.g. make backend BACKEND_PORT=8001\n'

setup: ## Install macOS prerequisites, create databases, install dependencies, migrate
	./scripts/setup_macos.sh

backend: ## Run the FastAPI backend in the foreground with reload
	cd $(BACKEND_DIR) && $(VENV_PYTHON) -m uvicorn app.main:app --reload --host $(BACKEND_HOST) --port $(BACKEND_PORT)

frontend: ## Run the Vite frontend in the foreground
	cd $(FRONTEND_DIR) && npm run dev -- --host $(FRONTEND_HOST) --port $(FRONTEND_PORT) --strictPort

dev: ## Start backend and frontend in the background with readiness checks
	./scripts/start_dev.sh

stop: ## Stop background development services
	./scripts/stop_dev.sh

migrate: ## Apply Alembic migrations to the development database
	cd $(BACKEND_DIR) && $(ALEMBIC) upgrade head

migrate-test: ## Apply Alembic migrations to the isolated test database
	cd $(BACKEND_DIR) && TEST_DATABASE_URL="$$(sed -n 's/^TEST_DATABASE_URL=//p' .env)" DATABASE_URL="$$(sed -n 's/^TEST_DATABASE_URL=//p' .env)" $(ALEMBIC) upgrade head

test: test-backend test-frontend ## Run backend and frontend test suites

test-backend: ## Run backend tests against the isolated test database
	cd $(BACKEND_DIR) && $(PYTEST) -q

test-frontend: ## Run frontend Vitest tests
	cd $(FRONTEND_DIR) && npm run test

lint: ## Run Ruff and ESLint plus format checks
	cd $(BACKEND_DIR) && $(RUFF) check . && $(RUFF) format --check .
	cd $(FRONTEND_DIR) && npm run lint

typecheck: ## Run strict TypeScript type checking
	cd $(FRONTEND_DIR) && npm run typecheck

build: ## Compile backend modules and build the production frontend
	cd $(BACKEND_DIR) && $(VENV_PYTHON) -m compileall -q app
	cd $(FRONTEND_DIR) && npm run build

clean: ## Remove local build/test caches and runtime logs (keeps node_modules and .venv)
	rm -rf $(FRONTEND_DIR)/dist $(FRONTEND_DIR)/coverage $(FRONTEND_DIR)/.vite
	rm -rf $(BACKEND_DIR)/.pytest_cache $(BACKEND_DIR)/.ruff_cache $(ROOT_DIR)/.run
	find $(BACKEND_DIR)/app -type d -name __pycache__ -prune -exec rm -rf {} +
