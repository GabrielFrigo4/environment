---
description: Regra canônica de Clean Code, comentários, docstrings agnósticas e portabilidade sh.
globs: "**/*"
always_on: true
---

# Clean Code, Comentários e Documentação Formal

O código do ecossistema deve ser autoexplicativo, coeso e determinístico. Nomes claros, funções curtas e retorno antecipado substituem explicações narrativas.

## Taxonomia Tripartite de Comentários

1. **Sistema (permitido):** shebangs (`#!/usr/bin/env sh`, `#!/usr/bin/env python3`), pragmas (`#pragma once`, diretivas de compilador/embed), diretivas de linter (`# shellcheck disable=...`, `# noqa`, `;;; -*- lexical-binding: t -*-`) e marcadores `# template:sync`.
2. **Estrutural 64/32 (permitido):**
    - Cabeçalho de topo nas linhas 2 a 4 com exatamente 64 hífens (`# ----------------------------------------------------------------`).
    - Seções internas com réguas de 32 colunas (`### ================================` e `### --------------------------------`) e títulos em MAIÚSCULO sem parênteses ou colchetes.
    - Seções em `.gitignore` com réguas de 64 sinais de igualdade (`# ================================================================`).
3. **Explicativo/narrativo/freestyle (proibido):** comentários descrevendo o que o código já expressa ou comentários desalinhados em código-fonte, configs, engines, sites VPS, exploits (sem quebrar o exploit) ou blocos de código dentro de Markdown.

## Engenharia Orientada a Dados (Rule of Representation)

- Dobre regras, mapeamentos, rotas e fluxos de _dispatch_ em tabelas/estruturas declarativas (**Data-Driven / Table-Driven Design**), evitando cadeias rígidas de `if/elif/switch`.
- Em C e _hot paths_, aplique **Data-Oriented Design (DOD)** com arrays contíguos e despacho por tabelas `static const`.

## Documentação Formal de Símbolos (Agnóstica de Linguagem)

Em qualquer linguagem que separe comentários narrativos de documentação formal (ex.: Python `"""..."""`, Lisp/Emacs Lisp, Rust `///`, Zig `///`, Elixir `@doc`, Julia, Go, JSDoc/TSDoc, Javadoc, Doxygen, C# XML, Ruby YARD), a documentação formal é **documentação**, não comentário.

- **Locais permitidos:** topo do módulo (uma curta), definições de tipo (classes, structs, enums, traits) e funções ou métodos. Nunca deixe _string literals_ soltas nem doc-comments avulsos no corpo do código.
- **Contrato:** use a sintaxe idiomática da linguagem, abra com frase direta no imperativo terminando com ponto final e documente parâmetros, retorno, efeitos colaterais e erros relevantes.
- **Nota de runtime (Python):** adote **`Python 3.11+` (`stdlib`)** como piso mínimo sem fixar versão na instalação, execute com `PYTHONDONTWRITEBYTECODE=1 PYTHONUTF8=1 PYTHONIOENCODING=utf-8 PYTHON_LAZY_IMPORTS=all python3 -B` e use **aprimoramento progressivo por detecção de capacidades em tempo de execução (estilo `IFUNC`)** via `_compat.py` (_opt-in_ sincronizado de `Template/.scripts/_compat.py` com `# template:sync`).

## Portabilidade Shell e Escapes ANSI

- **Scripts portáveis (`sh`):** em `Setup`, hooks e utilitários multi-SO, use `#!/usr/bin/env sh`, `set -eu`, aspas em variáveis e redirecionamentos (`> "/dev/null" 2>&1`), `printf` para formatação/escapes e **sem `local`** (compatível com `dash`, FreeBSD `sh`, NetBSD `sh` e illumos `ksh93`).
- **Shells interativos (`Shell`):** a Classe Ouro (`zsh`, `bash`, FreeBSD `sh`, OpenBSD `ksh`) aceita `local` dentro de funções interativas; `fish`, `nushell`, `pwsh` e CMD+Clink mantêm paridade de comandos.
- **Elevação segura:** verifique `doas` apenas quando `doas.conf` existir (`/etc/doas.conf`, `/usr/local/etc/doas.conf` ou `/usr/pkg/etc/doas.conf`); caso contrário, use `sudo`.
- **Escapes ANSI:** use `$'\e'` ou `\x1b` (em Makefiles: `$$'\e'`). Reserve notação octal exclusivamente para permissões POSIX (`chmod 0755`, `0644`, `0700`, `0600`, `umask 022`).
