# Operações de Submódulos e Documentação Canônica

Procedimentos operacionais para manutenção dos submódulos, sincronização de arquivos canônicos e convenções `_ui_*` no hub `Environment`.

## 1. Mapeamento de Responsabilidades

| Conteúdo                           | Destino Canônico         | Papel no Ecossistema                                               |
| :--------------------------------- | :----------------------- | :----------------------------------------------------------------- |
| Makefile global                    | `Environment`            | Orquestração de tarefas nos 8 repos filhos + `Template`            |
| `ENVIRONMENT.md` / `PRINCIPLES.md` | `Environment` (canônico) | Fonte única de verdade da arquitetura e princípios                 |
| `README.md` e `AGENTS.md` do hub   | `Environment`            | Apresentação e diretrizes locais do hub                            |
| `Template/`                        | `Environment/Template`   | `SSoT` de `.scripts/audit/`, `.githooks/`, CI e `AGENTS.md`        |
| Provisionamento do SO              | `Setup`                  | Receitas idempotentes e `_vm/` (Python stdlib)                     |
| Scripts e prompts de terminal      | `Shell`                  | Motor multi-shell, temas e `library/hypervisor/`                   |
| Segredos e chaves                  | `Vault`                  | Clone privado criptografado (`0700`/`0600`, fora do `.gitmodules`) |
| Dotfiles e governança IA           | `Profile`                | Configs declarativas, `agents/` (17 skills) e `gemini/` (7 skills) |
| Editores modais                    | `Editor/*`               | Runtimes soberanos de Emacs, Helix, NeoVim e Vim                   |

## 2. Gerenciamento de Submódulos

Atualização dos 7 submódulos públicos para o commit mais recente do upstream:

```sh
git submodule update --remote --merge
git add Setup Shell Profile Editor/Emacs Editor/Helix Editor/NeoVim Editor/Vim
git commit -m "chore(submodules): update to latest upstream"
```

Inicialização da bancada em novo host:

```sh
git clone --recurse-submodules "https://github.com/GabrielFrigo4/environment" "${WORKSPACE_DIR:-${HOME}/Workspace}/Environment"
cd "${WORKSPACE_DIR:-${HOME}/Workspace}/Environment"
make clone
make install
```

## 3. Propagação de Documentação Canônica

1. Edite `ENVIRONMENT.md` ou `PRINCIPLES.md` na raiz do `Environment`.
2. Execute `make sync-docs` para propagar para os 7 submódulos públicos e para `Vault` (mantendo `0600` no `Vault`).
3. Faça commit e `git push` em cada repositório individualmente (atualizando o ponteiro no hub apenas para os 7 submódulos públicos, nunca `Vault`).

## 4. Biblioteca Semântica de Terminal (`_ui_*`)

- `_ui_step`: início de etapa primária (`==>`).
- `_ui_sub`: subtarefa ou item em validação (`  ↳`).
- `_ui_ok`: conclusão bem-sucedida (`  ✔` em PTY / `  OK` em raw TTY/pipe).
- `_ui_warn`: alerta preventivo sem interrupção (`  ` em PTY / `  WARN` em raw TTY/pipe).
- `_ui_err`: falha crítica direcionada ao `stderr` (`  ✘` em PTY / `  FAIL` em raw TTY/pipe).
- `_ui_info`: informação contextual relevante (`  ` em PTY / `  INFO` em raw TTY/pipe).
- `_ui_banner`: linha de destaque estrutural (64 `=`).
