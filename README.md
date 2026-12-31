# 🏛️ Universal Environment

> Hub orquestrador do **Quarteto de Produtividade** — ponto de entrada unificado para provisionamento, personalização e operação de estações de trabalho em Linux, FreeBSD, OpenBSD, NetBSD, macOS e Windows.

---

### 🏛️ O Quarteto de Infraestrutura

[![Setup](https://img.shields.io/badge/📦_Setup-Sistema_%26_Provisionamento-blue)](https://github.com/GabrielFrigo4/setup)
[![Shell](https://img.shields.io/badge/🐚_Shell-Terminal_Runtime-purple)](https://github.com/GabrielFrigo4/shell)
![Vault](https://img.shields.io/badge/🔐_Vault-Cofre_Privado-red)
[![Profile](https://img.shields.io/badge/🎨_Profile-Dotfiles_%26_IA-green)](https://github.com/GabrielFrigo4/profile)

### 📝 A Suíte de Editores

[![Emacs](https://img.shields.io/badge/GNU_Emacs-Elisp_%26_Org--Mode-indigo?logo=gnuemacs&logoColor=white)](https://github.com/GabrielFrigo4/emacs)
[![Helix](https://img.shields.io/badge/Helix-Modal_%26_LSP-black?logo=helix&logoColor=white)](https://github.com/GabrielFrigo4/helix)
[![NeoVim](https://img.shields.io/badge/NeoVim-Lua_%26_Kanagawa-green?logo=neovim&logoColor=white)](https://github.com/GabrielFrigo4/neovim)
[![Vim](https://img.shields.io/badge/Vim-Vimscript_%26_CodeDark-darkgreen?logo=vim&logoColor=white)](https://github.com/GabrielFrigo4/vim)

### 🖥️ Plataformas Homologadas

![Linux](https://img.shields.io/badge/Linux-Supported-blue?logo=linux&logoColor=white)
![FreeBSD](https://img.shields.io/badge/FreeBSD-Supported-red?logo=freebsd&logoColor=white)
![OpenBSD](https://img.shields.io/badge/OpenBSD-Supported-yellow?logo=openbsd&logoColor=white)
![NetBSD](https://img.shields.io/badge/NetBSD-Supported-orange?logo=netbsd&logoColor=white)
![macOS](https://img.shields.io/badge/macOS-Supported-black?logo=apple&logoColor=white)
![Windows](<https://img.shields.io/badge/Windows_(Native_/_MSYS2)-Supported-purple?logo=gitforwindows&logoColor=white>)
[![Roadmap](https://img.shields.io/badge/🗺️_Roadmap-TODO.md-teal)](TODO.md)
[![Contributing](https://img.shields.io/badge/🤝_Contributing-CONTRIBUTING.md-orange)](CONTRIBUTING.md)

> 🌐 **Site Oficial / One-Liner:** [https://env.gabrielfrigo.dev.br](https://env.gabrielfrigo.dev.br)
> 📖 **Arquitetura Unificada do Ecossistema:** Conheça a matriz completa de responsabilidades, ciclo de boot e segregação de privilégios em [ENVIRONMENT.md](ENVIRONMENT.md).
> 📜 **Princípios de Engenharia:** Conheça os 22 princípios de engenharia UNIX + Clean Code em [PRINCIPLES.md](PRINCIPLES.md).
> 🗺️ **Roadmap & Status do Ecossistema:** Acompanhe o planejamento estratégico e a matriz de status em [TODO.md](TODO.md).
> 🤝 **Guia de Contribuição & Bancada:** Instruções de setup, ganchos Git e quality gates em [CONTRIBUTING.md](CONTRIBUTING.md).

---

## 🧠 O que é o Environment?

O **Environment** é o **meta-repositório e hub orquestrador** que centraliza os 4 componentes do Quarteto de Produtividade e os 4 repositórios da Suíte de Editores. **Ele NÃO é um monorepo e NÃO é uma dependência runtime de produção**:

- **Em Produção (Descentralizado & Soberano):** O Environment **não precisa existir nem ser clonado**. Cada ferramenta (`Setup`, `Shell`, `Emacs`, `NeoVim`, `Profile`, `Vault`) é clonada diretamente em seu caminho canônico (`~/.local/share/setup`, `~/.local/share/profile`, `~/.local/share/vault`, `/usr/local/share/shell`, `~/.emacs.d`, `~/.config/nvim`, etc.) e opera de maneira 100% autônoma e desacoplada.
- **No Desenvolvimento (Hub do Arquiteto):** O Environment serve como o quartel-general de engenharia de Gabriel Frigo. Ele reúne os submódulos para permitir manutenção simultânea, auditoria cruzada (`make audit`), testes de sintaxe em lote (`make test`) e propagação da documentação canônica (`make sync-docs`).
- **O que é o `make bootstrap` (ou `./environment.sh clone`)?** É o orquestrador que clona e provisiona cada componente individual diretamente em suas posições canônicas nativas do sistema operacional, sem criar symlinks frágeis apontando para a pasta de desenvolvimento.
- **Axioma da Precedência Local sobre Global (Local > Global):** Em todo o ecossistema, o escopo mais específico prevalece: CLI > Variáveis de Ambiente (`$SHELL_REPO_DIR`, `$VAULT_DIR`, `$PROFILE_DIR`) > Projeto Local (`.agents/skills/`) > Usuário (`~/.local/share/profile`, `~/.local/share/vault`, `~/.gemini/config/skills/`) > Sistema Global (`/usr/local/share/`).

```mermaid
flowchart TD
    subgraph ENV ["🏛️ Environment (Hub Orquestrador)"]
        MK["⚙️ Makefile Global"]
        DOC["📖 ENVIRONMENT.md & PRINCIPLES.md"]
    end

    subgraph CORE ["🏛️ Quarteto de Infraestrutura"]
        SETUP["📦 Setup (Submodule)"]
        SHELL["🐚 Shell (Submodule)"]
        VAULT["🔐 Vault (Clone Privado)"]
        PROFILE["🎨 Profile (Submodule)"]
    end

    subgraph EDITORS ["📝 Suíte de Editores"]
        EMACS["🔮 Emacs (Submodule)"]
        HELIX["🧬 Helix (Submodule)"]
        NVIM["⚡ NeoVim (Submodule)"]
        VIM["📜 Vim (Submodule)"]
    end

    ENV --> CORE
    ENV --> EDITORS
    MK -->|"make clone / pull / status / uped"| CORE
    MK -->|"make clone / pull / status / uped"| EDITORS
```

---

## ⚡ Filosofia Out-of-the-Box (Zero-Friction)

Todo componente deste ecossistema (`Shell`, `Setup`, `Profile`, `Vault`, `Template` e a suíte de editores) nasce para funcionar **out-of-the-box**, sem micro-configurações manuais:

- **Provisionamento completo em um comando:** `lx`, `fb`, `ob`, `nb`, `ix` (VMs) e `fbc`, `lxc`, `ixc` (containers) auto-instalam dependências de host ausentes, baixam imagens oficiais verificadas, aplicam o perfil escolhido (`--env`, `--server`, `--dev`) e transferem/destravam `vault.key` automaticamente quando `--vault` é solicitado.
- **Compatibilidade Linux pronta para daemons:** no FreeBSD (Linuxulator) e no OmniOS (LX-branded Zones), `lxc` provisiona **Devuan + OpenRC** (padrão) ou **Alpine + OpenRC** (`--distro alpine`) com bloqueio preventivo contra `systemd`, garantindo que bancos de dados e serviços (`postgresql`, `mariadb`, `mongodb`, `nginx`) subam redondos de primeira via `rc-service`.
- **Camada base em Python `3.11+` (stdlib) e `flua`:** o `Python 3` (piso mínimo `3.11+`, sem versão fixada) é instalado na base pelo `Setup` (`base`, `shells` e `server`) sem dependências externas nem bytecode (`PYTHONDONTWRITEBYTECODE=1`), com fallback sob demanda quando o `Shell` roda isolado. Os núcleos aplicam **aprimoramento progressivo por detecção de capacidades em tempo de execução (estilo `IFUNC`)** via `_compat.py` (fonte canônica _opt-in_ em `Template/.scripts/_compat.py` com `# template:sync`, ativando primitivas de `3.12+` a `3.15+` e `PYTHON_LAZY_IMPORTS=all` com fallback transparente em `3.11`); no FreeBSD, a automação nativa complementa esse núcleo com **`flua`** (`/usr/libexec/flua`, embutido no _base system_ sem ports externos), cobrindo Jails/Bhyve (`Shell`), ZFS ARC, failover de rede e firewall PF (`Setup`) com carregamento defensivo (`pcall(require, ...)`).

## 📋 Arquitetura Híbrida (Submodules + Clone Privado)

| Repositório                                             | Tipo          | Visibilidade | Mecanismo                                     |
| :------------------------------------------------------ | :------------ | :----------- | :-------------------------------------------- |
| **[Setup](https://github.com/GabrielFrigo4/setup)**     | Git Submodule | 🟢 Público   | `git submodule update --init`                 |
| **[Shell](https://github.com/GabrielFrigo4/shell)**     | Git Submodule | 🟢 Público   | `git submodule update --init`                 |
| **[Profile](https://github.com/GabrielFrigo4/profile)** | Git Submodule | 🟢 Público   | `git submodule update --init`                 |
| **Vault**                                               | Clone Privado | 🔴 Privado   | `git clone` via SSH (requer chave autorizada) |
| **[Emacs](https://github.com/GabrielFrigo4/emacs)**     | Git Submodule | 🟢 Público   | `git submodule update --init`                 |
| **[Helix](https://github.com/GabrielFrigo4/helix)**     | Git Submodule | 🟢 Público   | `git submodule update --init`                 |
| **[NeoVim](https://github.com/GabrielFrigo4/neovim)**   | Git Submodule | 🟢 Público   | `git submodule update --init`                 |
| **[Vim](https://github.com/GabrielFrigo4/vim)**         | Git Submodule | 🟢 Público   | `git submodule update --init`                 |

> 💡 **Setup**, **Shell**, **Profile** e os 4 repositórios da **Suíte de Editores** são submódulos públicos acessíveis a qualquer visitante. O **Vault** é um repositório privado clonado separadamente — visitantes sem acesso receberão um aviso amigável sem interromper a operação.

---

## 🚀 Instalação Rápida & Autonomia Reentrante

### ⚡ One-Liner Oficial (`env.gabrielfrigo.dev.br`)

```sh
curl -fsSL https://env.gabrielfrigo.dev.br/install.sh | sh   # Linux / macOS / BSD / illumos
fetch -o - https://env.gabrielfrigo.dev.br/install.sh | sh   # FreeBSD base (sem curl)
```

```powershell
irm https://env.gabrielfrigo.dev.br/install.ps1 | iex    # Windows (PowerShell)
```

### 🗺️ Matriz Global de Caminhos e Resolução do Ecossistema

| Localização Canônica          | Paradigma / Privilégios        |          Shell           |      Profile       |       Vault        | Casos de Uso & Filosofia                                                                       |
| :---------------------------- | :----------------------------- | :----------------------: | :----------------: | :----------------: | :--------------------------------------------------------------------------------------------- |
| **`/usr/local/share/<repo>`** | Global / FHS (`root` / `sudo`) | 🟢 **Padrão de Sistema** | ⚠️ Não Recomendado | 🚫 Não Recomendado | Paridade de login entre `root` e admin. Desaconselhado para dotfiles e proibido para segredos. |
| **`~/.local/share/<repo>`**   | XDG Data (Rootless)            |    ⭐ **Recomendado**    | ⭐ **Recomendado** | ⭐ **Recomendado** | Isolamento total de usuário, conformidade XDG e padrão limpo para Linux, BSDs, macOS e MSYS2.  |
| **`~/.config/<repo>`**        | XDG Config (Rootless)          |      🔵 Alternativa      |   🔵 Alternativa   |   🔵 Alternativa   | Centralização sob `~/.config` para usuários que agrupam configurações no mesmo diretório.      |
| **`~/.<repo>`**               | Home Direta (Clássico UNIX)    |    ⚪ Fallback Legado    | ⚪ Fallback Legado | ⚪ Fallback Legado | Compatibilidade tradicional para sistemas UNIX legados sem XDG ou dotdirs na raiz da `$HOME`.  |

---

### 📦 Modo 1: Instalação Individual (Projetos 100% Autônomos)

Cada módulo opera de forma totalmente independente e pode ser clonado isoladamente sem qualquer dependência obrigatória ou aviso de erro:

| Módulo      | Comando de Instalação Rápida (One-Liner)                                                                                                                         | Destino Canônico                                                                    |
| :---------- | :--------------------------------------------------------------------------------------------------------------------------------------------------------------- | :---------------------------------------------------------------------------------- |
| **Setup**   | `curl -fsSL https://raw.githubusercontent.com/GabrielFrigo4/setup/main/bootstrap.sh \| sh` (ou `gh repo clone GabrielFrigo4/setup "${HOME}/.local/share/setup"`) | `~/.local/share/setup` (recomendado), `~/.config/setup` ou `~/.setup`               |
| **Shell**   | `git clone "https://github.com/GabrielFrigo4/shell" "${HOME}/.local/share/shell" && sh "${HOME}/.local/share/shell/install.sh" --pure`                           | `~/.local/share/shell` (recomendado), `~/.config/shell` ou `/usr/local/share/shell` |
| **Profile** | `git clone "https://github.com/GabrielFrigo4/profile" "${HOME}/.local/share/profile" && sh "${HOME}/.local/share/profile/profile.sh sync"`                       | `~/.local/share/profile` (recomendado), `~/.config/profile` ou `~/.profile`         |
| **Emacs**   | `git clone "https://github.com/GabrielFrigo4/emacs" "${HOME}/.emacs.d"`                                                                                          | `~/.emacs.d`                                                                        |
| **NeoVim**  | `git clone "https://github.com/GabrielFrigo4/neovim" "${HOME}/.config/nvim"`                                                                                     | `~/.config/nvim`                                                                    |
| **Helix**   | `git clone "https://github.com/GabrielFrigo4/helix" "${HOME}/.config/helix"`                                                                                     | `~/.config/helix`                                                                   |
| **Vim**     | `git clone "https://github.com/GabrielFrigo4/vim" "${HOME}/.vim" && ln -sf "${HOME}/.vim/vimrc" "${HOME}/.vimrc"`                                                | `~/.vim` e `~/.vimrc` (ou `~/vimfiles` no Windows)                                  |
| **Vault**   | `gh repo clone GabrielFrigo4/vault "${HOME}/.local/share/vault"` (fallback: `git clone "git@github.com:GabrielFrigo4/vault" "${HOME}/.local/share/vault"`)       | `~/.local/share/vault` (recomendado), `~/.config/vault` ou `~/.vault`               |

### 🏛️ Modo 2: Hub Central (Bancada de Desenvolvimento & Orquestração)

O repositório **Environment** (`~/Workspace/Environment`) é estritamente uma **bancada de desenvolvimento e orquestração**. Absolutamente **nada** em seu diretório deve ser consumido diretamente pelo SO hospedeiro como runtime.

Para inicializar a bancada e em seguida provisionar todos os runtimes soberanos em seus caminhos canônicos no sistema operacional:

```sh
git clone --recurse-submodules "https://github.com/GabrielFrigo4/environment" "${HOME}/Workspace/Environment"
cd "${HOME}/Workspace/Environment"
make clone
make test
make ci
make install
```

---

## ⚙️ Comandos do Makefile

| Comando                    | Ação                                                                     |
| :------------------------- | :----------------------------------------------------------------------- |
| `make clone`               | Inicializa submódulos de desenvolvimento e clona o Vault (defensivo)     |
| `make install`             | Clona e provisiona cada repositório soberano em seu caminho canônico     |
| `make bootstrap`           | Alias para `make install` (conveniência e compatibilidade)               |
| `make deploy`              | Alias para `make install` (conveniência e compatibilidade)               |
| `make update`              | Atualiza todas as instalações soberanas no SO (Shell, Profile, etc.)     |
| `make pull`                | Atualiza submódulos e sincroniza todos os repos com o upstream           |
| `make sync-docs`           | Propaga ENVIRONMENT.md e PRINCIPLES.md para os submódulos                |
| `make sync-template`       | Propaga Template estático, AGENTS.md (`<!-- template:sync -->`) e hooks  |
| `make sync-template-check` | Verifica drift do hub e submódulos em relação ao Template (`ONLY=`)      |
| `make scaffold`            | Gera novo repositório a partir de Template (`DIR=...` `NAME=...`)        |
| `make uped`                | Atualiza individualmente os 4 repositórios da Suíte de Editores          |
| `make upgit`               | Atualiza recursivamente todos os repositórios Git encontrados            |
| `make strip`               | Purga metadados (`.git*`, `*.md`) para modo Zero-Bloat                   |
| `make status`              | Exibe status Git resumido de todo o ecossistema (Core + Editores)        |
| `make hooks`               | Configura `.githooks` executáveis em todos os repositórios               |
| `make audit`               | Executa suítes de auditoria estática e conformidade em todos os repos    |
| `make test`                | Valida sintaxe POSIX, Zsh e headless em todos os scripts e editores      |
| `make bench`               | Mede latência de inicialização de shells e módulos (&lt; 64ms)           |
| `make doctor`              | Executa diagnóstico de integridade e sanity check pós-boot               |
| `make format`              | Formata recursivamente arquivos (MD, JSON, YAML, HTML, CSS) com Prettier |
| `make lint-format`         | Valida formatação recursiva com Prettier sem alterar arquivos            |
| `make ci`                  | Executa pipeline completa de testes, auditoria e pre-commit              |

---

## 📂 Estrutura do Repositório

```text
Environment/
├── Setup/          ← Submodule público (provisionamento de SO; setup.sh na raiz)
├── Shell/          ← Submodule público (motor de terminal; shell.sh na raiz)
├── Profile/        ← Submodule público (dotfiles, linters & IA; profile.sh na raiz)
├── Vault/          ← Clone privado (segredos criptografados; vault.sh na raiz)
├── Editor/
│   ├── Emacs/      ← Submodule público (GNU Emacs; emacs.sh na raiz)
│   ├── Helix/      ← Submodule público (Helix modal; helix.sh na raiz)
│   ├── NeoVim/     ← Submodule público (Neovim modular; neovim.sh na raiz)
│   └── Vim/        ← Submodule público (Vim clássico UNIX; vim.sh na raiz)
├── Template/       ← Arquétipo universal de scaffolding e auditoria
├── docs/           ← Portal canônico de runbooks técnicos
├── environment.sh  ← Interface CLI e orquestrador mestre do ecossistema
├── Makefile        ← Orquestrador global de automação
├── ENVIRONMENT.md  ← Manifesto canônico de arquitetura
├── PRINCIPLES.md   ← 22 Princípios de Engenharia
├── AGENTS.md       ← Briefing para agentes de IA
└── .agents/        ← Skills e regras operacionais para IAs
```

---

## 🔗 Documentação Canônica

- 🏛️ **[ENVIRONMENT.md](ENVIRONMENT.md)**: Arquitetura federada, matriz de responsabilidades e ciclo de boot.
- 📜 **[PRINCIPLES.md](PRINCIPLES.md)**: Os 22 Princípios de Engenharia e Clean Code do ecossistema.
- 🤝 **[CONTRIBUTING.md](CONTRIBUTING.md)**: Guia de contribuição, configuração de ganchos Git e quality gates.
- 🤖 **[AGENTS.md](AGENTS.md)**: Guia de contexto para agentes de IA (Antigravity, Claude, GPT).

---

## 🌐 Plataformas Suportadas (Out-of-the-Box)

- **7 SOs Cidadãos de Primeira Classe:** `Linux`, `FreeBSD`, `Windows`, `macOS`, `OpenBSD`, `NetBSD` e `illumos` — projetado para operar _out-of-the-box_ imediatamente após `git clone`.
