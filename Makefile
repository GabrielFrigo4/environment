.POSIX:
.SILENT:

MAKEFLAGS += --no-print-directory -s

# ----------------------------------------------------------------
# Makefile: Universal Environment
# ----------------------------------------------------------------

.PHONY: actions actions-audit actions-logs actions-logs-all actions-rerun actions-cancel help status audit sync-docs sync-template scaffold pull update test fix-banners ci doctor clone hooks format prettier lint-format bench uped upgit strip install deploy bootstrap main clean

REPOS         = Setup Shell Vault Profile
EDITORS       = Editor/Emacs Editor/Helix Editor/NeoVim Editor/Vim
ALL_REPOS     = $(REPOS) $(EDITORS)
ACTIONS_REPOS = . $(ALL_REPOS)
UI            = sh .scripts/ui.sh

### ================================
### HELP & DOCUMENTATION
### ================================
help:
	. ./.scripts/ui.sh; \
	_ui_help_header "Universal Environment — Orquestrador Global do Ecossistema"; \
	_ui_help_sec "Sincronização & Soberania:"; \
	_ui_help_cmd "clone"            "Inicializa submódulos públicos e clona o Vault defensivamente"; \
	_ui_help_cmd "main"             "Alterna todos os submódulos e repositórios clonados para a branch main"; \
	_ui_help_cmd "pull"             "Atualiza todos os submódulos e repositórios com o GitHub"; \
	_ui_help_cmd "install"          "Clona e instala todos os repositórios em suas posições canônicas no SO"; \
	_ui_help_cmd "update"           "Atualiza todas as instalações soberanas no SO (Shell, Profile, Vault, Editores)"; \
	_ui_help_cmd "sync-docs"        "Propaga ENVIRONMENT.md e PRINCIPLES.md canônicos para os submódulos"; \
	_ui_help_cmd "sync-template"    "Propaga Template estático, githooks e auditoria aos repositórios"; \
	_ui_help_cmd "scaffold"         "Gera novo repositório a partir de Template (DIR=... NAME=... DESC=...)"; \
	_ui_help_cmd "uped"             "Atualiza os 4 repositórios da Suíte de Editores com o upstream"; \
	_ui_help_cmd "upgit"            "Atualiza todos os repositórios Git encontrados recursivamente"; \
	_ui_help_cmd "strip"            "Purga metadados (.git*, .agents, *.md) para modo Zero-Bloat (TARGET=<dir>)"; \
	_ui_help_sec "Diagnóstico & Status:"; \
	_ui_help_cmd "status"           "Exibe status Git resumido de todo o ecossistema (Core + Editores)"; \
	_ui_help_cmd "hooks"            "Configura e aplica permissões canônicas em .githooks em todos os repos"; \
	_ui_help_cmd "bench"            "Mede latência de inicialização de shells e módulos (alvo binário <64ms)"; \
	_ui_help_cmd "doctor"           "Executa diagnóstico de saúde e sanity check pós-boot do sistema"; \
	_ui_help_sec "Qualidade, Testes & CI:"; \
	_ui_help_cmd "test"             "Valida sintaxe Zsh, Bash e POSIX em todos os scripts do ecossistema"; \
	_ui_help_cmd "audit"            "Executa suítes de auditoria estática e conformidade em todos os repos"; \
	_ui_help_cmd "format"           "Formata recursivamente arquivos (MD, JSON, YAML, HTML, CSS) com Prettier"; \
	_ui_help_cmd "prettier"         "Formata recursivamente arquivos com Prettier"; \
	_ui_help_cmd "lint-format"      "Valida formatação recursiva com Prettier sem alterar arquivos"; \
	_ui_help_cmd "ci"               "Executa pipeline completa de testes, auditoria e pre-commit"; \
	_ui_help_sec "CI/CD & GitHub Actions:"; \
	_ui_help_cmd "actions"          "Resumo enxuto dos últimos runs de CI/CD em todos os repos"; \
	_ui_help_cmd "actions-audit"    "Auditoria estruturada de CI/CD (jobs, falhas e sinais) em todos os repos"; \
	_ui_help_cmd "actions-logs"     "Exibe logs de falha dos últimos runs em todos os repos"; \
	_ui_help_cmd "actions-logs-all" "Exibe log completo de todos os últimos runs em todos os repos"; \
	_ui_help_cmd "actions-rerun"    "Re-executa apenas jobs falhos/cancelados em todos os repos"; \
	_ui_help_cmd "actions-cancel"   "Cancela todos os runs ativos/travados em todos os repos"; \
	_ui_help_sec "Manutenção & Limpeza:"; \
	_ui_help_cmd "clean"            "Remove artefatos temporários, caches e ambientes virtuais (.venv)"; \
	printf '\n'

### ================================
### REPOSITORIES ORCHESTRATION
### ================================
PRIVATE_REPOS = \
	"Vault:GabrielFrigo4/vault"

clone:
	$(UI) step "Inicializando submódulos públicos (Core + Editores)..."
	git submodule update --init --recursive
	$(UI) ok "Submódulos públicos inicializados"
	$(UI) step "Verificando repositórios privados..."
	for entry in $(PRIVATE_REPOS); do \
		dir=$${entry%%:*}; \
		repo=$$(printf '%s' "$$entry" | cut -d: -f2); \
		if [ -e "$$dir/.git" ]; then \
			$(UI) info "$$dir já clonado."; \
		elif command -v gh > "/dev/null" 2>&1 && gh repo clone "$$repo" "$$dir" 2> "/dev/null"; then \
			$(UI) ok "$$dir clonado via gh CLI"; \
		elif git clone "git@github.com:$$repo.git" "$$dir" 2> "/dev/null"; then \
			$(UI) ok "$$dir clonado via SSH"; \
		else \
			$(UI) warn "$$dir: clone falhou (verifique gh ou chave SSH)."; \
		fi; \
	done
	$(MAKE) main
	$(MAKE) hooks
	$(UI) ok "Ecossistema pronto"

main:
	$(UI) step "Alternando todos os repositórios clonados para a branch main..."
	for r in $(ALL_REPOS); do \
		if [ -e "$$r/.git" ]; then \
			$(UI) sub "$$r -> main"; \
			git -C "$$r" checkout main 2> "/dev/null" || git -C "$$r" switch main 2> "/dev/null" || $(UI) warn "$$r: falha ao alternar para main."; \
		else \
			$(UI) info "$$r: não clonado, pulando."; \
		fi; \
	done
	$(UI) ok "Repositórios ativos configurados na branch main"

status:
	$(UI) banner "Hub Orquestrador"
	$(UI) sub "[$$(git branch --show-current 2> "/dev/null" || echo "detached")] Environment:"
	git status -s
	$(UI) banner "O Quarteto de Infraestrutura"
	for r in $(REPOS); do \
		if [ -e "$$r/.git" ]; then \
			$(UI) sub "[$$(git -C "$$r" branch --show-current 2> "/dev/null" || echo "detached")] $$r:"; \
			git -C "$$r" status -s; \
		else \
			$(UI) info "[não clonado] $$r"; \
		fi; \
	done
	$(UI) banner "A Suíte de Editores"
	for ed in $(EDITORS); do \
		if [ -e "$$ed/.git" ]; then \
			$(UI) sub "[$$(git -C "$$ed" branch --show-current 2> "/dev/null" || echo "detached")] $$ed:"; \
			git -C "$$ed" status -s; \
		else \
			$(UI) info "[não clonado] $$ed"; \
		fi; \
	done

pull: main
	$(UI) step "Atualizando submódulos públicos..."
	git submodule update --remote --merge
	for r in $(ALL_REPOS); do \
		if [ -e "$$r/.git" ]; then \
			$(UI) sub "Pulling $$r..."; \
			git -C "$$r" pull --ff-only || $(UI) warn "$$r: pull falhou."; \
		fi; \
	done
	if [ -d "$${OSH:-$$HOME/.oh-my-bash}" ]; then \
		$(UI) sub "Pulling Oh-My-Bash..."; \
		git -C "$${OSH:-$$HOME/.oh-my-bash}" pull --ff-only 2> "/dev/null" || true; \
	fi
	if [ -d "$${ZSH:-$$HOME/.oh-my-zsh}" ]; then \
		$(UI) sub "Pulling Oh-My-Zsh..."; \
		git -C "$${ZSH:-$$HOME/.oh-my-zsh}" pull --ff-only 2> "/dev/null" || true; \
	fi

### ================================
### GIT HOOKS & STATUS
### ================================
hooks:
	$(UI) step "Configurando ganchos Git (.githooks) em todos os repositórios..."
	chmod 0755 .githooks/* Template/.githooks/* Setup/.githooks/* Profile/.githooks/* Shell/.githooks/* Editor/*/.githooks/* 2> "/dev/null" || true
	chmod 0700 Vault/.githooks/* 2> "/dev/null" || true
	git config core.hooksPath .githooks 2> "/dev/null" || true
	$(UI) ok "Environment: core.hooksPath -> .githooks"
	for r in $(ALL_REPOS); do \
		[ -e "$$r/.git" ] && git -C "$$r" config core.hooksPath .githooks && $(UI) ok "$$r: core.hooksPath -> .githooks"; \
	done

### ================================
### SYNCHRONIZATION & UPDATES
### ================================
uped:
	$(UI) step "Atualizando a Suíte de Editores (git pull --ff-only)..."
	for ed in $(EDITORS); do \
		if [ -e "$$ed/.git" ]; then \
			$(UI) sub "Pulling $$ed..."; \
			git -C "$$ed" pull --ff-only || $(UI) warn "$$ed: git pull falhou."; \
		else \
			$(UI) info "$$ed: não inicializado, pulando."; \
		fi; \
	done
	$(UI) ok "Suíte de Editores atualizada"

upgit:
	$(UI) step "Atualizando repositórios Git..."
	find . \( -type d -name ".git" -print -prune \) -o \( -type f -name ".git" -print \) 2> "/dev/null" | awk '{ n=split($$0, a, "/"); print n, $$0 }' | sort -n -k1,1 | cut -d' ' -f2- | while read -r g; do \
		d="$$(dirname "$$g")"; \
		$(UI) sub "$$d"; \
		git -C "$$d" pull --ff-only 2> "/dev/null" || git -C "$$d" pull || $(UI) warn "Falha ao atualizar $$d"; \
	done
	$(UI) ok "Repositórios Git atualizados"

sync-template:
	PYTHONPYCACHEPREFIX="$${PYTHONPYCACHEPREFIX:-$$HOME/.cache/pycache}" PYTHONDONTWRITEBYTECODE=1 python3 .scripts/sync-template.py

sync-docs:
	$(UI) step "Sincronizando documentação canônica do hub (ENVIRONMENT.md e PRINCIPLES.md)..."
	for r in $(ALL_REPOS); do \
		if [ -d "$$r" ]; then \
			cp ENVIRONMENT.md "$$r/ENVIRONMENT.md"; \
			cp PRINCIPLES.md "$$r/PRINCIPLES.md"; \
			if [ "$$r" = "Vault" ]; then \
				chmod 0600 "$$r/ENVIRONMENT.md" "$$r/PRINCIPLES.md" 2> "/dev/null" || true; \
			else \
				chmod 0644 "$$r/ENVIRONMENT.md" "$$r/PRINCIPLES.md" 2> "/dev/null" || true; \
			fi; \
			$(UI) ok "$$r: ENVIRONMENT.md e PRINCIPLES.md sincronizados"; \
		fi; \
	done
	$(UI) ok "Documentação do ecossistema sincronizada"

scaffold:
	if [ -z "$${DIR}" ]; then \
		$(UI) err "Uso: make scaffold DIR=<caminho> [NAME=<nome>] [DESC=<descrição>] [APP=<app>]"; \
		$(UI) info "Exemplo: make scaffold DIR=\"../Personal/Laboratory/NovoProjeto\" NAME=\"NovoProjeto\" DESC=\"Descrição do projeto\""; \
		exit 1; \
	fi; \
	_target="$${DIR}"; \
	_name="$${NAME:-$$(basename "$${_target}")}"; \
	_desc="$${DESC:-Repositório soberano $${_name}}"; \
	_app="$${APP:-$$(echo "$${_name}" | tr '[:upper:]' '[:lower:]' | tr ' ' '-')}"; \
	$(UI) step "Scaffolding novo repositório em $${_target}..."; \
	mkdir -p "$${_target}"; \
	cp -R Template/. "$${_target}/"; \
	(cd "$${_target}" && \
		git init > "/dev/null" 2>&1 || true; \
		if [ -f "./init.sh" ]; then \
			sh ./init.sh "$${_name}" "$${_desc}" "$${_app}" > "/dev/null" 2>&1 || true; \
			rm -f ./init.sh; \
		fi; \
		chmod 0755 .githooks/* .scripts/audit/*.py .scripts/ui.sh 2> "/dev/null" || true; \
		chmod 0644 *.md .editorconfig .gitattributes .prettierrc LICENSE 2> "/dev/null" || true; \
		git config core.hooksPath .githooks > "/dev/null" 2>&1 || true \
	); \
	$(UI) ok "Repositório $${_name} scaffolded em $${_target}"

install:
	$(UI) step "Instalando ecossistema nas posições canônicas do sistema operacional..."
	sh ./environment.sh install

update:
	$(UI) step "Atualizando ecossistema soberano no sistema operacional..."
	sh ./environment.sh update

bootstrap: install
deploy: install

strip:
	if [ -z "$${TARGET}" ]; then \
		$(UI) err "Uso: make strip TARGET=<diretorio>"; \
		$(UI) info "Exemplo: make strip TARGET=~/.emacs.d"; \
		exit 1; \
	fi; \
	if [ ! -d "$${TARGET}" ]; then \
		$(UI) err "Diretório '$${TARGET}' não encontrado."; \
		exit 1; \
	fi; \
	$(UI) step "Aplicando purga Zero-Bloat em $${TARGET}..."; \
	rm -rf "$${TARGET}/.git"* "$${TARGET}/.agents" "$${TARGET}/docs"; \
	find "$${TARGET}" -maxdepth 1 -name "*.md" -delete 2> "/dev/null" || true; \
	$(UI) ok "$${TARGET} purgado para modo Standalone Limpo (Zero-Bloat)"

### ================================
### CODE QUALITY & AUDITING
### ================================
prettier: format

format:
	$(UI) step "Formatando arquivos (MD, JSON, YAML, HTML, CSS) com Prettier recursivamente..."
	if command -v prettier > "/dev/null" 2>&1; then \
		find . -type f \( -name "*.md" -o -name "*.json" -o -name "*.jsonc" -o -name "*.yml" -o -name "*.yaml" -o -name "*.html" -o -name "*.css" \) \
			-not -path "*/.git/*" -not -path "*/.venv/*" -not -path "*/node_modules/*" \
			-not -path "*/var/*" -not -path "*/tmp/*" -not -path "*/build/*" -not -path "*/dist/*" \
			-not -path "*/target/*" -not -path "*/.cache/*" -not -path "./Vault/*" \
			-exec prettier --write {} +; \
		if [ -d "Vault" ]; then \
			(cd Vault && find . -type f \( -name "*.md" -o -name "*.json" -o -name "*.jsonc" -o -name "*.yml" -o -name "*.yaml" -o -name "*.html" -o -name "*.css" \) \
				-not -path "*/.git/*" -exec prettier --write {} + 2> "/dev/null" || true); \
		fi; \
		$(UI) ok "Todos os arquivos formatados recursivamente"; \
	elif command -v npx > "/dev/null" 2>&1; then \
		find . -type f \( -name "*.md" -o -name "*.json" -o -name "*.jsonc" -o -name "*.yml" -o -name "*.yaml" -o -name "*.html" -o -name "*.css" \) \
			-not -path "*/.git/*" -not -path "*/.venv/*" -not -path "*/node_modules/*" \
			-not -path "*/var/*" -not -path "*/tmp/*" -not -path "*/build/*" -not -path "*/dist/*" \
			-not -path "*/target/*" -not -path "*/.cache/*" -not -path "./Vault/*" \
			-exec npx --yes prettier --write {} +; \
		$(UI) ok "Todos os arquivos formatados recursivamente"; \
	else \
		$(UI) warn "Prettier não encontrado no PATH."; \
	fi

lint-format:
	$(UI) step "Validando formatação (MD, JSON, YAML, HTML, CSS) com Prettier..."
	if command -v prettier > "/dev/null" 2>&1; then \
		find . -type f \( -name "*.md" -o -name "*.json" -o -name "*.jsonc" -o -name "*.yml" -o -name "*.yaml" -o -name "*.html" -o -name "*.css" \) \
			-not -path "*/.git/*" -not -path "*/.venv/*" -not -path "*/node_modules/*" \
			-not -path "*/var/*" -not -path "*/tmp/*" -not -path "*/build/*" -not -path "*/dist/*" \
			-not -path "*/target/*" -not -path "*/.cache/*" -not -path "./Vault/*" \
			-exec prettier --check {} +; \
		if [ -d "Vault" ]; then \
			(cd Vault && find . -type f \( -name "*.md" -o -name "*.json" -o -name "*.jsonc" -o -name "*.yml" -o -name "*.yaml" -o -name "*.html" -o -name "*.css" \) \
				-not -path "*/.git/*" -exec prettier --check {} +); \
		fi; \
		$(UI) ok "Formatação 100% em conformidade"; \
	elif command -v npx > "/dev/null" 2>&1; then \
		find . -type f \( -name "*.md" -o -name "*.json" -o -name "*.jsonc" -o -name "*.yml" -o -name "*.yaml" -o -name "*.html" -o -name "*.css" \) \
			-not -path "*/.git/*" -not -path "*/.venv/*" -not -path "*/node_modules/*" \
			-not -path "*/var/*" -not -path "*/tmp/*" -not -path "*/build/*" -not -path "*/dist/*" \
			-not -path "*/target/*" -not -path "*/.cache/*" -not -path "./Vault/*" \
			-exec npx --yes prettier --check {} +; \
		if [ -d "Vault" ]; then \
			(cd Vault && find . -type f \( -name "*.md" -o -name "*.json" -o -name "*.jsonc" -o -name "*.yml" -o -name "*.yaml" -o -name "*.html" -o -name "*.css" \) \
				-not -path "*/.git/*" -exec npx --yes prettier --check {} +); \
		fi; \
		$(UI) ok "Formatação 100% em conformidade"; \
	else \
		$(UI) info "Prettier não instalado; pulando validação."; \
	fi

audit:
	_sh=$$(command -v bash 2> "/dev/null" || command -v zsh 2> "/dev/null" || echo sh); \
	"$$_sh" -n environment.sh
	$(UI) step "[1/7] Auditando Setup..."
	PYTHONPYCACHEPREFIX="$${PYTHONPYCACHEPREFIX:-$$HOME/.cache/pycache}" PYTHONDONTWRITEBYTECODE=1 python3 Setup/.scripts/audit/all.py
	$(UI) step "[2/7] Auditando Profile..."
	PYTHONPYCACHEPREFIX="$${PYTHONPYCACHEPREFIX:-$$HOME/.cache/pycache}" PYTHONDONTWRITEBYTECODE=1 python3 Profile/.scripts/audit/all.py
	$(UI) step "[3/7] Validando sintaxe do Shell..."
	_sh=$$(command -v bash 2> "/dev/null" || command -v zsh 2> "/dev/null" || echo sh); \
	find Shell -name "*.sh" -not -path "*/.git/*" -exec "$$_sh" -n {} +; \
	if command -v luac > "/dev/null" 2>&1 && [ -f "Shell/target/windows/cmd/profile.lua" ]; then \
		luac -p Shell/target/windows/cmd/profile.lua; \
	fi
	$(UI) step "[4/7] Validando sintaxe e auditoria do Vault..."
	_sh=$$(command -v bash 2> "/dev/null" || command -v zsh 2> "/dev/null" || echo sh); \
	if [ -f "Vault/vault.sh" ]; then \
		find Vault -name "*.sh" -not -path "*/.git/*" -exec "$$_sh" -n {} +; \
		sh Vault/vault.sh audit; \
	else \
		$(UI) info "Vault privado ausente neste clone; pulando."; \
	fi
	$(UI) step "[5/7] Validando a Suíte de Editores (Sintaxe & Headless)..."
	(cd Editor/Helix && $(MAKE) test)
	_sh=$$(command -v bash 2> "/dev/null" || command -v zsh 2> "/dev/null" || echo sh); \
	find Editor -name "*.sh" -not -path "*/.git/*" -exec "$$_sh" -n {} + && $(UI) ok "Editor Shell Scripts: sintaxe POSIX OK"
	(cd Editor/NeoVim && $(MAKE) test)
	(cd Editor/Vim && $(MAKE) test)
	(cd Editor/Emacs && $(MAKE) test)
	$(UI) step "[6/7] Auditando Template..."
	PYTHONPYCACHEPREFIX="$${PYTHONPYCACHEPREFIX:-$$HOME/.cache/pycache}" PYTHONDONTWRITEBYTECODE=1 python3 Template/.scripts/audit/all.py
	$(UI) step "[7/7] Auditando skills, rules e AGENTS.md em todo o ecossistema..."
	for _r in . Shell Vault Editor/Emacs Editor/Helix Editor/NeoVim Editor/Vim; do \
		if [ -d "$$_r" ]; then \
			PYTHONDONTWRITEBYTECODE=1 python3 -B Template/.scripts/audit/skills.py --root "$$_r" || exit 1; \
		fi; \
	done
	$(UI) sub "[Trava] Verificando ausência de __pycache__ e *.pyc na árvore..."
	_py_junk="$$(find . -not -path "*/.git/*" \( -type d -name "__pycache__" -o -type f -name "*.py[cod]" \))"; \
	if [ -n "$$_py_junk" ]; then \
		$(UI) err "Arquivos __pycache__ ou *.py[cod] encontrados no repositório!"; \
		printf '%s\n' "$$_py_junk"; \
		exit 1; \
	fi
	$(UI) ok "Todas as auditorias estáticas aprovadas"

test:
	$(UI) step "Testando sintaxe de scripts do ecossistema..."
	_sh=$$(command -v bash 2> "/dev/null" || command -v zsh 2> "/dev/null" || echo sh); \
	for dir in Setup Vault Profile Editor; do \
		[ -d "$$dir" ] && find "$$dir" -name "*.sh" -not -path "*/.git/*" -exec "$$_sh" -n {} +; \
	done
	PYTHONPYCACHEPREFIX="$${PYTHONPYCACHEPREFIX:-$$HOME/.cache/pycache}" PYTHONDONTWRITEBYTECODE=1 python3 .scripts/test-sync-template.py
	if [ -d "Template/tests" ]; then (cd Template && $(MAKE) test); fi
	[ -d "Shell" ] && (cd Shell && $(MAKE) test)
	$(UI) ok "Sintaxe de todos os scripts validada"

fix-banners:
	$(UI) step "Normalizando réguas de banners em Setup e Profile..."
	PYTHONPYCACHEPREFIX="$${PYTHONPYCACHEPREFIX:-$$HOME/.cache/pycache}" PYTHONDONTWRITEBYTECODE=1 python3 Setup/.scripts/audit/banners.py --fix
	PYTHONPYCACHEPREFIX="$${PYTHONPYCACHEPREFIX:-$$HOME/.cache/pycache}" PYTHONDONTWRITEBYTECODE=1 python3 Profile/.scripts/audit/banners.py --fix
	$(UI) ok "Réguas de banners normalizadas"

bench:
	sh Shell/benchmark.sh

doctor:
	sh Setup/.scripts/audit/doctor.sh

ci: test audit lint-format
	$(UI) step "Medindo benchmark de inicialização do Shell..."
	(cd Shell && sh .githooks/pre-commit)
	$(UI) ok "Ecossistema 100% pronto para produção e commits"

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
	$(UI) step "Limpando artefatos, caches e ambientes virtuais no Environment..."
	for r in $(ALL_REPOS); do \
		if [ -e "$$r/Makefile" ]; then \
			(cd "$$r" && $(MAKE) clean) 2> "/dev/null" || true; \
		fi; \
	done
	rm -rf .venv
	find . -type d -name "__pycache__" -exec rm -rf {} + 2> "/dev/null" || true
	find . -type d -name ".pytest_cache" -exec rm -rf {} + 2> "/dev/null" || true
	find . -type d -name ".ruff_cache" -exec rm -rf {} + 2> "/dev/null" || true
	find . -type d -name ".mypy_cache" -exec rm -rf {} + 2> "/dev/null" || true
	$(UI) ok "Limpeza do Environment concluída"
