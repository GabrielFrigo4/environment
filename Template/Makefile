.POSIX:
.SILENT:
# template:sync

MAKEFLAGS += --no-print-directory -s

# template:sync:local:start header
# ----------------------------------------------------------------
# Makefile: {{PROJECT_NAME}}
# ----------------------------------------------------------------
# template:sync:local:end header

_PY_                 = python3
_PY_Windows_NT       = python
PYTHON              ?= $(_PY_$(OS))
PY                   = $(PYTHON) -B -X utf8
TASKS                = $(PY) .scripts/tasks
_MODE_WIN_           = PY
_MODE_WIN_UCRT64     = SH
_MODE_WIN_MSYS       = SH
_MODE_WIN_MINGW64    = SH
_MODE_WIN_MINGW32    = SH
_MODE_WIN_CLANG64    = SH
_MODE_WIN_CLANGARM64 = SH
_MODE_               = SH
_MODE_Windows_NT     = $(_MODE_WIN_$(MSYSTEM))
_MODE                = $(_MODE_$(OS))
_UI_SH               = sh .scripts/ui.sh
_UI_PY               = $(PY) .scripts/_ui.py
UI                  ?= $(_UI_$(_MODE))
_NL_SH               = printf '\n'
_NL_PY               = $(PY) -c "print()"
_NL                  = $(_NL_$(_MODE))
_DOC_SH              = if command -v $(PYTHON) > "/dev/null" 2>&1 && [ "$$($(TASKS) check-py 2> "/dev/null" || true)" = "ok" ]; then $(TASKS) doctest; else $(UI) info "Python 3.11+ ausente; pulando doctests."; fi
_DOC_PY              = $(PY) -c "import sys, subprocess; sys.exit(subprocess.call([sys.executable, '-B', '-X', 'utf8', '.scripts/tasks', 'doctest']) if sys.version_info >= (3, 11) else 0)"
DOCTEST_OPTIONAL     = $(_DOC_$(_MODE))

LOCAL_PHONY      =
ACTIONS_REPOS    = .
HOOKS_REPOS      = .
PRETTIER_REPOS   = .
CLEAN_ARGS       =
CLEAN_SUBDIRS    =
FORMAT_DEPS      =

# template:sync:local:start vars
APP             ?= {{APP_NAME}}
VERSION         != $(PY) -c "from pathlib import Path; p=Path('VERSION'); print(p.read_text(encoding='utf-8').strip() if p.exists() else '0.1.0-dev')"
CLEAN_ARGS       = --dir bin
LOCAL_PHONY      = dev build build-latex build-pandoc release-map post-release check test audit ci
# template:sync:local:end vars

.PHONY: help hooks format prettier lint lint-format doctest clean actions actions-audit actions-logs actions-logs-all actions-rerun actions-cancel $(LOCAL_PHONY)

### ================================
### HELP & DOCUMENTATION
### ================================
# template:sync:local:start help
help:
	$(UI) help-header "$(APP) - Catálogo Canônico de Comandos" "(v$(VERSION))"
	$(UI) help-sec "Setup & Ganchos:"
	$(UI) help-cmd "hooks"            "Configura e aplica permissões canônicas em .githooks"
	$(UI) help-sec "Ciclo de Desenvolvimento:"
	$(UI) help-cmd "build"            "Compila os artefatos de produção em bin/"
	$(UI) help-cmd "dev"              "Executa o projeto em modo interativo/desenvolvimento"
	$(UI) help-sec "Qualidade & Validação:"
	$(UI) help-cmd "check"            "Executa validação estática de tipos e sintaxe"
	$(UI) help-cmd "test"             "Executa a suíte automatizada de testes locais"
	$(UI) help-cmd "doctest"          "Executa doctests Python filtrados via AST"
	$(UI) help-cmd "audit"            "Executa a suíte canônica de auditoria estática"
	$(UI) help-cmd "format"           "Formata código-fonte e documentações"
	$(UI) help-cmd "prettier"         "Formata arquivos suportados com Prettier"
	$(UI) help-cmd "lint"             "Valida formatação com Prettier sem modificar arquivos"
	$(UI) help-cmd "lint-format"      "Alias para lint (verificação Prettier)"
	$(UI) help-cmd "ci"               "Executa pipeline local completa (check test audit lint)"
	$(UI) help-sec "CI/CD & GitHub Actions:"
	$(UI) help-cmd "actions"          "Resumo enxuto dos últimos runs de CI/CD (via gh)"
	$(UI) help-cmd "actions-audit"    "Auditoria estruturada de CI/CD (jobs, falhas e sinais)"
	$(UI) help-cmd "actions-logs"     "Exibe logs de falha dos últimos runs (via gh)"
	$(UI) help-cmd "actions-logs-all" "Exibe log completo de todos os últimos runs (via gh)"
	$(UI) help-cmd "actions-rerun"    "Re-executa apenas jobs falhos/cancelados"
	$(UI) help-cmd "actions-cancel"   "Cancela todos os runs ativos/travados"
	$(UI) help-sec "Manutenção & Limpeza:"
	$(UI) help-cmd "clean"            "Remove artefatos de build, caches e ambientes virtuais (.venv)"
	$(_NL)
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
	$(PY) -c "from pathlib import Path; import subprocess; [subprocess.run([r'$(MAKE)', 'clean'], cwd=d, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL) for d in '$(CLEAN_SUBDIRS)'.split() if (Path(d) / 'Makefile').exists()]"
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
	$(PY) -c "from pathlib import Path; Path('bin').mkdir(parents=True, exist_ok=True)"
	$(UI) ok "Compilação concluída"

dev: build
	$(UI) step "Executando $(APP) em modo de desenvolvimento..."

build-latex:
	$(PY) -c "from pathlib import Path; Path('dist').mkdir(parents=True, exist_ok=True)"

build-pandoc:
	$(PY) -c "from pathlib import Path; Path('dist').mkdir(parents=True, exist_ok=True)"

release-map:
	$(PY) -c "pass"

post-release:
	$(PY) -c "pass"

### ================================
### QUALITY & TESTING
### ================================
check:
	$(UI) step "Validando integridade e sintaxe de shell scripts..."
	$(PY) -c "import os, shutil, subprocess, sys; bad = ('/system32/bash.exe', '/windowsapps/'); paths = os.environ.get('PATH', '').split(os.pathsep); cands = [p for n in ('bash', 'zsh', 'sh') for d in paths if d for p in [shutil.which(n, path=d)] if p and not any(b in p.replace(chr(92), '/').lower() for b in bad)]; sh = cands[0] if cands else None; skip = {'.git', '.venv', 'node_modules'}; files = sorted(os.path.join(r, f) for r, dirs, fs in os.walk('.') for f in fs if f.endswith('.sh') and (dirs.__setitem__(slice(None), [d for d in dirs if d not in skip]) or True)); rcs = [subprocess.call([sh, '-n', '--', f]) for f in files] if sh else []; sys.exit(1 if any(rcs) else 0)"
	$(UI) ok "Validação estática aprovada"

test:
	$(TASKS) test

audit:
	$(TASKS) audit

ci: check test audit lint
	$(UI) ok "Pipeline local aprovada com 100% de sucesso"
# template:sync:local:end local
