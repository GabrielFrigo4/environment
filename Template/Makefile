.POSIX:
.SILENT:
# template:sync

MAKEFLAGS += --no-print-directory -s

# template:sync:local:start header
# ----------------------------------------------------------------
# Makefile: {{PROJECT_NAME}}
# ----------------------------------------------------------------
# template:sync:local:end header

PYTHON          ?= python3
PY_ENV           = PYTHONDONTWRITEBYTECODE=1 PYTHONUTF8=1 PYTHONIOENCODING=utf-8 PYTHON_LAZY_IMPORTS=all
PY               = $(PY_ENV) $(PYTHON) -B
TASKS            = $(PY) .scripts/tasks
UI               = sh .scripts/ui.sh
DOCTEST_OPTIONAL = if [ "$$($(TASKS) check-py 2> "/dev/null" || true)" = "ok" ]; then $(TASKS) doctest; else $(UI) info "Python 3.11+ ausente; pulando doctests."; fi

LOCAL_PHONY      =
ACTIONS_REPOS    = .
HOOKS_REPOS      = .
PRETTIER_REPOS   = .
CLEAN_ARGS       =
CLEAN_SUBDIRS    =
FORMAT_DEPS      =

# template:sync:local:start vars
APP             ?= {{APP_NAME}}
VERSION         != cat VERSION 2> "/dev/null" || echo "0.1.0-dev"
CLEAN_ARGS       = --dir bin
LOCAL_PHONY      = dev build build-latex build-pandoc release-map post-release check test audit ci
# template:sync:local:end vars

.PHONY: help hooks format prettier lint lint-format doctest clean actions actions-audit actions-logs actions-logs-all actions-rerun actions-cancel $(LOCAL_PHONY)

### ================================
### HELP & DOCUMENTATION
### ================================
# template:sync:local:start help
help:
	. ./.scripts/ui.sh; \
	_ui_help_header "$(APP) — Catálogo Canônico de Comandos" "(v$(VERSION))"; \
	_ui_help_sec "Setup & Ganchos:"; \
	_ui_help_cmd "hooks"            "Configura e aplica permissões canônicas em .githooks"; \
	_ui_help_sec "Ciclo de Desenvolvimento:"; \
	_ui_help_cmd "build"            "Compila os artefatos de produção em bin/"; \
	_ui_help_cmd "dev"              "Executa o projeto em modo interativo/desenvolvimento"; \
	_ui_help_sec "Qualidade & Validação:"; \
	_ui_help_cmd "check"            "Executa validação estática de tipos e sintaxe"; \
	_ui_help_cmd "test"             "Executa a suíte automatizada de testes locais"; \
	_ui_help_cmd "doctest"          "Executa doctests Python filtrados via AST"; \
	_ui_help_cmd "audit"            "Executa a suíte canônica de auditoria estática"; \
	_ui_help_cmd "format"           "Formata código-fonte e documentações"; \
	_ui_help_cmd "prettier"         "Formata arquivos suportados com Prettier"; \
	_ui_help_cmd "lint"             "Valida formatação com Prettier sem modificar arquivos"; \
	_ui_help_cmd "lint-format"      "Alias para lint (verificação Prettier)"; \
	_ui_help_cmd "ci"               "Executa pipeline local completa (check test audit lint)"; \
	_ui_help_sec "CI/CD & GitHub Actions:"; \
	_ui_help_cmd "actions"          "Resumo enxuto dos últimos runs de CI/CD (via gh)"; \
	_ui_help_cmd "actions-audit"    "Auditoria estruturada de CI/CD (jobs, falhas e sinais)"; \
	_ui_help_cmd "actions-logs"     "Exibe logs de falha dos últimos runs (via gh)"; \
	_ui_help_cmd "actions-logs-all" "Exibe log completo de todos os últimos runs (via gh)"; \
	_ui_help_cmd "actions-rerun"    "Re-executa apenas jobs falhos/cancelados"; \
	_ui_help_cmd "actions-cancel"   "Cancela todos os runs ativos/travados"; \
	_ui_help_sec "Manutenção & Limpeza:"; \
	_ui_help_cmd "clean"            "Remove artefatos de build, caches e ambientes virtuais (.venv)"; \
	printf '\n'
# template:sync:local:end help

### ================================
### SHARED TASKS & HOOKS
### ================================
hooks:
	$(TASKS) hooks $(HOOKS_REPOS)

doctest:
	$(TASKS) doctest

format: $(FORMAT_DEPS) prettier

prettier:
	$(TASKS) prettier $(PRETTIER_REPOS)

lint:
	$(TASKS) prettier --check $(PRETTIER_REPOS)

lint-format: lint

clean:
	for _r in $(CLEAN_SUBDIRS) ""; do \
		if [ -n "$$_r" ] && [ -e "$$_r/Makefile" ]; then \
			(cd "$$_r" && $(MAKE) clean) 2> "/dev/null" || true; \
		fi; \
	done
	$(TASKS) clean $(CLEAN_ARGS)

### ================================
### GITHUB ACTIONS CLI
### ================================
actions:
	$(TASKS) actions summary $(ACTIONS_REPOS)

actions-audit:
	$(TASKS) actions audit $(ACTIONS_REPOS)

actions-logs:
	$(TASKS) actions logs-failed $(ACTIONS_REPOS)

actions-logs-all:
	$(TASKS) actions logs-all $(ACTIONS_REPOS)

actions-rerun:
	$(TASKS) actions rerun $(ACTIONS_REPOS)

actions-cancel:
	$(TASKS) actions cancel $(ACTIONS_REPOS)

# template:sync:local:start local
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
	find . -type f -name "*.sh" -not -path "*/.git/*" -not -path "*/.venv/*" -not -path "*/node_modules/*" -exec "$$_sh" -n {} +
	$(UI) ok "Validação estática aprovada"

test:
	$(UI) step "Executando suíte de testes..."
	if [ -d "tests" ] && [ "$$($(TASKS) check-py 2> "/dev/null" || true)" = "ok" ]; then \
		$(PY) -m unittest discover -s tests -p "test_*.py" -v; \
	fi
	$(DOCTEST_OPTIONAL)
	$(UI) ok "Todos os testes aprovados"

audit:
	$(TASKS) audit

ci: check test audit lint
	$(UI) ok "Pipeline local aprovada com 100% de sucesso"
# template:sync:local:end local
