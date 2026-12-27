# Environment Homepage (`env.gabrielfrigo.dev.br`)

Landing page estática versionada no repositório `Environment` para deploy na VPS Alpine com Caddy.

- Navegadores (`Accept: text/html`) recebem `index.html`.
- `curl -fsSL https://env.gabrielfrigo.dev.br | sh` recebe `install.sh`.
- `irm https://env.gabrielfrigo.dev.br | iex` recebe `install.ps1`.
