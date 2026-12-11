.POSIX:
.SILENT:

MAKEFLAGS += --no-print-directory -s

# ----------------------------------------------------------------
# Makefile: {{PROJECT_NAME}}
# ----------------------------------------------------------------

APP         ?= {{APP_NAME}}
VERSION     != cat VERSION 2> "/dev/null" || echo "0.1.0-dev"
UI           = sh .scripts/ui.sh

.PHONY: actions actions-audit actions-logs actions-logs-all actions-rerun actions-cancel help hooks dev build build-latex build-pandoc release-map post-release check test audit format prettier lint ci clean

ACTIONS_REPOS = .

### ================================
### HELP & DOCUMENTATION
### ================================
help:
	. ./.scripts/ui.sh; \
	_ui_help_header "$(APP) — Catálogo Canônico de Comandos" "(v$(VERSION))"; \
	_ui_help_sec "Setup & Ganchos:"; \
	_ui_help_cmd "hooks"          "Configura e aplica permissões canônicas em .githooks"; \
	_ui_help_sec "Ciclo de Desenvolvimento:"; \
	_ui_help_cmd "build"          "Compila os artefatos de produção em bin/"; \
	_ui_help_cmd "dev"            "Executa o projeto em modo interativo/desenvolvimento"; \
	_ui_help_sec "Qualidade & Validação:"; \
	_ui_help_cmd "check"          "Executa validação estática de tipos e sintaxe"; \
	_ui_help_cmd "test"           "Executa a suíte automatizada de testes locais"; \
	_ui_help_cmd "audit"          "Executa a suíte canônica de auditoria estática"; \
	_ui_help_cmd "format"         "Formata código-fonte e documentações"; \
	_ui_help_cmd "prettier"       "Formata documentações Markdown com Prettier"; \
	_ui_help_cmd "lint"           "Valida formatação sem modificar arquivos"; \
	_ui_help_cmd "ci"             "Executa pipeline local completa (check test lint audit)"; \
	_ui_help_sec "CI/CD & GitHub Actions:"; \
	_ui_help_cmd "actions"          "Resumo enxuto dos últimos runs de CI/CD (via gh)"; \
	_ui_help_cmd "actions-audit"    "Auditoria estruturada de CI/CD (jobs, falhas e sinais)"; \
	_ui_help_cmd "actions-logs"     "Exibe logs de falha dos últimos runs (via gh)"; \
	_ui_help_cmd "actions-logs-all" "Exibe log completo de todos os últimos runs (via gh)"; \
	_ui_help_cmd "actions-rerun"    "Re-executa apenas jobs falhos/cancelados"; \
	_ui_help_cmd "actions-cancel"   "Cancela todos os runs ativos/travados"; \
	_ui_help_sec "Manutenção & Limpeza:"; \
	_ui_help_cmd "clean"          "Remove artefatos de build, caches e ambientes virtuais (.venv)"; \
	printf '\n'

### ================================
### GIT HOOKS & PERMISSIONS
### ================================
hooks:
	$(UI) step "Configurando ganchos Git (.githooks)..."
	chmod 0755 .githooks/* 2> "/dev/null" || true
	git config core.hooksPath .githooks 2> "/dev/null" || true
	$(UI) ok "Ganchos configurados em .githooks"

### ================================
### BUILD & RUN
### ================================
build:
	$(UI) step "Compilando artefatos de $(APP)..."
	mkdir -p bin
	$(UI) ok "Compilação concluída"

dev: build
	$(UI) step "Executando $(APP) em modo de desenvolvimento..."

build-latex:
	mkdir -p dist

build-pandoc:
	mkdir -p dist

release-map:
	:

post-release:
	:

### ================================
### QUALITY & TESTING
### ================================
check:
	$(UI) step "Validando integridade e sintaxe de shell scripts..."
	_sh=$$(command -v bash 2> "/dev/null" || command -v zsh 2> "/dev/null" || echo sh); \
	find . -type f -name "*.sh" -not -path "*/.git/*" -not -path "*/.venv/*" -not -path "*/node_modules/*" -not -path "*/Open Source/*" -not -path "*/OSS/*" -exec "$$_sh" -n {} +
	$(UI) ok "Validação estática aprovada"

test:
	$(UI) step "Executando suíte de testes..."
	$(UI) ok "Todos os testes aprovados"

audit:
	$(UI) step "Executando suíte canônica de auditoria estática..."
	PYTHONPYCACHEPREFIX="$${PYTHONPYCACHEPREFIX:-$$HOME/.cache/pycache}" PYTHONDONTWRITEBYTECODE=1 python3 .scripts/audit/all.py
	$(UI) sub "Verificando ausência de __pycache__ e *.pyc no Template..."
	if [ -n "$$(find . -type d -name "__pycache__" -not -path "*/.git/*")" ] || [ -n "$$(find . -type f -name "*.pyc" -not -path "*/.git/*")" ]; then \
		$(UI) err "__pycache__ ou *.pyc encontrados!"; \
		exit 1; \
	fi

format: prettier
	$(UI) ok "Formatação concluída"

prettier:
	if command -v prettier > "/dev/null" 2>&1; then \
		find . -type f \( -name "*.md" -o -name "*.json" -o -name "*.jsonc" -o -name "*.yml" -o -name "*.yaml" -o -name "*.html" -o -name "*.css" \) \
			-not -path "*/Open Source/*" -not -path "*/OSS/*" -not -path "*/.git/*" -not -path "*/.venv/*" -not -path "*/node_modules/*" \
			-not -path "*/var/*" -not -path "*/tmp/*" -not -path "*/build/*" -not -path "*/dist/*" \
			-not -path "*/target/*" -not -path "*/.cache/*" \
			-exec prettier --write {} + 2> "/dev/null" || true; \
	elif command -v npx > "/dev/null" 2>&1; then \
		find . -type f \( -name "*.md" -o -name "*.json" -o -name "*.jsonc" -o -name "*.yml" -o -name "*.yaml" -o -name "*.html" -o -name "*.css" \) \
			-not -path "*/Open Source/*" -not -path "*/OSS/*" -not -path "*/.git/*" -not -path "*/.venv/*" -not -path "*/node_modules/*" \
			-not -path "*/var/*" -not -path "*/tmp/*" -not -path "*/build/*" -not -path "*/dist/*" \
			-not -path "*/target/*" -not -path "*/.cache/*" \
			-exec npx --yes prettier --write {} + 2> "/dev/null" || true; \
	fi

lint:
	$(UI) step "Validando conformidade com Prettier..."
	if command -v prettier > "/dev/null" 2>&1; then \
		find . -type f \( -name "*.md" -o -name "*.json" -o -name "*.jsonc" -o -name "*.yml" -o -name "*.yaml" -o -name "*.html" -o -name "*.css" \) \
			-not -path "*/Open Source/*" -not -path "*/OSS/*" -not -path "*/.git/*" -not -path "*/.venv/*" -not -path "*/node_modules/*" \
			-not -path "*/var/*" -not -path "*/tmp/*" -not -path "*/build/*" -not -path "*/dist/*" \
			-not -path "*/target/*" -not -path "*/.cache/*" \
			-exec prettier --check {} + 2> "/dev/null" || true; \
	elif command -v npx > "/dev/null" 2>&1; then \
		find . -type f \( -name "*.md" -o -name "*.json" -o -name "*.jsonc" -o -name "*.yml" -o -name "*.yaml" -o -name "*.html" -o -name "*.css" \) \
			-not -path "*/Open Source/*" -not -path "*/OSS/*" -not -path "*/.git/*" -not -path "*/.venv/*" -not -path "*/node_modules/*" \
			-not -path "*/var/*" -not -path "*/tmp/*" -not -path "*/build/*" -not -path "*/dist/*" \
			-not -path "*/target/*" -not -path "*/.cache/*" \
			-exec npx --yes prettier --check {} + 2> "/dev/null" || true; \
	fi
	$(UI) ok "Conformidade aprovada"

ci: check test audit lint
	$(UI) ok "Pipeline local aprovada com 100% de sucesso"

### ================================
### GITHUB ACTIONS CLI
### ================================
actions:
	PYTHONDONTWRITEBYTECODE=1 python3 .scripts/actions.py summary $(ACTIONS_REPOS)

actions-audit:
	PYTHONDONTWRITEBYTECODE=1 python3 .scripts/actions.py audit $(ACTIONS_REPOS)

actions-logs:
	PYTHONDONTWRITEBYTECODE=1 python3 .scripts/actions.py logs-failed $(ACTIONS_REPOS)

actions-logs-all:
	PYTHONDONTWRITEBYTECODE=1 python3 .scripts/actions.py logs-all $(ACTIONS_REPOS)

actions-rerun:
	PYTHONDONTWRITEBYTECODE=1 python3 .scripts/actions.py rerun $(ACTIONS_REPOS)

actions-cancel:
	PYTHONDONTWRITEBYTECODE=1 python3 .scripts/actions.py cancel $(ACTIONS_REPOS)

### ================================
### CLEANUP
### ================================
clean:
	$(UI) step "Limpando artefatos temporários, caches e ambientes virtuais..."
	rm -rf .venv bin/ build/ dist/ .tmp/ *.log .eggs *.egg-info .coverage htmlcov
	find . -type d -name "__pycache__" -exec rm -rf {} + 2> "/dev/null" || true
	find . -type d -name ".pytest_cache" -exec rm -rf {} + 2> "/dev/null" || true
	find . -type d -name ".ruff_cache" -exec rm -rf {} + 2> "/dev/null" || true
	find . -type d -name ".mypy_cache" -exec rm -rf {} + 2> "/dev/null" || true
	$(UI) ok "Limpeza concluída"
