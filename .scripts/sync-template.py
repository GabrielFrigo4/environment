#!/usr/bin/env python3
# ----------------------------------------------------------------
# Utility: Hybrid Static Template Synchronizer
# ----------------------------------------------------------------
"""Synchronize managed files from ``Template/`` across Git repositories.

Preserves ``template:sync:local`` regions inside opt-in files, skips frozen
files lacking a ``template:sync`` header unless ``--bootstrap`` is enabled,
detects hub repositories generically via ``.gitmodules`` or ``.template-hub``,
and supports non-mutating ``--dry-run`` and ``--check`` drift verification.
"""

from __future__ import annotations

import argparse
import os
import re
import shutil
import subprocess
import sys

PRUNE_DIRS = {"usr", "elpaca", "node_modules", ".venv", "var", "tmp", "__pycache__"}
HUB_MARKERS = (".gitmodules", ".template-hub")
OPT_IN_MAPPED = (
    (".scripts/_compat.py", "library/_compat.py", 0o644),
    (".scripts/_compat.py", "common/vm/_compat.py", 0o644),
    (".scripts/_ui.py", "library/_ui.py", 0o644),
    (".scripts/_ui.py", "common/vm/_ui.py", 0o644),
)
SYNC_SCRIPT_PACKAGES = ("lib", "hooks", "tasks")
BYTECODE_SUFFIXES = (".pyc", ".pyo", ".pyd")

HASH_START_RE = re.compile(r"^#\s*template:sync:local:start(?:\s+([A-Za-z0-9._-]+))?\s*$")
HASH_END_RE = re.compile(r"^#\s*template:sync:local:end(?:\s+[A-Za-z0-9._-]+)?\s*$")
HTML_START_RE = re.compile(r"^<!--\s*template:sync:local:start(?:\s+([A-Za-z0-9._-]+))?\s*-->$")
HTML_END_RE = re.compile(r"^<!--\s*template:sync:local:end(?:\s+[A-Za-z0-9._-]+)?\s*-->$")
HASH_TAIL_RE = re.compile(r"^#\s*template:sync:local(?:\s+([A-Za-z0-9._-]+))?\s*$")
HTML_TAIL_RE = re.compile(r"^<!--\s*template:sync:local(?:\s+([A-Za-z0-9._-]+))?\s*-->$")


def _configure_stdio() -> None:
    """Reconfigure stdout and stderr to UTF-8 with replacement when supported."""
    for stream in (sys.stdout, sys.stderr):
        reconfigure = getattr(stream, "reconfigure", None)
        if callable(reconfigure):
            try:
                reconfigure(encoding="utf-8", errors="replace")
            except OSError:
                pass


def is_hub_repo(repo_dir: str) -> bool:
    """Return True when ``repo_dir`` is a master hub repository.

    Args:
        repo_dir: Filesystem path to the candidate Git repository root.

    Returns:
        True if ``repo_dir`` contains any marker in ``HUB_MARKERS``.
    """
    return any(os.path.isfile(os.path.join(repo_dir, marker)) for marker in HUB_MARKERS)


def has_sync_header(text: str) -> bool:
    """Return True when the first five lines declare a ``template:sync`` header.

    Args:
        text: Full UTF-8 content of a candidate destination file.

    Returns:
        True when a top-level ``template:sync`` marker is found without
        ``template:sync:local``.
    """
    for line in text.splitlines()[:5]:
        if "template:sync" in line and "template:sync:local" not in line:
            return True
    return False


def extract_local_blocks(text: str) -> list[tuple[str | None, str]]:
    """Extract delimited or trailing ``template:sync:local`` blocks from text.

    Args:
        text: Destination file content.

    Returns:
        List of ``(slot_name, block_text)`` tuples preserving line endings.
    """
    lines = text.splitlines(keepends=True)
    blocks: list[tuple[str | None, str]] = []
    idx = 0
    total = len(lines)
    while idx < total:
        stripped = lines[idx].strip()
        m_hash = HASH_START_RE.match(stripped)
        m_html = HTML_START_RE.match(stripped)
        if m_hash or m_html:
            end_re = HASH_END_RE if m_hash else HTML_END_RE
            name = (m_hash or m_html).group(1)
            start = idx
            idx += 1
            while idx < total and not end_re.match(lines[idx].strip()):
                idx += 1
            if idx < total:
                idx += 1
            blocks.append((name, "".join(lines[start:idx])))
            continue
        m_htail = HASH_TAIL_RE.match(stripped)
        m_mtail = HTML_TAIL_RE.match(stripped)
        if m_htail or m_mtail:
            name = (m_htail or m_mtail).group(1)
            blocks.append((name, "".join(lines[idx:])))
            break
        idx += 1
    return blocks


def replace_named_block(text: str, name: str, replacement: str) -> tuple[str, bool]:
    """Replace the first named ``template:sync:local:start <name>`` block in text.

    Args:
        text: Template content containing placeholder named slots.
        name: Identifier of the named slot to replace.
        replacement: Full delimited block extracted from the destination file.

    Returns:
        Tuple ``(updated_text, replaced)``.
    """
    lines = text.splitlines(keepends=True)
    out: list[str] = []
    idx = 0
    replaced = False
    while idx < len(lines):
        stripped = lines[idx].strip()
        m_hash = HASH_START_RE.match(stripped)
        m_html = HTML_START_RE.match(stripped)
        match_obj = m_hash or m_html
        if match_obj and match_obj.group(1) == name and not replaced:
            end_re = HASH_END_RE if m_hash else HTML_END_RE
            idx += 1
            while idx < len(lines) and not end_re.match(lines[idx].strip()):
                idx += 1
            if idx < len(lines):
                idx += 1
            out.append(replacement if replacement.endswith("\n") else replacement + "\n")
            replaced = True
            continue
        out.append(lines[idx])
        idx += 1
    return "".join(out), replaced


def merge_hybrid(template_text: str, dst_text: str) -> str:
    """Merge template text with local blocks preserved from ``dst_text``.

    Args:
        template_text: Authoritative template file text.
        dst_text: Existing destination file text.

    Returns:
        Merged file text keeping named slots inline and unnamed blocks trailing.
    """
    blocks = extract_local_blocks(dst_text)
    if not blocks:
        return template_text
    merged = template_text
    trailing: list[str] = []
    for name, block_text in blocks:
        if name:
            merged, replaced = replace_named_block(merged, name, block_text)
            if replaced:
                continue
        trailing.append(block_text.rstrip("\r\n"))
    if trailing:
        merged = merged.rstrip("\r\n") + "\n\n" + "\n\n".join(trailing) + "\n"
    return merged


def read_text(path: str) -> str:
    """Read a UTF-8 text file replacing invalid byte sequences.

    Args:
        path: File path to read.

    Returns:
        Decoded file contents.
    """
    with open(path, "r", encoding="utf-8", errors="replace") as fp:
        return fp.read()


def write_text(path: str, content: str) -> None:
    """Write UTF-8 text preserving exact line endings, creating parent directories.

    Args:
        path: Destination file path.
        content: Exact string content to write.
    """
    parent = os.path.dirname(path)
    if parent:
        os.makedirs(parent, exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="") as fp:
        fp.write(content)


def _files_differ(src: str, dst: str) -> bool:
    """Return True when ``dst`` does not exist or its raw bytes differ from ``src``.

    Args:
        src: Existing source file path.
        dst: Candidate destination file path.

    Returns:
        True when copying ``src`` to ``dst`` would change file state.
    """
    if not os.path.isfile(dst):
        return True
    with open(src, "rb") as src_fp, open(dst, "rb") as dst_fp:
        return src_fp.read() != dst_fp.read()


def sync_file(
    src: str,
    dst: str,
    bootstrap: bool = False,
    dry_run: bool = False,
    allow_missing: bool = True,
    is_env_root: bool = False,
) -> bool:
    """Synchronize a single template file into ``dst`` respecting opt-in headers.

    Args:
        src: Source path inside the template directory.
        dst: Destination path inside the target repository.
        bootstrap: Adopt existing files lacking ``template:sync`` when eligible.
        dry_run: When True, compute whether a change is needed without writing.
        allow_missing: Create ``dst`` when it does not yet exist.
        is_env_root: True when targeting a hub root repository.

    Returns:
        True when ``dst`` was updated (or would be updated under ``dry_run``).
    """
    if not os.path.isfile(src):
        return False
    base = os.path.basename(dst)
    if not os.path.exists(dst):
        if not allow_missing:
            return False
        if not dry_run:
            parent = os.path.dirname(dst)
            if parent:
                os.makedirs(parent, exist_ok=True)
            shutil.copy2(src, dst)
        return True

    dst_text = read_text(dst)
    src_text = read_text(src)
    should_sync = has_sync_header(dst_text)

    if not should_sync and bootstrap:
        if base in ("AGENTS.md", "Makefile"):
            return False
        if base == ".gitattributes" and re.search(r"(git-crypt|dataset|emacs-client)", dst_text):
            return False
        if base == "CONTRIBUTING.md" and is_env_root:
            return False
        should_sync = True

    if not should_sync:
        return False

    new_text = merge_hybrid(src_text, dst_text)
    if new_text != dst_text:
        if not dry_run:
            write_text(dst, new_text)
        return True
    return False


def find_git_repos(workspace_root: str, template_dir: str | None = None) -> list[str]:
    """Recursively discover Git repositories beneath ``workspace_root``.

    Args:
        workspace_root: Root directory to scan.
        template_dir: Optional template directory path to exclude if it holds ``.git``.

    Returns:
        Sorted list of absolute repository paths.
    """
    abs_root = os.path.abspath(workspace_root)
    abs_template = os.path.abspath(template_dir) if template_dir else None
    repos: list[str] = []
    for root, dirs, files in os.walk(abs_root):
        abs_cur = os.path.abspath(root)
        if abs_template and abs_cur == abs_template:
            dirs[:] = []
            continue
        if ".git" in dirs or ".git" in files:
            repos.append(abs_cur)
        dirs[:] = [
            entry
            for entry in sorted(dirs)
            if entry not in PRUNE_DIRS and entry != ".git"
        ]
    return sorted(repos)


def safe_chmod(path: str, mode: int) -> None:
    """Apply ``mode`` to ``path`` when it exists, ignoring OS permission errors.

    Args:
        path: Target filesystem path.
        mode: POSIX mode bits to apply.
    """
    if os.path.exists(path):
        try:
            os.chmod(path, mode)
        except OSError:
            pass


def _copy_if_changed(src: str, dst: str, dry_run: bool) -> bool:
    """Copy ``src`` to ``dst`` only when bytes differ or ``dst`` is absent.

    Args:
        src: Source file path.
        dst: Destination file path.
        dry_run: When True, report whether bytes differ without copying.

    Returns:
        True when ``dst`` was copied (or would be copied under ``dry_run``).
    """
    if not _files_differ(src, dst):
        return False
    if not dry_run:
        parent = os.path.dirname(dst)
        if parent:
            os.makedirs(parent, exist_ok=True)
        shutil.copy2(src, dst)
    return True


def sync_repo(
    repo_dir: str,
    template_dir: str,
    bootstrap: bool = False,
    dry_run: bool = False,
) -> list[str]:
    """Synchronize a single repository against ``template_dir``.

    Args:
        repo_dir: Target Git repository root.
        template_dir: Authoritative template directory.
        bootstrap: Adopt existing files lacking ``template:sync`` when eligible.
        dry_run: When True, perform no filesystem writes, chmods, or Git config edits.

    Returns:
        Sorted list of POSIX relative paths modified (or drifting under ``dry_run``).
    """
    repo_name = os.path.basename(os.path.abspath(repo_dir))
    is_hub = is_hub_repo(repo_dir)
    is_vault = repo_name == "Vault" or os.path.isfile(os.path.join(repo_dir, ".template-restricted"))
    hook_mode = 0o700 if is_vault else 0o755
    cfg_mode = 0o600 if is_vault else 0o644
    changed: list[str] = []

    if not dry_run:
        os.makedirs(os.path.join(repo_dir, ".githooks"), exist_ok=True)
        os.makedirs(os.path.join(repo_dir, ".github", "workflows"), exist_ok=True)

    pairs = [
        (".githooks/pre-commit", True),
        (".githooks/commit-msg", True),
        (".github/workflows/ci.yml", True),
        (".scripts/actions.py", True),
        (".scripts/ui.sh", True),
        (".scripts/_compat.py", True),
        (".scripts/_ui.py", True),
        (".editorconfig", True),
        (".gitattributes", True),
        (".gitignore", False),
        (".prettierignore", True),
        ("Makefile", False),
    ]
    if not is_hub:
        pairs.extend([
            ("PRINCIPLES.md", True),
            ("CONTRIBUTING.md", True),
            ("AGENTS.md", True),
        ])

    for rel, allow_missing in pairs:
        if sync_file(
            os.path.join(template_dir, rel),
            os.path.join(repo_dir, rel),
            bootstrap=bootstrap,
            dry_run=dry_run,
            allow_missing=allow_missing,
            is_env_root=is_hub,
        ):
            changed.append(rel)

    if not is_hub:
        lic_src = os.path.join(template_dir, "LICENSE")
        lic_dst = os.path.join(repo_dir, "LICENSE")
        if os.path.isfile(lic_src) and (
            not os.path.exists(lic_dst) or "Gabriel Frigo" in read_text(lic_dst)
        ):
            if _copy_if_changed(lic_src, lic_dst, dry_run):
                changed.append("LICENSE")

    pr_src = os.path.join(template_dir, ".prettierrc")
    pr_dst = os.path.join(repo_dir, ".prettierrc")
    if os.path.isfile(pr_src) and not (os.path.isfile(pr_dst) and "svelte" in read_text(pr_dst)):
        if _copy_if_changed(pr_src, pr_dst, dry_run):
            changed.append(".prettierrc")

    audit_dst_dir = os.path.join(repo_dir, ".scripts", "audit")
    audit_src_dir = os.path.join(template_dir, ".scripts", "audit")
    if (
        os.path.isfile(os.path.join(audit_dst_dir, "all.py"))
        and os.path.isdir(audit_src_dir)
    ):
        for fname in sorted(os.listdir(audit_src_dir)):
            if fname == "__pycache__" or fname.endswith(BYTECODE_SUFFIXES):
                continue
            sfile = os.path.join(audit_src_dir, fname)
            dfile = os.path.join(audit_dst_dir, fname)
            if os.path.isfile(sfile):
                if sync_file(
                    sfile,
                    dfile,
                    bootstrap=bootstrap,
                    dry_run=dry_run,
                    allow_missing=True,
                    is_env_root=is_hub,
                ):
                    changed.append(f".scripts/audit/{fname}")
                if not dry_run:
                    safe_chmod(dfile, hook_mode if fname.endswith(".py") else cfg_mode)

    for pkg_name in SYNC_SCRIPT_PACKAGES:
        pkg_src_dir = os.path.join(template_dir, ".scripts", pkg_name)
        pkg_dst_dir = os.path.join(repo_dir, ".scripts", pkg_name)
        if not os.path.isdir(pkg_src_dir):
            continue
        for fname in sorted(os.listdir(pkg_src_dir)):
            if fname == "__pycache__" or fname.endswith(BYTECODE_SUFFIXES):
                continue
            sfile = os.path.join(pkg_src_dir, fname)
            dfile = os.path.join(pkg_dst_dir, fname)
            if os.path.isfile(sfile):
                if sync_file(
                    sfile,
                    dfile,
                    bootstrap=bootstrap,
                    dry_run=dry_run,
                    allow_missing=True,
                    is_env_root=is_hub,
                ):
                    changed.append(f".scripts/{pkg_name}/{fname}")
                if not dry_run:
                    safe_chmod(dfile, cfg_mode)

    for src_rel, dst_rel, mode in OPT_IN_MAPPED:
        src_mapped = os.path.join(template_dir, src_rel)
        dst_mapped = os.path.join(repo_dir, dst_rel)
        if sync_file(
            src_mapped,
            dst_mapped,
            bootstrap=False,
            dry_run=dry_run,
            allow_missing=False,
            is_env_root=is_hub,
        ):
            changed.append(dst_rel)
        if not dry_run and os.path.isfile(dst_mapped):
            safe_chmod(dst_mapped, cfg_mode if is_vault else mode)

    if not dry_run:
        hooks_dir = os.path.join(repo_dir, ".githooks")
        if os.path.isdir(hooks_dir):
            for hname in os.listdir(hooks_dir):
                safe_chmod(os.path.join(hooks_dir, hname), hook_mode)
        for fname in os.listdir(repo_dir):
            if fname.endswith(".md"):
                safe_chmod(os.path.join(repo_dir, fname), cfg_mode)
        for rel in (
            ".editorconfig",
            ".gitattributes",
            ".prettierrc",
            ".prettierignore",
            ".github/workflows/ci.yml",
            "LICENSE",
            "Makefile",
        ):
            safe_chmod(os.path.join(repo_dir, rel), cfg_mode)
        safe_chmod(os.path.join(repo_dir, ".scripts", "actions.py"), hook_mode)
        safe_chmod(os.path.join(repo_dir, ".scripts", "ui.sh"), hook_mode)
        subprocess.run(
            ["git", "-C", repo_dir, "config", "core.hooksPath", ".githooks"],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )

    return sorted(changed)


def _parse_only_filters(raw_values: list[str]) -> list[str]:
    """Expand repeatable or comma-separated ``--only`` filters into clean tokens.

    Args:
        raw_values: Raw CLI ``--only`` option values.

    Returns:
        Deduplicated list of normalized POSIX filter tokens.
    """
    tokens: list[str] = []
    for raw in raw_values:
        for item in raw.split(","):
            cleaned = item.strip().replace("\\", "/")
            if cleaned != ".":
                cleaned = cleaned.strip("/")
            if cleaned and cleaned not in tokens:
                tokens.append(cleaned)
    return tokens


def filter_repos(repos: list[str], workspace_root: str, filters: list[str]) -> list[str]:
    """Filter discovered repositories against normalized ``--only`` tokens.

    Args:
        repos: Discovered absolute repository paths.
        workspace_root: Root directory used to compute relative labels.
        filters: Normalized tokens matching relative path, basename, or ``.``.

    Returns:
        Subset of ``repos`` matching at least one filter (or all when empty).
    """
    if not filters:
        return repos
    abs_root = os.path.abspath(workspace_root)
    filter_set = set(filters)
    matched: list[str] = []
    for repo_dir in repos:
        rel = os.path.relpath(repo_dir, abs_root).replace(os.sep, "/")
        base = os.path.basename(repo_dir)
        if rel in filter_set or base in filter_set:
            matched.append(repo_dir)
    return matched


def build_parser() -> argparse.ArgumentParser:
    """Construct the CLI argument parser for ``sync-template.py``.

    Returns:
        Configured ``argparse.ArgumentParser`` instance.
    """
    env_root = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
    default_template = os.environ.get("TEMPLATE_DIR", os.path.join(env_root, "Template"))
    default_workspace = os.environ.get("WORKSPACE_ROOT", env_root)
    parser = argparse.ArgumentParser(
        prog="sync-template.py",
        description="Synchronize or drift-check Git repositories against Template/.",
    )
    parser.add_argument(
        "--template-dir",
        default=default_template,
        help="Path to the authoritative Template directory (default: TEMPLATE_DIR or ../Template).",
    )
    parser.add_argument(
        "--workspace-root",
        default=default_workspace,
        help="Root directory scanned for Git repositories (default: WORKSPACE_ROOT or parent dir).",
    )
    parser.add_argument(
        "--only",
        action="append",
        default=[],
        help="Filter repositories by relative path or basename (repeatable or comma-separated).",
    )
    parser.add_argument(
        "--bootstrap",
        action="store_true",
        default=os.environ.get("BOOTSTRAP_SYNC", "0") == "1",
        help="Adopt eligible existing files missing a template:sync header.",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        default=os.environ.get("DRY_RUN", "0") == "1",
        help="Report pending changes without modifying files, modes, or Git config.",
    )
    parser.add_argument(
        "--check",
        action="store_true",
        help="Imply --dry-run and exit with status 1 when any managed file drifts.",
    )
    parser.add_argument(
        "--allow-empty",
        action="store_true",
        help="Allow zero discovered repositories without failing under --check.",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    """Run template synchronization or drift checking across target repositories.

    Args:
        argv: Optional CLI argument list (defaults to ``sys.argv[1:]``).

    Returns:
        Exit status: ``0`` on success, ``1`` on drift under ``--check``,
        ``2`` on invalid paths or unmatched ``--only`` filters.
    """
    _configure_stdio()
    args = build_parser().parse_args(argv)
    template_dir = os.path.abspath(args.template_dir)
    workspace_root = os.path.abspath(args.workspace_root)
    dry_run = args.dry_run or args.check

    if not os.path.isdir(template_dir):
        print(f"[ERRO] Diretório Template não encontrado: {template_dir}", file=sys.stderr)
        return 2
    if not os.path.isdir(workspace_root):
        print(f"[ERRO] Diretório raiz não encontrado: {workspace_root}", file=sys.stderr)
        return 2

    repos = find_git_repos(workspace_root, template_dir=template_dir)
    filters = _parse_only_filters(args.only)
    if filters:
        repos = filter_repos(repos, workspace_root, filters)
        if not repos:
            print(
                f"[ERRO] Nenhum repositório Git corresponde a --only: {', '.join(filters)}",
                file=sys.stderr,
            )
            return 2

    if not repos and args.check and not args.allow_empty:
        print(
            f"[ERRO] Nenhum repositório Git encontrado em {workspace_root} (use --allow-empty para permitir).",
            file=sys.stderr,
        )
        return 2

    if args.check:
        tag = "DRIFT"
        print(f"[CHECK] Verificando drift em {len(repos)} repositório(s) contra {template_dir}...")
    elif dry_run:
        tag = "DRY-RUN"
        print(f"[DRY-RUN] Simulando sincronização em {len(repos)} repositório(s)...")
    else:
        tag = "SYNC"
        print(f"[SYNC] Sincronizando {len(repos)} repositório(s) com o Template...")

    drifted_repos = 0
    drifted_files = 0
    for repo_dir in repos:
        rel_label = os.path.relpath(repo_dir, workspace_root).replace(os.sep, "/")
        changed = sync_repo(repo_dir, template_dir, bootstrap=args.bootstrap, dry_run=dry_run)
        if changed:
            drifted_repos += 1
            drifted_files += len(changed)
            for rel_file in changed:
                print(f"  [{tag}] {rel_label}: {rel_file}")
        elif not args.check:
            print(f"  [OK] {rel_label}")

    if args.check:
        if drifted_files > 0:
            print(
                f"[ERRO] Drift detectado em {drifted_files} arquivo(s) de "
                f"{drifted_repos} repositório(s).",
                file=sys.stderr,
            )
            return 1
        print(f"[OK] {len(repos)} repositório(s) sincronizado(s) com o Template (0 drift).")
        return 0

    if dry_run:
        print(
            f"[OK] Simulação concluída: {drifted_files} alteração(ões) pendente(s) em "
            f"{drifted_repos} repositório(s)."
        )
        return 0

    print(
        f"[OK] Sincronização concluída: {drifted_files} arquivo(s) atualizado(s) em "
        f"{drifted_repos}/{len(repos)} repositório(s)."
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
