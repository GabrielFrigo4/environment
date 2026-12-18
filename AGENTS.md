# Universal Environment: AI Agent Briefing

> Repositório hub do ecossistema de Gabriel Frigo. Orquestra 4 repositórios de infraestrutura, 4 editores e o `Template` canônico para Linux, FreeBSD, OpenBSD, NetBSD, illumos, macOS e Windows.

## Repositórios Federados

| Repo                     | Visibilidade | Papel                                                    | Mecanismo        |
| :----------------------- | :----------- | :------------------------------------------------------- | :--------------- |
| [Setup](Setup/)          | Público      | Provisionamento multi-SO e VMs (`_vm/`)                  | Submódulo        |
| [Shell](Shell/)          | Público      | Shell interativo, runtime e hypervisor (`_hyp/`)         | Submódulo        |
| `Vault` (`Vault/`)       | Privado      | Cofre `git-crypt` e loaders multi-shell (`0700`/`0600`)  | Clone privado    |
| [Profile](Profile/)      | Público      | Dotfiles, formatadores, `agents/` e `gemini/`            | Submódulo        |
| [Emacs](Editor/Emacs/)   | Público      | Emacs Elisp, Org, Elpaca, Eglot e Tree-sitter            | Submódulo        |
| [Helix](Editor/Helix/)   | Público      | Editor modal Rust e LSP nativo                           | Submódulo        |
| [NeoVim](Editor/NeoVim/) | Público      | Editor modal Lua, Lazy.nvim e Mason                      | Submódulo        |
| [Vim](Editor/Vim/)       | Público      | Editor clássico UNIX e Vim-Plug                          | Submódulo        |
| [Template](Template/)    | Público      | Fonte única (SSoT) de hooks, CI, auditores e `AGENTS.md` | Diretório no hub |

## Regras Críticas do Hub

1. **Repositórios independentes:** commits, branches e pushes de `Setup`, `Shell`, `Vault`, `Profile` e `Editor/*` pertencem a cada sub-repositório. Depois de atualizar os filhos, atualize os ponteiros no hub.
2. **Privacidade do `Vault`:** nunca exponha valores de segredos em commits públicos. Em entregas de pacote no fluxo de trabalho, mantenha `Environment/Vault/` integrado com permissões `0700`/`0600` e push separado no repositório privado.
3. **Propagação (`sync-template` e `sync-docs`):** `ENVIRONMENT.md` e `PRINCIPLES.md` na raiz são autoritativos e propagados via `make sync-docs`. `make sync-template` propaga arquivos de `Template/` marcados com `template:sync`, preservando blocos `template:sync:local:start`..`end`.
4. **Bancada vs. produção (Zero-Dirty):** este repositório é apenas a bancada de desenvolvimento. Runtimes vivem em `~/.local/share/{setup,shell,profile,vault}`, `/usr/local/share/shell`, `~/.emacs.d`, `~/.config/nvim` e `~/.vim`, atualizados exclusivamente via `git pull --ff-only`. Nunca edite os symlinks `~/.gemini/config/{skills,rules}`; edite em `Profile/agents/`.
5. **Hermetismo e Out-of-the-Box:** deletar `.agents/` (`rm -rf .agents`) mantém 100% da operação. Tudo funciona logo após `git clone`, com modos no Git Index (`0755`/`0644`, e `0700`/`0600` no `Vault`), sem versões fixas e sem lembretes manuais para dependências obrigatórias.
6. **Shell portável vs. interativo:** scripts portáveis (`Setup`, hooks, utilitários) usam `#!/usr/bin/env sh`, `set -eu` e evitam `local` (compatíveis com `dash`, NetBSD `sh` e illumos `ksh93`). O `Shell` interativo foca na Classe Ouro (`zsh`, `bash`, FreeBSD `sh`, OpenBSD `ksh`) com paridade em `fish`, `nushell`, `pwsh` e CMD+Clink.
7. **Comentários e docstrings:** zero comentários narrativos em código, configs ou blocos Markdown (apenas _Sistema_ e _Estruturais 64/32_). Docstrings e doc-comments formais são documentação, não comentário, em qualquer linguagem que faça essa distinção. Em Python, use `PYTHONDONTWRITEBYTECODE=1 python3 -B` e `stdlib`.
8. **Delegação, checkpoints e CI:** em delegação multi-agente, carregue `multi-agent-orchestration` antes e herde o modelo ativo (`inherit`). Em hosts com snapshot nativo (`bectl`, ZFS/Btrfs/APFS/VSS), rode `checkpoint agent` antes de alterar `/etc`, `/boot` ou `hosts/`. Após `git push`, rode `make actions` e use `make actions-logs` em falhas; nunca rode `make actions-cancel` no hub após push em filhos.

## Comandos do Hub

| Comando                                 | Finalidade                                                                |
| :-------------------------------------- | :------------------------------------------------------------------------ |
| `make status` / `make pull`             | Status unificado e atualização de todos os repos                          |
| `make sync-docs` / `make sync-template` | Propaga docs canônicos e `Template/` (`sync-template-check` audita drift) |
| `make test` / `make audit` / `make ci`  | Testes, auditorias (incluindo skills/rules) e gate completo               |
| `make install` / `make update`          | Instala ou atualiza runtimes soberanos no SO                              |

## Referências

- [ENVIRONMENT.md](ENVIRONMENT.md) · [PRINCIPLES.md](PRINCIPLES.md) · [TODO.md](TODO.md) · [.agents/rules/environment.md](.agents/rules/environment.md) · [.agents/skills/](.agents/skills/)
