#!/usr/bin/env python3
# ----------------------------------------------------------------
# Scaffolding: Ecosystem Static Site Generator
# ----------------------------------------------------------------
"""Generate a new static ecosystem site from Environment/Template/site/."""

from __future__ import annotations

import argparse
import html
import io
import re
import shutil
import subprocess
import sys
from pathlib import Path
from string import Template

TEMPLATE_DIR = Path(__file__).resolve().parent
WORKSPACE_ROOT = TEMPLATE_DIR.parents[2]
SSOT_DIR = WORKSPACE_ROOT / "Personal" / "site"
SHARED_ASSETS = ("eco-theme.css", "eco-nav.js")
TEMPLATES = (
    ("index.html.tmpl", "index.html", "html"),
    ("og.svg.tmpl", "og.svg", "xml"),
)
PLACEHOLDER_RE = re.compile(r"\$\{[A-Z0-9_]+\}")
HEX_COLOR_RE = re.compile(r"^#?([0-9a-fA-F]{6})$")
OG_WIDTH = 1200
OG_HEIGHT = 630


def _parse_accent(raw: str) -> tuple[str, str]:
    match = HEX_COLOR_RE.match(raw.strip())
    if not match:
        raise ValueError(f"Cor --accent invalida (use #rrggbb): {raw!r}")
    hex_digits = match.group(1).lower()
    r, g, b = (int(hex_digits[i : i + 2], 16) for i in (0, 2, 4))
    return f"#{hex_digits}", f"{r}, {g}, {b}"


def _derive_repo_label(repo_url: str) -> str:
    return re.sub(r"^https?://", "", repo_url).rstrip("/")


def _escape_values(values: dict[str, str], mode: str) -> dict[str, str]:
    if mode in ("html", "xml"):
        return {k: html.escape(v, quote=True) for k, v in values.items()}
    return dict(values)


def _render_template(src: Path, dst: Path, values: dict[str, str], mode: str) -> None:
    content = src.read_text(encoding="utf-8")
    rendered = Template(content).substitute(_escape_values(values, mode))
    leftovers = sorted(set(PLACEHOLDER_RE.findall(rendered)))
    if leftovers:
        raise RuntimeError(f"Placeholders residuais em {dst.name}: {', '.join(leftovers)}")
    dst.write_text(rendered, encoding="utf-8", newline="\n")


def _rasterize_og_png(svg_path: Path, png_path: Path) -> tuple[bool, str]:
    try:
        import pypdfium2 as pdfium
        from weasyprint import HTML
    except ImportError as exc:
        rsvg = shutil.which("rsvg-convert")
        if rsvg:
            try:
                subprocess.run(
                    [rsvg, "-w", str(OG_WIDTH), "-h", str(OG_HEIGHT), "-o", str(png_path), str(svg_path)],
                    check=True,
                )
            except (subprocess.CalledProcessError, OSError) as rsvg_exc:
                return False, f"falha ao executar rsvg-convert ({rsvg_exc}); og.svg preservado."
            return True, f"og.png ({OG_WIDTH}x{OG_HEIGHT}) gerado via rsvg-convert."
        return False, f"pipeline PDF/raster indisponivel ({exc.name}) e rsvg-convert ausente; og.svg preservado."

    html_doc = (
        "<!doctype html><html><head><meta charset='utf-8'>"
        f"<style>@page {{ size: {OG_WIDTH}px {OG_HEIGHT}px; margin: 0; }}"
        f"html, body {{ margin: 0; padding: 0; width: {OG_WIDTH}px; height: {OG_HEIGHT}px; overflow: hidden; }}"
        f"img {{ display: block; width: {OG_WIDTH}px; height: {OG_HEIGHT}px; }}</style>"
        f"</head><body><img src='{svg_path.resolve().as_uri()}'></body></html>"
    )
    pdf_bytes = HTML(string=html_doc, base_url=str(svg_path.parent)).write_pdf()
    doc = pdfium.PdfDocument(io.BytesIO(pdf_bytes))
    try:
        page = doc[0]
        bitmap = page.render(scale=OG_WIDTH / page.get_width())
        image = bitmap.to_pil()
        if image.size != (OG_WIDTH, OG_HEIGHT):
            image = image.resize((OG_WIDTH, OG_HEIGHT))
        image.save(png_path, format="PNG")
    finally:
        doc.close()
    return True, f"og.png ({OG_WIDTH}x{OG_HEIGHT}) gerado via WeasyPrint + pypdfium2."


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Gera um novo site estatico a partir do template oficial do ecossistema."
    )
    parser.add_argument("--dest", required=True, help="Diretorio de destino do novo site.")
    parser.add_argument("--title", required=True, help="Titulo principal do site.")
    parser.add_argument("--subtitle", default="Site Estatico do Ecossistema", help="Subtitulo curto.")
    parser.add_argument("--slug", required=True, help="Identificador curto (data-site).")
    parser.add_argument("--domain", required=True, help="Dominio sem protocolo (ex.: app.gabrielfrigo.dev.br).")
    parser.add_argument("--repo", default="https://github.com/GabrielFrigo4", help="URL do repositorio.")
    parser.add_argument("--accent", default="#a78bfa", help="Cor de destaque em hex #rrggbb.")
    parser.add_argument("--description", default="", help="Descricao para SEO/OpenGraph e hero.")
    parser.add_argument("--kicker", default="ECOSSISTEMA GABRIELFRIGO.DEV.BR", help="Texto kicker acima do H1.")
    parser.add_argument("--force", action="store_true", help="Sobrescreve arquivos existentes no destino.")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = _build_parser().parse_args(argv)
    try:
        accent, accent_rgb = _parse_accent(args.accent)
    except ValueError as exc:
        print(f"ERRO: {exc}", file=sys.stderr)
        return 1

    dest = Path(args.dest).expanduser().resolve()
    if dest.exists() and not args.force and any(dest.iterdir()):
        print(f"ERRO: destino nao esta vazio: {dest} (use --force para sobrescrever)", file=sys.stderr)
        return 1
    dest.mkdir(parents=True, exist_ok=True)

    asset_source = SSOT_DIR if all((SSOT_DIR / a).is_file() for a in SHARED_ASSETS) else TEMPLATE_DIR
    for asset in SHARED_ASSETS:
        src = asset_source / asset
        if not src.is_file():
            print(f"ERRO: asset compartilhado ausente: {src}", file=sys.stderr)
            return 1
        shutil.copy2(src, dest / asset)

    domain = re.sub(r"^https?://", "", args.domain).strip().strip("/")
    description = args.description.strip() or f"{args.title}: {args.subtitle}."
    values = {
        "TITLE": args.title.strip(),
        "SUBTITLE": args.subtitle.strip(),
        "SLUG": args.slug.strip(),
        "DOMAIN": domain,
        "REPO_URL": args.repo.strip(),
        "REPO_LABEL": _derive_repo_label(args.repo.strip()),
        "ACCENT": accent,
        "ACCENT_RGB": accent_rgb,
        "DESCRIPTION": description,
        "KICKER": args.kicker.strip(),
    }

    for tmpl_name, out_name, mode in TEMPLATES:
        _render_template(TEMPLATE_DIR / tmpl_name, dest / out_name, values, mode)

    og_ok, og_msg = _rasterize_og_png(dest / "og.svg", dest / "og.png")
    prefix = "OK" if og_ok else "AVISO"
    print(f"{prefix}: {og_msg}")

    try:
        rel_dest = dest.relative_to(WORKSPACE_ROOT).as_posix()
    except ValueError:
        rel_dest = str(dest)

    print(f"\nSite gerado em: {dest}")
    print(f"Preview local : python3 -m http.server 8095 --bind 127.0.0.1 --directory \"{dest}\"")
    print(f"sync_sites.py : \"{rel_dest}\",")
    print(f"preview.py    : SiteSpec(\"{args.slug}\", 8095, \"{rel_dest}\", \"https://{domain}\", \"{args.title}\"),")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
