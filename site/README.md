# Environment Homepage (`env.gabrielfrigo.dev.br`)

Landing page estática e artefatos de bootstrap versionados em `Environment/site/`, publicados em arquitetura **Static-First no GitHub Pages** (`.github/workflows/pages.yml`).

## Comandos de Instalação Oficiais

Endpoints estáticos explícitos publicados na raiz do GitHub Pages:

- Unix / POSIX (`Linux`, `macOS`, `BSD`, `illumos`):
    - `curl -fsSL https://env.gabrielfrigo.dev.br/install.sh | sh`
- FreeBSD base (sem `curl`):
    - `fetch -o - https://env.gabrielfrigo.dev.br/install.sh | sh`
- Windows (PowerShell):
    - `irm https://env.gabrielfrigo.dev.br/install.ps1 | iex`
    - Aliases mantidos no Pages: `/win` e `/ps1`.

## Publicação (GitHub Pages) & Referência Opcional (Caddy)

| Alvo                          | Origem                        | Raiz `/`                                        | Rotas explícitas                              | Observações                                                                                                     |
| ----------------------------- | ----------------------------- | ----------------------------------------------- | --------------------------------------------- | --------------------------------------------------------------------------------------------------------------- |
| **GitHub Pages (primário)**   | `.github/workflows/pages.yml` | Sempre serve `index.html` (`text/html`)         | `/install.sh`, `/install.ps1`, `/win`, `/ps1` | CDN global, TLS automático, zero manutenção de VPS; scripts vêm direto de `install.sh` e `Setup/.../setup.ps1`. |
| **VPS Alpine / Caddy (opc.)** | `site/Caddyfile.snippet`      | Negociação RFC 9110 por `Accept` e `User-Agent` | `/install.sh`, `/install.ps1`, `/win`, `/ps1` | Mantido apenas como referência opcional de self-hosting (`text/plain; charset=utf-8` para scripts e aliases).   |

No workflow `pages.yml`, apenas os arquivos web (`index.html`, `eco-nav.js`, `eco-theme.css`, `og.png`, `og.svg`, `CNAME`, `.nojekyll`) e os instaladores/aliases (`install.sh`, `install.ps1`, `win`, `ps1`) são copiados para `_site/`. `Caddyfile.snippet` e `README.md` não são publicados.
