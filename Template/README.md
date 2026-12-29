# 🚀 {{PROJECT_NAME}}

> {{PROJECT_DESCRIPTION}}

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](#)
[![POSIX Compatible](https://img.shields.io/badge/POSIX-Compatible-success.svg)](#)
[![Status: Development](https://img.shields.io/badge/Status-Development-orange.svg)](#)

---

## 📖 Visão Geral

O **{{PROJECT_NAME}}** é projetado sob os 22 princípios soberanos de engenharia, priorizando modularidade, clareza, ausência de complexidade acidental e independência de infraestruturas proprietárias.

### 🌟 Destaques de Arquitetura

- **Simplicidade Inerente:** Zero dependências desnecessárias; foco em código autoexplicativo e manutenível.
- **Multi-SO por Padrão (7 Plataformas):** Nasce compatível _out-of-the-box_ com `Linux`, `FreeBSD`, `Windows`, `macOS`, `OpenBSD`, `NetBSD` e `illumos` (salvo especialização explícita).
- **Quality Gates Nativos & Runtime Híbrido:** Shims Git POSIX `sh` finos (`.githooks/`) delegando para módulos compartilhados em Python `3.11+` stdlib (`.scripts/{lib,hooks,tasks}/`, fonte única com `ci.yml` e `Makefile`), suíte de auditoria estática (`.scripts/audit/`) e camadas _opt-in_ `.scripts/_compat.py` e `.scripts/_ui.py` para aprimoramento progressivo por detecção de capacidades em tempo de execução (estilo `IFUNC`).
- **Orquestração Padronizada:** Interface unificada através de `Makefile` POSIX híbrido (`# template:sync`) com slots nomeados e entrypoint direto `py -3 -B .scripts/tasks` para Windows nativo sem `make`.

---

## ⚡ Início Rápido

### Pré-requisitos

- Compilador ou runtime compatível com a stack do projeto.
- Shell compatível com a matriz suportada (`zsh`, `bash`, FreeBSD `sh`, OpenBSD `ksh`).
- Git (versão moderna) e Python `3.11+` para hooks, tarefas e auditorias.
- [Prettier](https://prettier.io/) (opcional, para formatação de Markdown e configs).

### Primeiros Passos

```sh
make hooks
make help
make build
make test
make ci
```

No Windows nativo sem `make`:

```sh
py -3 -B .scripts/tasks hooks
py -3 -B .scripts/tasks help
py -3 -B .scripts/tasks test
```

---

## 🛠️ Catálogo de Comandos do Makefile

O projeto adota a interface de comando padronizada do ecossistema:

```text
    make help                   Exibe o catálogo de comandos disponíveis
    make build                  Compila os artefatos em bin/ ou dist/
    make dev                    Executa a aplicação em modo interativo
    make check                  Valida sintaxe e tipos estaticamente
    make test                   Executa a suíte de testes automatizados e doctests
    make doctest                Executa doctests Python filtrados via AST
    make audit                  Executa a suíte canônica de auditoria estática
    make format                 Formata o código e documentação
    make prettier               Formata arquivos suportados com Prettier
    make lint                   Valida formatação com Prettier sem alterar arquivos
    make lint-format            Alias para lint (verificação Prettier)
    make hooks                  Configura e aplica permissões em .githooks/
    make ci                     Executa pipeline completa de validação local
    make clean                  Remove artefatos de build e arquivos temporários
```

---

## 🗂️ Estrutura do Repositório

```text
.
├── .agents/
│   └── rules/
├── .githooks/
├── .github/
├── .scripts/
│   ├── audit/
│   ├── hooks/
│   ├── lib/
│   ├── tasks/
│   ├── _compat.py
│   └── _ui.py
├── site/
├── tests/
├── .prettierignore
├── AGENTS.md
├── CONTRIBUTING.md
├── init.sh
├── LICENSE
├── Makefile
├── PRINCIPLES.md
├── README.md
├── TODO.md
└── VERSION
```

- **`.agents/rules/`:** governança local e regras canônicas para agentes de IA (`clean-code`, `principles`).
- **`.githooks/` e `.github/`:** shims POSIX `sh` finos (`pre-commit` com slot nomeado `post-checks`, `commit-msg`) e workflows do GitHub Actions.
- **`.scripts/`:** auditoria estática (`audit/`), motor compartilhado de hooks, CI e tarefas (`lib/`, `hooks/`, `tasks/`), utilitários (`actions.py`, `ui.sh`) `_compat.py` (compatibilidade `Python 3.11+` estilo `IFUNC`) e `_ui.py` (motor de UI semântica em 3 níveis e lookup canônico `os_icon`, ambos propagados em modo _opt-in_ por `make sync-template` apenas onde já existirem com `# template:sync`).
- **`site/`:** template base do design system do ecossistema (`eco-theme.css`, `eco-nav.js`, `index.html.tmpl`, `og.svg.tmpl`) e gerador `new_site.py`.
- **`tests/`:** suíte `unittest` local do `Template` (`test_flua_and_schema.py`, `test_hooks.py`, `test_tasks.py`, `test_ui.py`, executada via `make test` e mantida fora da propagação).
- **`.prettierignore`, `AGENTS.md`, `CONTRIBUTING.md`, `init.sh`, `LICENSE` e `PRINCIPLES.md`:** exclusões base sincronizadas do Prettier, briefing de IA, guia de contribuição, inicializador POSIX portável, licença MIT e os 22 princípios soberanos.
- **`Makefile`, `README.md`, `TODO.md` e `VERSION`:** orquestrador POSIX silencioso híbrido (`# template:sync`), portal inicial, roadmap e versão semântica.

---

## 📜 Governança & Licença

Este projeto segue as convenções e princípios definidos em [PRINCIPLES.md](PRINCIPLES.md) e [AGENTS.md](AGENTS.md).

Distribuído sob licença aberta [MIT](LICENSE).
