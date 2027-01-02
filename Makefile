.POSIX:
.SILENT:
# template:sync

MAKEFLAGS += --no-print-directory -s

# template:sync:local:start header
# ----------------------------------------------------------------
# Makefile: Universal Environment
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
REPOS            = Setup Shell Vault Profile
EDITORS          = Editor/Emacs Editor/Helix Editor/NeoVim Editor/Vim
ALL_REPOS        = $(REPOS) $(EDITORS)
ACTIONS_REPOS    = . $(ALL_REPOS)
HOOKS_REPOS      = . Template $(ALL_REPOS)
PRETTIER_REPOS   = . $(ALL_REPOS)
CLEAN_SUBDIRS    = $(ALL_REPOS)
LOCAL_PHONY      = status audit sync-docs sync-template sync-template-check scaffold pull update test fix-banners ci doctor clone bench uped upgit strip install deploy bootstrap main
# template:sync:local:end vars

.PHONY: help hooks format prettier lint lint-format doctest clean actions actions-audit actions-logs actions-logs-all actions-rerun actions-cancel $(LOCAL_PHONY)

### ================================
### HELP & DOCUMENTATION
### ================================
# template:sync:local:start help
help:
	$(UI) help-header "Universal Environment - Orquestrador Global do Ecossistema"
	$(UI) help-sec "Sincronizacao & Soberania:"
	$(UI) help-cmd "clone"            "Inicializa submodulos publicos e clona o Vault defensivamente"
	$(UI) help-cmd "main"             "Alterna todos os submodulos e repositorios clonados para a branch main"
	$(UI) help-cmd "pull"             "Atualiza todos os submodulos e repositorios com o GitHub"
	$(UI) help-cmd "install"          "Clona e instala todos os repositorios em suas posicoes canonicas no SO"
	$(UI) help-cmd "update"           "Atualiza todas as instalacoes soberanas no SO (Shell, Profile, Vault, Editores)"
	$(UI) help-cmd "sync-docs"        "Propaga ENVIRONMENT.md e PRINCIPLES.md canonicos para os submodulos"
	$(UI) help-cmd "sync-template"    "Propaga Template estatico, githooks e auditoria aos repositorios (ONLY=...)"
	$(UI) help-cmd "sync-template-check" "Verifica drift do hub e submodulos em relacao ao Template"
	$(UI) help-cmd "scaffold"         "Gera novo repositorio a partir de Template (DIR=... NAME=... DESC=...)"
	$(UI) help-cmd "uped"             "Atualiza os 4 repositorios da Suite de Editores com o upstream"
	$(UI) help-cmd "upgit"            "Atualiza todos os repositorios Git encontrados recursivamente"
	$(UI) help-cmd "strip"            "Purga metadados (.git*, .agents, *.md) para modo Zero-Bloat (TARGET=<dir>)"
	$(UI) help-sec "Diagnostico & Status:"
	$(UI) help-cmd "status"           "Exibe status Git resumido de todo o ecossistema (Core + Editores)"
	$(UI) help-cmd "hooks"            "Configura e aplica permissoes canonicas em .githooks em todos os repos"
	$(UI) help-cmd "bench"            "Mede latencia de inicializacao de shells e modulos (alvo binario <64ms)"
	$(UI) help-cmd "doctor"           "Executa diagnostico de saude e sanity check pos-boot do sistema"
	$(UI) help-sec "Qualidade, Testes & CI:"
	$(UI) help-cmd "test"             "Valida sintaxe Zsh, Bash e POSIX em todos os scripts do ecossistema"
	$(UI) help-cmd "doctest"          "Executa doctests Python filtrados via AST"
	$(UI) help-cmd "audit"            "Executa suites de auditoria estatica e conformidade em todos os repos"
	$(UI) help-cmd "format"           "Formata recursivamente arquivos (MD, JSON, YAML, HTML, CSS) com Prettier"
	$(UI) help-cmd "prettier"         "Formata recursivamente arquivos com Prettier"
	$(UI) help-cmd "lint-format"      "Valida formatacao recursiva com Prettier sem alterar arquivos"
	$(UI) help-cmd "ci"               "Executa pipeline completa de testes, auditoria e pre-commit"
	$(UI) help-sec "CI/CD & GitHub Actions:"
	$(UI) help-cmd "actions"          "Resumo enxuto dos ultimos runs de CI/CD em todos os repos"
	$(UI) help-cmd "actions-audit"    "Auditoria estruturada de CI/CD (jobs, falhas e sinais) em todos os repos"
	$(UI) help-cmd "actions-logs"     "Exibe logs de falha dos ultimos runs em todos os repos"
	$(UI) help-cmd "actions-logs-all" "Exibe log completo de todos os ultimos runs em todos os repos"
	$(UI) help-cmd "actions-rerun"    "Re-executa apenas jobs falhos/cancelados em todos os repos"
	$(UI) help-cmd "actions-cancel"   "Cancela todos os runs ativos/travados em todos os repos"
	$(UI) help-sec "Manutencao & Limpeza:"
	$(UI) help-cmd "clean"            "Remove artefatos temporarios, caches e ambientes virtuais (.venv)"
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
HUB = $(PY) .scripts/hub.py

### ================================
### REPOSITORIES ORCHESTRATION
### ================================
clone:
	$(HUB) clone

main:
	$(HUB) main

status:
	$(HUB) status

pull:
	$(HUB) pull

### ================================
### SYNCHRONIZATION & UPDATES
### ================================
uped:
	$(HUB) uped

upgit:
	$(HUB) upgit

sync-template:
	$(HUB) sync-template --only "$(ONLY)"

sync-template-check:
	$(HUB) sync-template --check --only "$(ONLY)"

sync-docs:
	$(HUB) sync-docs

scaffold:
	$(HUB) scaffold --dir "$(DIR)" --name "$(NAME)" --desc "$(DESC)" --app "$(APP)"

install:
	$(UI) step "Instalando ecossistema nas posicoes canonicas do sistema operacional..."
	$(HUB) env-script ./environment.sh install

update:
	$(UI) step "Atualizando ecossistema soberano no sistema operacional..."
	$(HUB) env-script ./environment.sh update

bootstrap: install
deploy: install

strip:
	$(HUB) strip --target "$(TARGET)"

### ================================
### CODE QUALITY & AUDITING
### ================================
audit:
	$(HUB) audit

test:
	$(HUB) test

fix-banners:
	$(UI) step "Normalizando reguas de banners em Setup e Profile..."
	$(PY) Setup/.scripts/audit/banners.py --fix
	$(PY) Profile/.scripts/audit/banners.py --fix
	$(UI) ok "Reguas de banners normalizadas"

bench:
	$(HUB) env-script Shell/benchmark.sh

doctor:
	$(HUB) env-script Setup/.scripts/audit/doctor.sh

ci: test audit lint-format
	$(UI) step "Medindo benchmark de inicializacao do Shell..."
	$(HUB) env-script --cwd Shell .githooks/pre-commit
	$(UI) ok "Ecossistema 100% pronto para producao e commits"
# template:sync:local:end local
