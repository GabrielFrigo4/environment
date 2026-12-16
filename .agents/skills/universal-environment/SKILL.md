---
name: universal-environment
description: >-
    ATIVE ao governar ou orquestrar o hub Universal Environment: gerenciar os 7 submódulos
    públicos, clone privado do Vault, alvo make do Makefile global, Template SSoT ou
    propagação de ENVIRONMENT.md e PRINCIPLES.md entre componentes.
---

# Universal Environment — Orquestrador do Ecossistema

Este guia define a governança, o isolamento entre bancada e produção e o fluxo operacional do hub `Environment` (4 Core + 4 Editors + `Template`).

## 1. Bancada de Desenvolvimento vs. Runtimes de Produção

O repositório `Environment` (`${WORKSPACE_DIR}/Environment`, resolvido dinamicamente) atua exclusivamente como bancada de desenvolvimento e orquestração:

1. **Isolamento de produção:** nenhum script ou config deste diretório deve ser consumido diretamente pelo SO.
2. **Sem symlinks para o hub:** não crie links simbólicos de configs do sistema apontando para dentro da bancada.
3. **Provisionamento canônico:** `make install` (ou `./environment.sh install`) provisiona cada repositório em seu caminho formal (`~/.local/share/shell`, `~/.local/share/profile`, `~/.local/share/setup`, `~/.local/share/vault`, `~/.emacs.d`, etc.).
4. **Ciclo de propagação:** edite na bancada, valide com `make test` e `make audit`, faça commit e push; atualize os runtimes via `git pull --ff-only` (ou `upsh`/`uprc`/`uped`/`upvt`), evitando `cp`/`rsync` manual que deixa o clone sujo.

## 2. Roteador Modular de Operações

Consulte os módulos especializados em `references/` sob demanda:

- [references/hub-operations.md](references/hub-operations.md): matriz de responsabilidades dos componentes, ciclo de vida dos 7 submódulos + `Vault`, propagação de `ENVIRONMENT.md`/`PRINCIPLES.md` e biblioteca semântica `_ui_*`.
- [references/runtime-hybrid.md](references/runtime-hybrid.md): runtime híbrido sob demanda (Python stdlib em `Setup/common/vm/_vm/` e `Shell/library/hypervisor/_hyp/`, FreeBSD `flua`, Bhyve e Linuxulator).

## 3. Invariantes de Engenharia

- **Modularização atômica:** receitas em `Setup` são idempotentes e escritas em POSIX `sh`, delegando lógica complexa de VM para `_vm/` (Python stdlib) e `flua` no FreeBSD.
- **Sensibilidade de display:** editores inspecionam capacidades gráficas em voo com degradação graciosa para raw TTY 16 cores.
- **Paridade multiplataforma:** 7 SOs de primeira classe (`Linux`, `FreeBSD`, `Windows`, `macOS`, `OpenBSD`, `NetBSD`, `illumos`).
- **Out-of-the-Box:** zero intervenções manuais de permissões ou lembretes pós-clonagem.

## 4. Quality Gates de Validação

```sh
git diff --check
git status
make status
make test
make audit
```
