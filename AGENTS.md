# 🏛️ Universal Environment — AI Agent Briefing

> Este é o **repositório hub** do **Quarteto de Produtividade** de Gabriel Frigo. Ele orquestra 4 repositórios independentes que, juntos, provisionam, personalizam e operam estações de trabalho em Linux, FreeBSD, OpenBSD, NetBSD, macOS e Windows.

---

## 🧭 Identidade e Papel

O **Environment** é o **orquestrador e ponto de entrada** do ecossistema. Ele **NÃO** contém código executável de produção — esse papel pertence aos 4 sub-repositórios. O Environment contém:

- **Makefile global** para operações simultâneas nos 4 repos
- **Documentação canônica** (`ENVIRONMENT.md`, `PRINCIPLES.md`) — fonte da verdade do ecossistema
- **Submódulos Git** para os 3 repos públicos (`Setup`, `Shell`, `Profile`)
- **Clone privado** do `Vault` (ignorado pelo `.gitignore`)

---

## 📦 Os Repositórios Federados

### 🏛️ O Quarteto de Infraestrutura (Core)

| Repo                    | Visibilidade | Papel                                                 | Mecanismo no Environment      |
| :---------------------- | :----------- | :---------------------------------------------------- | :---------------------------- |
| **[Setup](Setup/)**     | Público      | Provisionamento de SO com privilégios (`sudo`/`doas`) | Git Submodule                 |
| **[Shell](Shell/)**     | Público      | Motor interativo de terminal, prompts < 64ms          | Git Submodule                 |
| **Vault** (`Vault/`)    | **Privado**  | Cofre criptográfico de segredos e chaves SSH          | Clone privado (`.gitignored`) |
| **[Profile](Profile/)** | Público      | Dotfiles declarativos, editores, skills de IA         | Git Submodule                 |

### 📝 A Suíte de Editores (Tools)

| Repo                         | Visibilidade | Papel                                                    | Mecanismo no Environment |
| :--------------------------- | :----------- | :------------------------------------------------------- | :----------------------- |
| **[Emacs](Editor/Emacs/)**   | Público      | Ambiente extensível Elisp, Org-mode, EAF e IA            | Git Submodule            |
| **[Helix](Editor/Helix/)**   | Público      | Editor modal pós-moderno em Rust com LSP nativo          | Git Submodule            |
| **[NeoVim](Editor/NeoVim/)** | Público      | Editor modal em Lua, FHS, Lazy.nvim, Mason LSP, Kanagawa | Git Submodule            |
| **[Vim](Editor/Vim/)**       | Público      | Editor clássico UNIX, Vim-Plug e tema CodeDark           | Git Submodule            |

---

## ⚠️ Regras Críticas para Agentes de IA

1. **Cada repo é independente:** Ao editar código de um sub-repo (Setup, Shell, Vault, Profile), você está operando dentro daquele repositório Git. Commits e branches são do sub-repo, não do Environment.
2. **Documentação canônica e Fonte Única de Templates Estáticos (`sync-template` / `sync-docs`):** O `ENVIRONMENT.md` e `PRINCIPLES.md` **nesta raiz** são as versões autoritativas e são propagados via `make sync-docs`. Em paralelo, `make sync-template` (`.scripts/sync-template.py`) varre intencionalmente `$WORKSPACE_ROOT` (padrão `..`) para manter todos os arquivos estáticos de governança (`PRINCIPLES.md`, `CONTRIBUTING.md`, `LICENSE`, `.editorconfig`, `.gitattributes`, `.gitignore` opt-in, `.prettierrc`, `.githooks/*`, `.github/workflows/ci.yml`, `.scripts/audit/*` e `AGENTS.md` padrão) sincronizados a partir de `Template/` (_Single Source of Truth_, não um vazamento). A atualização automática exige o marcador **`template:sync`** no topo do arquivo de destino (`<!-- template:sync -->` em Markdown; `# template:sync` em código/config); blocos locais delimitados por **`template:sync:local:start`**..**`template:sync:local:end`** (ou cauda **`template:sync:local`** até EOF) são preservados em sincronização híbrida, enquanto remover o marcador de topo congela o arquivo inteiro em regime _opt-out_.
3. **Vault é privado:** NUNCA mencione conteúdos específicos do Vault em commits públicos do Environment.
4. **Makefile é o orquestrador:** Operações globais (`make pull`, `make status`, `make audit`, `make install`) devem ser executadas a partir da raiz do Environment.
5. **Hermetismo de Produção & Invariante `rm -rf .agents`:** O ecossistema é 100% soberano e independente de ferramentas de IA. Código de produção (scripts, Makefiles, hooks, dotfiles, loaders) não deve depender de arquivos em `.agents/` ou `skills/`. Se o diretório `.agents/` for deletado (`rm -rf .agents`), o repositório continua operando com 100% de integridade.
6. **Bancada de Desenvolvimento vs. Runtimes de Produção:** O repositório **Environment** (`$WORKSPACE_DIR/Environment` ou `~/Workspace/Environment`) é **exclusivamente uma bancada de desenvolvimento e orquestração**. Nenhum artefato no diretório do Environment deve ser consumido diretamente pelo sistema operacional hospedeiro. Em produção, cada ferramenta opera soberanamente em sua localização canônica (`Setup` em `~/.local/share/setup`, `Shell` em `/usr/local/share/shell` ou `~/.local/share/shell`, `Profile` em `~/.local/share/profile`, `Vault` em `~/.local/share/vault`, `Emacs` em `~/.emacs.d`, `NeoVim` em `~/.config/nvim`, etc.). Não crie symlinks de dotfiles que apontem para o Environment. A instalação deve ser feita via `make install`.
7. **Invariante de Clonagem "Out-of-the-Box" (Zero-Tweaks Git Invariant):** O ecossistema deve funcionar imediatamente após `git clone`, sem etapas manuais pós-clone (como `chmod +x` manual). Permissões octais canônicas devem estar registradas no Git Index (`0755` para executáveis/scripts/hooks, `0644` para arquivos de configuração e documentação, `0700`/`0600` no Vault). Scripts devem aplicar self-healing de permissões se clonados sob filesystems que não preservam bits POSIX.
8. **Padrão Universal de Emissão de UI (`_ui_*`):** Saídas interativas de status ou etapas no Shell (UNIX) e perfis de terminal do Profile (Windows) devem utilizar a biblioteca semântica `_ui_*` (`_ui_step`, `_ui_sub`, `_ui_ok`, `_ui_warn`, `_ui_err`, `_ui_info`, `_ui_banner`). Não use `echo` ad-hoc com emojis sem formatação padronizada.
9. **Governança de Roadmap & Status:** Cada repositório mantém seu [TODO.md](TODO.md) canônico com matriz de cobertura e backlog.
10. **Matriz de Shells Suportada (2 Classes):** **Classe Ouro (POSIX/BSD):** `zsh`, `bash`, FreeBSD `sh` e OpenBSD `ksh` (com uso padrão de `local` dentro de funções, sem vazamento de escopo). **Classe Alternativa (Paridade):** `fish`, `nushell`, `pwsh` e `cmd`+Clink (+ `aweshell`). Interpretadores restritos (`dash`, NetBSD `sh`, illumos `ksh93`) estão fora de escopo.
11. **Ciclo Canônico de Propagação (Bancada -> Git Push -> Git Pull em Produção) & Cascata de Fallback:**
    - **Bancada Preferencial de Edição:** Alterações em componentes federados devem ser feitas na bancada detectada dinamicamente (`$WORKSPACE_DIR/Environment/<Componente>` ou `~/Workspace/Environment/<Componente>`). Projetos independentes fora do runtime já operam como sua própria bancada.
    - **Validação Local & Envio:** Testes sintáticos e quality gates (`make test`, `make ci`, `make audit`) rodam na bancada antes de commit e push ao upstream no GitHub.
    - **Atualização Canônica em Produção:** Os clones de produção (`~/.local/share/setup`, `/usr/local/share/shell`, `~/.local/share/profile`, `~/.local/share/vault`, `~/.emacs.d`, `~/.config/nvim`, `~/.vim`) recebem atualizações **exclusivamente via `git pull`** (ou `upstp`, `upsh`, `uprc`, `uped`, `make update`).
    - **Atenção Crítica aos Links de IA (`~/.gemini/config/`):** Os caminhos `~/.gemini/config/skills` e `~/.gemini/config/rules` são **links simbólicos diretos para o clone de runtime do Profile (`~/.local/share/profile/agents/`)**. NUNCA edite ou crie arquivos nesses caminhos virtuais; edite fisicamente na bancada do `Profile` (`agents/skills/` e `agents/rules/`).
    - **Banimento de `cp` / `rsync` e Invariante Zero-Dirty:** Nunca copie arquivos avulsos para diretórios de produção e mantenha `git status` 100% limpo nos clones de runtime (qualquer divergência anômala deve ser revertida com `git restore . && git clean -fd`).
    - **Fallback Sem Bancada:** Se a máquina (ex: servidor/container) não possuir bancada para o componente e não houver risco de divergência, é admitido editar, comitar e dar `push` diretamente no clone isolado mantendo o git limpo; em caso de dúvida, pergunte ao usuário via `ask_question`.
12. **Refatoração Sem Legado (Clean-Break / Zero-Cruft Invariant):** O ecossistema é monousuário soberano. Não mantenha shims temporários, wrappers obsoletos ou aliases de transição ao renomear variáveis, comandos ou caminhos. Toda refatoração deve ser direta, atômica e limpa (_clean break_).
13. **Execução Nativa no Host & Detecção Dinâmica de SO:** O agente opera diretamente no sistema operacional hospedeiro ativo (FreeBSD, Linux ou Windows — sem assumir execução dentro de VM Bhyve ou Linux guest). Antes de invocar ferramentas específicas de plataforma (como `stat`, `sed`, `pkg`, `sysctl`, `pfctl`), detecte o ambiente real em tempo de execução (`uname -s`) e respeite as diferenças BSD/GNU ao editar scripts multiplataforma.
14. **Simetria de Escopo & Não-Assimetria de Subgrupo na Documentação:** Se um comportamento, protocolo ou invariante pertence a todo um grupo de componentes (ex: loaders do Vault, shells suportados, suíte de editores), documente-o no nível do grupo (documento de arquitetura, README do módulo pai ou especificação geral). É proibido registrar uma propriedade universal na descrição de um arquivo ou sub-membro específico como se fosse uma peculiaridade exclusiva dele, evitando a criação de falsas assimetrias. Um sub-membro só deve receber documentação específica se implementar o comportamento de forma mais especializada, detalhada ou otimizada.
15. **Taxonomia Tripartite de Comentários:** O código adota estritamente três categorias: 1. Comentários de Sistema = PERMITIDOS (shebangs, pragmas, linters); 2. Comentários Estruturais de 64/32 colunas = PERMITIDOS (cabeçalhos de 64 `-`, seções de 32 colunas `### ===` e `### ---` com títulos em MAIÚSCULO, réguas de 64 `=` em `.gitignore` com títulos em MAIÚSCULO, sem vazamento); 3. Comentários Explicativos/Narrativos = PROIBIDOS em código, configs E blocos de código dentro de Markdowns.
16. **Governança Multi-Agente (Orquestração):**
    - _Gatilho Semântico de Orquestração:_ Ao identificar requisições de delegação multi-agente ou paralelização de execução em subagentes, carregue e siga obrigatoriamente a skill global `multi-agent-orchestration` ANTES de invocar qualquer tool de delegação.
    - _Bloqueio de `native_swarm` e Polling via Cron:_ É vedado invocar a tool `swarm` por iniciativa própria (restrita a pedidos com a palavra literal `"swarm"`). É proibido utilizar `schedule` (cron) para monitoramento periódico de agentes.
    - _Herança Dinâmica & Papéis Semânticos Agnósticos:_ Em chamadas de delegação (`invoke_subagent`, `swarm`), utilize por padrão a herança nativa do modelo ativo da sessão (`Model: 'inherit'` ou omissão explícita) — ou o tier rápido nativo exposto pelo runtime atual, sem fixar nomes comerciais ou versões. Estruture a delegação nos papéis _Master Orchestrator / Planner Agent_, _Specialist Sub-Agent / Execution Worker_ e _Adversarial Verifier / QA Agent_.
17. **Pontos de Restauração Nativos (`checkpoint agent`):** Se o host possuir backend nativo de ponto de restauração (ex: FreeBSD bare-metal root-on-ZFS com `bectl`, ZFS/Btrfs/APFS/VSS), execute `checkpoint agent` (ou `Setup/freebsd/common/system/restore.sh checkpoint agent`) antes de alterações sensíveis no SO (`/etc`, `/boot`, `sysrc`, `pkg`, `hosts/<host>-freebsd.sh`), mantendo rotação estrita 1-para-1 no slot `env-auto-agent-*` (em sistemas sem suporte, o comando é no-op seguro).
18. **CI Pós-Push (`make actions`):** Após qualquer `git push`, rode `make actions` (ou `make actions-audit`) para confirmar que todos os workflows ficaram verdes e use `make actions-logs` em falhas; nunca execute `make actions-cancel` no hub logo após push em repositórios filhos.

---

## ⚡ Filosofia Out-of-the-Box (Zero-Friction)

Todo componente deste ecossistema (`Shell`, `Setup`, `Profile`, `Vault`, `Template` e a suíte de editores) nasce para funcionar **out-of-the-box**, sem micro-configurações manuais:

- **Provisionamento completo em um comando:** `lx`, `fb`, `ob`, `nb`, `ix` (VMs) e `fbc`, `lxc`, `ixc` (containers) auto-instalam dependências de host ausentes, baixam imagens oficiais verificadas, aplicam o perfil escolhido (`--env`, `--server`, `--dev`) e transferem/destravam `vault.key` automaticamente quando `--vault` é solicitado.
- **Compatibilidade Linux pronta para daemons:** no FreeBSD (Linuxulator) e no OmniOS (LX-branded Zones), `lxc` provisiona **Devuan + OpenRC** com bloqueio preventivo contra `systemd`, garantindo que bancos de dados e serviços (`postgresql`, `mariadb`, `mongodb`, `nginx`) subam redondos de primeira via `rc-service`.

## 🛡️ Regra da Proatividade e Correção Contínua (Boy Scout Rule)

O agente de IA atua de forma proativa na manutenção e aplicação dos padrões canônicos deste repositório.

Ao identificar linhas ou artefatos fora dos padrões estabelecidos:

1. **Notificar concisamente** o usuário sobre o ajuste realizado.
2. **Corrigir a inconformidade**, aplicando o padrão correspondente:
    - **Taxonomia Tripartite de Comentários:** Eliminar comentários explicativos óbvios em código, configs e blocos de código em Markdowns, preservando exclusivamente comentários de sistema e delimitadores estruturais (64/32 colunas).
    - **Banners Estruturais:** Ajustar réguas para exatamente 64 hífens no topo ou 32 caracteres com `### ` no corpo (ou 64 `=` em `.gitignore`), com títulos sempre em MAIÚSCULO.
    - **Portabilidade POSIX:** Substituir bashismos (`[[ ]]`, `&>`, arrays, `source`) por sintaxe estrita POSIX `sh`.
    - **Shebang Universal:** Garantir sempre `#!/usr/bin/env sh` ou `#!/usr/bin/env python3`.
    - **Sequências ANSI & Escapes:** Não use octais (`\033`, `\001`) para caracteres ou escapes. Use `[ -t 1 ] && echo -n $'\e...'` ou notação hexadecimal (`\x01`, `\x1b`). Octal é exclusivo para permissões POSIX (`chmod 0755`, `chmod 0644`, `umask`).
    - **Redirecionamento Seguro:** Envolver destinos em aspas duplas (ex: `> "/dev/null" 2>&1`).
    - **Makefiles:** Assegurar cabeçalho `.POSIX: .SILENT:`, `MAKEFLAGS += --no-print-directory -s`, alinhamento estético de variáveis e zero `@` redundante.
    - **Permissões Canônicas:** Aplicar 4 dígitos octais (`chmod 0755`, `chmod 0644`, `chmod 0700`, `chmod 0600`).
    - **Invariante Out-of-the-Box:** Garantir modos octais corretos no Git Index e auto-cura em tempo de execução sem requerer intervenção manual pós-clone.
    - **Emissão Semântica de UI:** Substituir `echo` avulsos com emojis pelas rotinas canônicas `_ui_*`.
    - **Antifragilidade & Resiliência:** Resolução ativa de caminhos em cascata, auto-cura de permissões (0600 em chaves/segredos) e validação defensiva de pré-requisitos.
    - **Curadoria Cognitiva:** Capturar decisões estruturais e regras tácitas em skills locais compactas (`.agents/skills/`), mantendo-as atualizadas e expurgando ruído obsoleto.
    - **Refatoração Sem Legado:** Expurgar aliases obsoletos, variáveis mortas e shims de compatibilidade em renomeações.
    - **Elevação Antifrágil & Shift Seguro:** Usar o bloco explícito `if [ "$(id -u)" -ne 0 ]` para resolução de `ELEVATE` (evitando término fatal sob `set -e` como root) e proteger todo comando `shift` com validação prévia de parâmetros (`[ "$#" -ge N ] && shift N`).
    - **Simetria de Documentação:** Mover regras ou invariantes universais documentadas erroneamente em sub-membros específicos para o documento de arquitetura do grupo correspondente, eliminando falsas assimetrias.

---

## 🚀 Comandos de Verificação Rápida (Quality Gates)

| Comando          | Finalidade Operacional                                                   |
| :--------------- | :----------------------------------------------------------------------- |
| `make help`      | Exibe o catálogo de comandos do orquestrador central                     |
| `make status`    | Exibe o status Git unificado de todos os submódulos e repositórios       |
| `make audit`     | Executa as suítes de auditoria estática em todos os sub-repositórios     |
| `make pull`      | Sincroniza e atualiza todos os repositórios federados (`Setup`, `Shell`) |
| `make sync-docs` | Propaga `ENVIRONMENT.md` e `PRINCIPLES.md` canônicos para os sub-módulos |
| `make hooks`     | Configura e ativa os ganchos Git em todos os repositórios                |
| `make ci`        | Executa suíte de validação e testes integrados no ecossistema            |
| `make install`   | Instala componentes em produção a partir do clone canônico soberano      |

---

## 📖 Referências Obrigatórias

Antes de qualquer modificação neste ecossistema, consulte:

- **[ENVIRONMENT.md](ENVIRONMENT.md)**: Arquitetura federada, matriz de responsabilidades e ciclo de boot
- **[PRINCIPLES.md](PRINCIPLES.md)**: Os 22 Princípios de Engenharia UNIX + Clean Code
- **[TODO.md](TODO.md)**: Planejamento estratégico e matriz de status operacional
- **[.agents/rules/principles.md](.agents/rules/principles.md)**: Regras específicas do Environment
- **[.agents/skills/](.agents/skills/)**: Runbooks operacionais para o hub
