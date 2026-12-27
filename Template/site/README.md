# Template Oficial de Sites do Ecossistema

Fonte centralizada para gerar novos sites estaticos do ecossistema `gabrielfrigo.dev.br` com zero CDNs externas, CSP estrito e paridade com o Design System (`eco-theme.css` e `eco-nav.js`).

## Arquivos

- `eco-theme.css` e `eco-nav.js`: copias sincronizadas do SSOT em `Personal/site/`.
- `index.html.tmpl`: template HTML5 semantico com OpenGraph, Twitter Cards e override de `--accent` / `--accent-rgb`.
- `og.svg.tmpl`: card OpenGraph `1200x630` parametrizado.
- `new_site.py`: gerador CLI em Python 3 (stdlib + rasterizacao opcional de `og.png` via WeasyPrint + pypdfium2).

## Criar um site novo em 1 comando

```bash
python3 Environment/Template/site/new_site.py \
  --dest Venture/NovoProjeto/site \
  --title "Novo Projeto" \
  --subtitle "Resumo curto do projeto" \
  --slug novo \
  --domain novo.gabrielfrigo.dev.br \
  --repo https://github.com/GabrielFrigo4/novo-projeto \
  --accent "#38e59a" \
  --description "Descricao objetiva para SEO e OpenGraph." \
  --kicker "VENTURE // PRODUTO"
```

Se `weasyprint` e `pypdfium2` estiverem instalados, `og.png` (`1200x630`) e gerado automaticamente junto com `og.svg`. Caso contrario, o script avisa sem falhar e preserva `og.svg`.

Ao final, copie as linhas sugeridas para `Personal/site/sync_sites.py` e `Personal/site/preview.py`.

## Auditar paridade SHA-256 (drift)

```bash
python3 Personal/site/sync_sites.py --check
```

Para sincronizar todos os destinos a partir de `Personal/site/`:

```bash
python3 Personal/site/sync_sites.py
```
