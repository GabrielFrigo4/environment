# 🗺️ Roadmap & Status — {{PROJECT_NAME}}

> **Status:** 🟡 **Em Desenvolvimento — Estrutura Base Pronta**
> {{PROJECT_DESCRIPTION}}

---

## 📊 Matriz de Maturidade

| Área                     |     Status     | Cobertura / Estado                                                  |
| :----------------------- | :------------: | :------------------------------------------------------------------ |
| **Arquitetura Base**     |   🟢 Estável   | Estrutura de diretórios, `Makefile` POSIX e governança configurados |
| **Emissão Visual TUI**   |   🟢 Estável   | Biblioteca semântica `.scripts/ui.sh` (`_ui_*`) integrada           |
| **Ganchos & Qualidade**  |   🟢 Estável   | Ganchos `.githooks/` e pipeline de CI/CD (`ci.yml`) ativos          |
| **Testes Automatizados** | 🟡 Em Evolução | Cobertura inicial via `make test` e `make ci`                       |
| **Documentação**         | 🟡 Em Evolução | `README.md`, `PRINCIPLES.md`, `CONTRIBUTING.md` e `AGENTS.md`       |

---

## 🛡️ Atributos Entregues

- **Governança & Padrões:** Repositório inicializado a partir do arquétipo canônico com `.githooks/`, `.scripts/ui.sh`, `.scripts/actions.py` e CI/CD sincronizados.

---

## 📌 Backlog & Próximas Evoluções

- [ ] **Definir escopo e módulos principais:** Preencher a matriz de maturidade e documentar a arquitetura em `README.md`.
- [ ] **Ampliar cobertura de testes (`make test`):** Adicionar testes unitários e de integração específicos do projeto.

---

> [!TIP]
> Para detalhes sobre a arquitetura e convenções de engenharia, consulte o [PRINCIPLES.md](PRINCIPLES.md) e o [README.md](README.md).
