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
- **Quality Gates Nativos & Runtime Híbrido:** Shims Git POSIX `sh` finos (`.githooks/`) delegando para módulos compartilhados em Python `3.11+` stdlib (`.scripts/{lib,hooks}/`, fonte única com `ci.yml`), suíte de auditoria estática (`.scripts/audit/`) e camada _opt-in_ `.scripts/_compat.py` para aprimoramento progressivo por detecção de capacidades em tempo de execução (estilo `IFUNC`).
- **Orquestração Padronizada:** Interface unificada e previsível através de `Makefile` POSIX silencioso.

---

## ⚡ Início Rápido

### Pré-requisitos

- Compilador ou runtime compatível com a stack do projeto.
- Shell compatível com a matriz suportada (`zsh`, `bash`, FreeBSD `sh`, OpenBSD `ksh`).
- Git (versão moderna).
- [Prettier](https://prettier.io/) (opcional, para formatação de Markdown e configs).

### Primeiros Passos

```sh
make hooks
make help
make build
make test
make ci
```

---

## 🛠️ Catálogo de Comandos do Makefile

O projeto adota a interface de comando padronizada do ecossistema:

```text
    make help                   Exibe o catálogo de comandos disponíveis
    make build                  Compila os artefatos em bin/ ou dist/
    make dev                    Executa a aplicação em modo interativo
    make check                  Valida sintaxe e tipos estaticamente
    make test                   Executa a suíte de testes automatizados
    make format                 Formata o código e documentação
    make prettier               Formata documentações Markdown com Prettier
    make lint                   Valida padrões de código sem alterar arquivos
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
│   └── _compat.py
├── docs/
├── src/
├── tests/
├── AGENTS.md
├── CONTRIBUTING.md
├── Makefile
├── PRINCIPLES.md
├── README.md
├── TODO.md
└── VERSION
```

- **`.agents/rules/`:** governança local e regras canônicas para agentes de IA (`clean-code`, `principles`).
- **`.githooks/` e `.github/`:** shims POSIX `sh` finos (`pre-commit` com slot nomeado `post-checks`, `commit-msg`) e workflows do GitHub Actions.
- **`.scripts/`:** auditoria estática (`audit/`), motor compartilhado de hooks e CI (`lib/`, `hooks/`), utilitários (`actions.py`, `ui.sh`) e `_compat.py` (fonte canônica _opt-in_ de compatibilidade `Python 3.11+` estilo `IFUNC`, propagada por `make sync-template` apenas onde o arquivo já existir com `# template:sync`).
- **`tests/`:** suíte `unittest` local do `Template` (`test_hooks.py`, executada via `make test` e mantida fora da propagação).
- **`docs/` e `src/`:** documentação técnica detalhada e código-fonte principal.
- **`AGENTS.md`, `CONTRIBUTING.md` e `PRINCIPLES.md`:** briefing de IA, guia de contribuição e os 22 princípios soberanos.
- **`Makefile`, `README.md`, `TODO.md` e `VERSION`:** orquestrador POSIX silencioso, portal inicial, roadmap e versão semântica.

---

## 📜 Governança & Licença

Este projeto segue as convenções e princípios definidos em [PRINCIPLES.md](PRINCIPLES.md) e [AGENTS.md](AGENTS.md).

Distribuído sob licença aberta [MIT](LICENSE).
