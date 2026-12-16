---
description: Regras de governança, isolamento bancada-produção, submódulos e orquestração do hub Universal Environment.
globs: "**/*"
always_on: true
---

# Universal Environment — Regras de Engenharia

Estas diretrizes aplicam-se a qualquer alteração no repositório hub `Environment`.

## 1. Hub Orquestrador e Isolamento da Bancada

- O `Environment` (`${WORKSPACE_DIR}/Environment`, resolvido dinamicamente) é exclusivamente **bancada de desenvolvimento, orquestração e documentação**, não runtime de produção.
- Nenhum script ou configuração residente no hub deve ser consumido diretamente pelo SO ou apontado por symlinks do sistema.
- Os 7 repositórios públicos (`Setup`, `Shell`, `Profile`, `Editor/Emacs`, `Editor/Helix`, `Editor/NeoVim`, `Editor/Vim`) são **Git Submodules**; edite e envie cada um individualmente.
- O `Vault` é um **clone privado** ignorado pelo `.gitignore`; nunca o adicione como submodule nem rastreie seu conteúdo no hub.
- O diretório `Template/` contém a fonte única de verdade (`SSoT`) propagada por `make sync-template`.
- **Ciclo de propagação (Bancada → Push → Pull em Produção):** edite na bancada, valide, faça commit e push; atualize clones de produção (`/usr/local/share/shell`, `~/.local/share/profile`, `~/.local/share/setup`, `~/.local/share/vault`, `~/.emacs.d`) via `git pull --ff-only` (ou `upsh`/`uprc`/`uped`/`upvt`), evitando cópias manuais que sujam o `git status`.

## 2. Documentação Canônica e Propagação

- `ENVIRONMENT.md` e `PRINCIPLES.md` nesta raiz são as cópias autoritativas do ecossistema.
- Após atualizar esses arquivos, execute `make sync-docs` para propagá-los aos repositórios filhos (incluindo `Vault`).
- `make sync-template` propaga `Template/AGENTS.md` e demais arquivos marcados com `<!-- template:sync -->` no topo, preservando arquivos sem marcador (como o `AGENTS.md` deste hub).

## 3. Makefile e Modelo Híbrido de Submódulos

- Operações globais (`make clone`, `make install`, `make pull`, `make status`, `make audit`, `make sync-docs`, `make sync-template`, `make ci`) passam pelo `Makefile`.
- `make clone` inicializa os 7 submódulos públicos (HTTPS em `.gitmodules`) e o clone defensivo do `Vault` (priorizando `gh`, fallback SSH).
- `make install` clona e provisiona os runtimes nos caminhos canônicos do SO.
- `make sync` não pertence ao hub; a sincronização de dotfiles ocorre no clone de produção do `Profile` (`~/.local/share/profile/profile.sh sync`).

## 4. Permissões, Elevação e Shell Ativo

- Permissões canônicas: `0644` para `Makefile`, docs e configs; `0755` apenas para `.githooks/*` e scripts executáveis com `#!` (como `environment.sh`).
- Nunca commite ou exponha conteúdos do `Vault` no hub.
- **Cascata de descoberta:** Variável Explícita → Diretório do Componente → XDG Data (`~/.local/share`) → XDG Config (`~/.config`) → Home (`~/.`) → Global FHS (`/usr/local/share`). Auto-cure permissões em voo (`0600` em chaves/segredos).
- **Elevação sob `set -eu`:** só selecione `doas` quando existir `/etc/doas.conf`, `/usr/local/etc/doas.conf` ou `/usr/pkg/etc/doas.conf`; caso contrário use `sudo` (conforme `Template/.agents/rules/clean-code.md`).
- **Shift seguro:** proteja todo `shift N` sob `set -e` com `[ "$#" -ge N ] && shift N`.
- **Invocação pelo shell ativo:** delegue rotinas interativas em `kebab-case` via `command -v "$(_detect_shell)" || command -v zsh || command -v bash || command -v sh`, evitando `dash`.

## 5. Comentários, Banners e Checklist

- Siga `Template/.agents/rules/clean-code.md`: zero comentários narrativos; cabeçalho de 64 hífens nas linhas 2 a 4; réguas de 32 colunas em MAIÚSCULO sem parênteses; docstrings/doc-comments formais preservados.
- Antes de concluir qualquer alteração no hub:
    1. `git diff --check` (0 erros).
    2. `git status` (apenas arquivos do hub e ponteiros de submódulos alterados).
    3. `make status` e `make audit` (`[1/7]` a `[7/7]`).
