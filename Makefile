# ---------------------------------------------------------------------------
# CSMS — Makefile tiện ích build & kiểm tra
#
# Dùng cho môi trường Linux/macOS hoặc Git Bash (có GNU Make).
# Trên Windows không có `make`, hãy dùng: .\scripts\build.ps1
# ---------------------------------------------------------------------------

SHELL := /bin/sh

COMPOSE      := docker compose
PYTHON       ?= python3
VENV         := .venv
VENV_PY      := $(VENV)/bin/python
BACKEND_DIR  := backend
FRONTEND_DIR := frontend/app
NODE         ?= node

.PHONY: help all backend frontend verify docker clean logs ps test-api

help: ## Hiển thị danh sách target
	@echo "CSMS — các lệnh build & kiểm tra:"
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) \
		| awk 'BEGIN {FS = ":.*?## "}; {printf "  \033[36m%-12s\033[0m %s\n", $$1, $$2}'

all: backend frontend ## Cài dependencies + kiểm tra backend và frontend

# ------------------------------- Backend -----------------------------------
backend: $(VENV_PY) ## Cài deps, compileall và import app + OpenAPI
	@echo "==> compileall backend/app"
	@cd $(BACKEND_DIR) && ../$(VENV_PY) -m compileall -q app
	@echo "==> import app.main + OpenAPI"
	@cd $(BACKEND_DIR) && ../$(VENV_PY) -c \
		"from app.main import app; s = app.openapi()['paths']; \
		 print('OPENAPI_PATHS=%d' % len(s)); \
		 print('OPENAPI_OPS=%d' % sum(len(v) for v in s.values()))"

$(VENV_PY):
	@echo "==> tạo virtualenv $(VENV)"
	@$(PYTHON) -m venv $(VENV)
	@$(VENV_PY) -m pip install --quiet --disable-pip-version-check \
		-r $(BACKEND_DIR)/requirements.txt
	@touch $(VENV_PY)

# ------------------------------- Frontend ----------------------------------
frontend: $(FRONTEND_DIR)/node_modules ## Typecheck + production build
	@echo "==> tsc -b"
	@cd $(FRONTEND_DIR) && $(NODE) node_modules/typescript/bin/tsc -b
	@echo "==> vite build"
	@cd $(FRONTEND_DIR) && $(NODE) node_modules/vite/bin/vite.js build

$(FRONTEND_DIR)/node_modules: $(FRONTEND_DIR)/package-lock.json
	@echo "==> npm ci"
	@cd $(FRONTEND_DIR) && npm ci

# -------------------------------- Docker -----------------------------------
docker: ## Build image và khởi động stack (db + backend + gateway + frontend)
	@test -f .env || cp .env.example .env
	$(COMPOSE) build
	$(COMPOSE) up -d
	@echo "==> chờ backend sẵn sàng"
	@for i in $$(seq 1 30); do \
		if curl -fsS http://localhost:8000/api/health >/dev/null 2>&1; then \
			echo "    [OK] /api/health"; \
			echo "    Frontend: http://localhost:5173"; \
			echo "    API docs: http://localhost:8000/api/docs"; \
			exit 0; \
		fi; \
		sleep 2; \
	done; \
	echo "    [FAIL] backend không phản hồi sau 60 giây" >&2; exit 1

ps: ## Xem trạng thái các container
	$(COMPOSE) ps

logs: ## Xem log backend (theo thời gian thực)
	$(COMPOSE) logs -f backend

test-api: ## Kiểm tra nhanh API sau khi stack đã chạy
	@curl -fsS http://localhost:8000/api/health && echo
	@curl -fsS http://localhost:8000/api/stations | head -c 200 && echo

verify: backend frontend docker ## Chạy toàn bộ kiểm tra (không dọn dẹp)

clean: ## Dọn artefact build, venv và volume docker
	rm -rf $(VENV) $(FRONTEND_DIR)/dist $(FRONTEND_DIR)/node_modules
	find $(BACKEND_DIR) -type d -name __pycache__ -prune -exec rm -rf {} +
	-$(COMPOSE) down -v

.PHONY: test
test: ## Chạy unit và tích hợp trên stack dev đang chạy
	$(COMPOSE) exec -T backend python -m unittest discover -s tests
	$(COMPOSE) exec -T backend python - < tests/smoke/test_csms_e2e.py
	$(COMPOSE) exec -T backend python - < tests/smoke/gateway.py
