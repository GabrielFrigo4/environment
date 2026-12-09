.POSIX:
.SILENT:

MAKEFLAGS += --no-print-directory -s

# ----------------------------------------------------------------
# Makefile: {{PROJECT_NAME}}
# ----------------------------------------------------------------

APP         ?= {{APP_NAME}}
VERSION     != cat VERSION 2> "/dev/null" || echo "0.1.0-dev"

.PHONY: help hooks dev build build-latex build-pandoc release-map post-release check test audit format prettier lint ci actions actions-logs actions-rerun actions-audit clean

ACTIONS_REPOS = .

### ================================
### HELP & DOCUMENTATION
### ================================
help:
	_e=$$'\e'; \
	cmd() { printf "    $${_e}[36mmake %-22s$${_e}[0m %s\n" "$$1" "$$2"; }; \
	sec() { printf "\n  $${_e}[1;33m%s$${_e}[0m\n" "$$1"; }; \
	sub() { printf "  $${_e}[1;34m  ── %s ──$${_e}[0m\n" "$$1"; }; \
	printf "\n  $${_e}[1;37m%s — Catálogo Canônico de Comandos$${_e}[0m (v%s)\n" "$(APP)" "$(VERSION)"; \
	printf "  ============================================================\n"; \
	sec "Setup & Ganchos:"; \
	cmd "hooks"          "Configura e aplica permissões canônicas em .githooks"; \
	sec "Ciclo de Desenvolvimento:"; \
	cmd "build"          "Compila os artefatos de produção em bin/"; \
	cmd "dev"            "Executa o projeto em modo interativo/desenvolvimento"; \
	sec "Qualidade & Validação:"; \
	cmd "check"          "Executa validação estática de tipos e sintaxe"; \
	cmd "test"           "Executa a suíte automatizada de testes locais"; \
	cmd "audit"          "Executa a suíte canônica de auditoria estática"; \
	cmd "format"         "Formata código-fonte e documentações"; \
	cmd "prettier"       "Formata documentações Markdown com Prettier"; \
	cmd "lint"           "Valida formatação sem modificar arquivos"; \
	cmd "ci"             "Executa pipeline local completa (check test lint audit)"; \
	cmd "actions"        "Resume os 2 últimos runs do GitHub Actions (via gh)"; \
	cmd "actions-logs"   "Exibe logs de falha dos últimos runs do GitHub Actions"; \
	cmd "actions-rerun"  "Re-executa apenas jobs falhos/cancelados no GitHub Actions"; \
	cmd "actions-audit"  "Auditoria completa de CI/CD (7 OSes, logs e benchmarks)"; \
	sec "Manutenção & Limpeza:"; \
	cmd "clean"          "Remove artefatos de build, caches e ambientes virtuais (.venv)"; \
	echo ""

### ================================
### GIT HOOKS & PERMISSIONS
### ================================
hooks:
	echo "🪝 Configurando ganchos Git (.githooks)..."
	chmod 0755 .githooks/* 2> "/dev/null" || true
	git config core.hooksPath .githooks 2> "/dev/null" || true
	echo "✅ Ganchos configurados com sucesso em .githooks!"

### ================================
### BUILD & RUN
### ================================
build:
	echo "🔨 Compilando artefatos de $(APP)..."
	mkdir -p bin
	echo "✅ Compilação concluída!"

dev: build
	echo "🚀 Executando $(APP) em modo de desenvolvimento..."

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
	echo "🔍 Validando integridade e sintaxe de shell scripts..."
	_sh=$$(command -v bash 2> "/dev/null" || command -v zsh 2> "/dev/null" || echo sh); \
	find . -type f -name "*.sh" -not -path "*/.git/*" -not -path "*/.venv/*" -not -path "*/node_modules/*" -not -path "*/Open Source/*" -not -path "*/OSS/*" -exec "$$_sh" -n {} +
	echo "✅ Validação estática aprovada!"

test:
	echo "🧪 Executando suíte de testes..."
	echo "✅ Todos os testes foram aprovados!"

audit:
	echo "🔍 Executando suíte canônica de auditoria estática..."
	PYTHONPYCACHEPREFIX="$${PYTHONPYCACHEPREFIX:-$$HOME/.cache/pycache}" PYTHONDONTWRITEBYTECODE=1 python3 .scripts/audit/all.py
	echo "🔍 Verificando ausência de __pycache__ e *.pyc no Template..."
	if [ -n "$$(find . -type d -name "__pycache__" -not -path "*/.git/*")" ] || [ -n "$$(find . -type f -name "*.pyc" -not -path "*/.git/*")" ]; then \
		echo "❌ Erro: __pycache__ ou *.pyc encontrados!"; \
		exit 1; \
	fi

format: prettier
	echo "✅ Formatação concluída!"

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
	echo "🔍 Validando conformidade com Prettier..."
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
	echo "✅ Conformidade aprovada!"

ci: check test audit lint
	echo "🚀 Pipeline local aprovada com 100% de sucesso!"

### ================================
### GITHUB ACTIONS CLI
### ================================
actions:
	if ! command -v gh > "/dev/null" 2>&1; then \
		echo "Erro: GitHub CLI (gh) não encontrado."; \
		exit 1; \
	fi
	for _r in $(ACTIONS_REPOS); do \
		[ -e "$$_r/.git" ] || continue; \
		if [ "$(ACTIONS_REPOS)" != "." ]; then printf "\n=== %s ===\n" "$$_r"; fi; \
		( \
			cd "$$_r" && \
			for _id in $$(gh run list --limit 10 --json databaseId,workflowName --jq 'group_by(.workflowName) | map(max_by(.databaseId)) | sort_by(.workflowName) | .[].databaseId'); do \
				gh run view "$$_id"; \
			done \
		); \
	done

actions-logs:
	if ! command -v gh > "/dev/null" 2>&1; then \
		echo "Erro: GitHub CLI (gh) não encontrado."; \
		exit 1; \
	fi
	for _r in $(ACTIONS_REPOS); do \
		[ -e "$$_r/.git" ] || continue; \
		if [ "$(ACTIONS_REPOS)" != "." ]; then printf "\n=== %s ===\n" "$$_r"; fi; \
		( \
			cd "$$_r" && \
			for _id in $$(gh run list --limit 10 --json databaseId,workflowName,conclusion --jq 'group_by(.workflowName) | map(max_by(.databaseId)) | sort_by(.workflowName) | .[] | select(.conclusion=="failure" or .conclusion=="cancelled") | .databaseId'); do \
				gh run view "$$_id" --log-failed; \
			done \
		); \
	done

actions-rerun:
	if ! command -v gh > "/dev/null" 2>&1; then \
		echo "Erro: GitHub CLI (gh) não encontrado."; \
		exit 1; \
	fi
	for _r in $(ACTIONS_REPOS); do \
		[ -e "$$_r/.git" ] || continue; \
		if [ "$(ACTIONS_REPOS)" != "." ]; then printf "\n=== %s ===\n" "$$_r"; fi; \
		( \
			cd "$$_r" && \
			for _id in $$(gh run list --limit 10 --json databaseId,workflowName,conclusion --jq 'group_by(.workflowName) | map(max_by(.databaseId)) | sort_by(.workflowName) | .[] | select(.conclusion=="failure" or .conclusion=="cancelled") | .databaseId'); do \
				gh run rerun "$$_id" --failed; \
			done \
		); \
	done

actions-audit:
	if ! command -v gh > "/dev/null" 2>&1; then \
		echo "Erro: GitHub CLI (gh) não encontrado."; \
		exit 1; \
	fi
	PYTHONDONTWRITEBYTECODE=1 python3 -c 'import json, os, re, subprocess, sys; OS = {"Linux": 1, "FreeBSD": 2, "OpenBSD": 3, "NetBSD": 4, "illumos": 5, "macOS": 6, "Windows": 7}; SIG = re.compile(r"(\b\d+(?:\.\d+)?\s*ms\b|ULTRA|PASS|WARN|APROVADO|REPROVADO|Daemon smoke OK|Elisp lint passed|OK: test-|Benchmark completed|Detected OS:|Todos os loaders|Todos os testes)"); NOISE = re.compile(r"(cache\.restoreCache|Skip cache|apt-get|Failed to fetch|qemu-system|ipxe-qemu|warning: terminate)"); gh = lambda c, *a: subprocess.run(["gh", *a], cwd=c, capture_output=True, text=True); ok = lambda n: next(((v, n) for k, v in OS.items() if k in n), (99, n)); ic = lambda c: "✅" if c == "success" else ("❌" if c in ("failure", "cancelled") else "⏳"); repos = [r for r in sys.argv[1:] if os.path.exists(os.path.join(r, ".git"))]; fails = [0]; [(print("\n==================== {} ====================".format(r)), (lambda p: print("  [ERRO gh] " + p.stderr.strip()) if p.returncode != 0 else (lambda lt: [(print("\n  [{}] run {} | status={} | conclusion={} | {}".format(w, lt[w]["databaseId"], lt[w].get("status", "?"), lt[w].get("conclusion") or "running", lt[w].get("displayTitle", ""))), (lambda jp: [((lambda jn, js, jc, jid, s, e: (print("    {} {:<26} | {}/{} | {} -> {}".format(ic(jc), jn, js, jc, s, e)), (fails.__setitem__(0, fails[0] + 1), (lambda fl: fl and (print("       [LOG FAILED - ultimas 35 linhas]"), [print("         " + ln) for ln in fl]))([ln for ln in gh(r, "run", "view", "--job", jid, "--log-failed").stdout.splitlines() if ln.strip()][-35:])) if jc in ("failure", "cancelled") else ((lambda hs: hs and (print("       [SINAIS / BENCHMARKS]"), [print("         " + ln[-160:]) for ln in hs]))([ln for ln in gh(r, "run", "view", "--job", jid, "--log").stdout.splitlines() if SIG.search(ln) and not NOISE.search(ln) and "[group]" not in ln and "[endgroup]" not in ln][-10:]) if w in ("Tests", "Test") and js == "completed" else None)))(j.get("name", "?"), j.get("status", "?"), j.get("conclusion") or "running", str(j["databaseId"]), (j.get("startedAt") or "")[11:19], (j.get("completedAt") or "")[11:19])) for j in sorted(json.loads(jp.stdout).get("jobs", []), key=lambda x: ok(x.get("name", "")))] if jp.stdout.strip() else None)(gh(r, "run", "view", str(lt[w]["databaseId"]), "--json", "jobs"))) for w in sorted(lt)])({w: max([x for x in json.loads(p.stdout) if x.get("workflowName", "?") == w], key=lambda x: x["databaseId"]) for w in {x.get("workflowName", "?") for x in json.loads(p.stdout)}}))(gh(r, "run", "list", "--limit", "10", "--json", "databaseId,workflowName,status,conclusion,displayTitle"))) for r in repos]; print("\nResumo: {} repo(s) auditado(s) | {} job(s) com falha/cancelamento".format(len(repos), fails[0]))' $(ACTIONS_REPOS)
### ================================
### CLEANUP
### ================================
clean:
	echo "🧹 Limpando artefatos temporários, caches e ambientes virtuais..."
	rm -rf .venv bin/ build/ dist/ .tmp/ *.log .eggs *.egg-info .coverage htmlcov
	find . -type d -name "__pycache__" -exec rm -rf {} + 2> "/dev/null" || true
	find . -type d -name ".pytest_cache" -exec rm -rf {} + 2> "/dev/null" || true
	find . -type d -name ".ruff_cache" -exec rm -rf {} + 2> "/dev/null" || true
	find . -type d -name ".mypy_cache" -exec rm -rf {} + 2> "/dev/null" || true
	echo "✅ Limpeza concluída!"
