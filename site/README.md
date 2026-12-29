# Environment Homepage (`env.gabrielfrigo.dev.br`)

Landing page estática e artefatos de bootstrap versionados em `Environment/site/`.

## Comandos de Instalação

Rotas explícitas (compatíveis com **GitHub Pages** e **VPS/Caddy**):

- Unix / POSIX (`Linux`, `macOS`, `BSD`, `illumos`):
    - `curl -fsSL https://env.gabrielfrigo.dev.br/install.sh | sh`
- FreeBSD base (sem `curl`):
    - `fetch -o - https://env.gabrielfrigo.dev.br/install.sh | sh`
- Windows (PowerShell):
    - `irm https://env.gabrielfrigo.dev.br/win | iex`
    - `irm https://env.gabrielfrigo.dev.br/ps1 | iex`
    - `irm https://env.gabrielfrigo.dev.br/install.ps1 | iex`

Rota negociada (exclusiva do **VPS/Caddy** via RFC 9110 na raiz `/`):

- Navegadores (`Accept: text/html`) recebem `index.html` (`text/html; charset=utf-8`).
- `PowerShell` / `WindowsPowerShell` (`irm https://env.gabrielfrigo.dev.br | iex`) recebe `install.ps1` (`text/plain; charset=utf-8`).
- Demais clientes CLI (`curl -fsSL https://env.gabrielfrigo.dev.br | sh`, `wget`, `fetch`) recebem `install.sh` (`text/plain; charset=utf-8`).

## Publicação e `Content-Type`

| Alvo                   | Origem                        | Raiz `/`                                        | Rotas explícitas                              | `Content-Type`                                                                                                                                     |
| ---------------------- | ----------------------------- | ----------------------------------------------- | --------------------------------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------- |
| **GitHub Pages**       | `.github/workflows/pages.yml` | Sempre serve `index.html` (HTML estático)       | `/install.sh`, `/install.ps1`, `/win`, `/ps1` | Páginas/scripts servidos estaticamente; arquivos sem extensão (`/win` e `/ps1`) saem como `application/octet-stream`, aceito por `irm ... \| iex`. |
| **VPS Alpine / Caddy** | `site/Caddyfile.snippet`      | Negociação RFC 9110 por `Accept` e `User-Agent` | `/install.sh`, `/install.ps1`, `/win`, `/ps1` | `text/plain; charset=utf-8` para todos os scripts e aliases; `text/html; charset=utf-8` para `index.html`.                                         |

No workflow `pages.yml`, apenas os arquivos web (`index.html`, `eco-nav.js`, `eco-theme.css`, `og.png`, `og.svg`), `CNAME`, `.nojekyll` e os instaladores/aliases (`install.sh`, `install.ps1`, `win`, `ps1`) são copiados para `_site/`. `Caddyfile.snippet` e `README.md` não são publicados.
