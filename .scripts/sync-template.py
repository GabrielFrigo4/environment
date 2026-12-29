#!/usr/bin/env python3
# ----------------------------------------------------------------
# Utility: Hybrid Static Template Synchronizer
# ----------------------------------------------------------------
"""Synchronize managed files from ``Template/`` across Git repositories.

Preserves ``template:sync:local`` regions inside opt-in files, validates block
nesting and identifiers strictly, skips frozen files lacking a ``template:sync``
header unless ``--bootstrap`` is enabled, detects hub repositories generically
via ``.gitmodules`` or ``.template-hub``, and supports non-mutating ``--dry-run``
and ``--check`` drift verification.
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
RULE_FILES = (
    ".agents/rules/clean-code.md",
    ".agents/rules/principles.md",
)
OPT_IN_MAPPED = (
    (".scripts/_compat.py", "library/_compat.py", 0o644),
    (".scripts/_compat.py", "common/vm/_compat.py", 0o644),
    (".scripts/_ui.py", "library/_ui.py", 0o644),
    (".scripts/_ui.py", "common/vm/_ui.py", 0o644),
)
SYNC_SCRIPT_PACKAGES = ("lib", "hooks", "tasks")
BYTECODE_SUFFIXES = (".pyc", ".pyo", ".pyd")

HASH_HEADER_RE = re.compile(r"^#\s*template:sync\s*$")
HTML_HEADER_RE = re.compile(r"^<!--\s*template:sync\s*-->$")
HASH_START_RE = re.compile(r"^#\s*template:sync:local:start(?:\s+([A-Za-z0-9._-]+))?\s*$")
HASH_END_RE = re.compile(r"^#\s*template:sync:local:end(?:\s+([A-Za-z0-9._-]+))?\s*$")
HTML_START_RE = re.compile(r"^<!--\s*template:sync:local:start(?:\s+([A-Za-z0-9._-]+))?\s*-->$")
HTML_END_RE = re.compile(r"^<!--\s*template:sync:local:end(?:\s+([A-Za-z0-9._-]+))?\s*-->$")
HASH_TAIL_RE = re.compile(r"^#\s*template:sync:local(?:\s+([A-Za-z0-9._-]+))?\s*$")
HTML_TAIL_RE = re.compile(r"^<!--\s*template:sync:local(?:\s+([A-Za-z0-9._-]+))?\s*-->$")
MIT_COPYRIGHT_RE = re.compile(
    r"^Copyright\s+\(c\)\s+(?:\d{4}(?:-\d{4})?\s+)?Gabriel Frigo\b"
)
CUSTOM_LICENSE_RE = re.compile(
    r"\b(All rights reserved|Proprietary|Apache License|GNU GENERAL PUBLIC LICENSE|"
    r"BSD \d+-Clause|Mozilla Public License|ISC License)\b|template:sync:frozen",
    re.IGNORECASE,
)


class SyncError(ValueError):
    """Signal malformed sync markers or unreadable UTF-8 file contents."""


def _configure_stdio() -> None:
    """Reconfigure stdout and stderr to UTF-8 with replacement when supported."""
    for stream in (sys.stdout, sys.stderr):
        reconfigure = getattr(stream, "reconfigure", None)
        if callable(reconfigure):
            try:
                reconfigure(encoding="utf-8", errors="replace")
            except OSError:
                pass


def resolve_default_template_dir(script_dir: str | None = None) -> tuple[str, str | None]:
    """Resolve the canonical ``Template/`` directory path.

    Checks ``TEMPLATE_DIR`` first, then ``<hub>/Template``, then sibling
    ``../Environment/Template`` relative to the hub root.

    Args:
        script_dir: Directory containing ``sync-template.py`` (defaults to ``__file__`` dir).

    Returns:
        Tuple ``(template_path, source_note)`` where ``source_note`` describes
        automatic sibling fallback when used.
    """
    env_override = os.environ.get("TEMPLATE_DIR", "").strip()
    if env_override:
        return os.path.abspath(env_override), None
    base_dir = os.path.abspath(script_dir or os.path.dirname(__file__))
    hub_root = os.path.abspath(os.path.join(base_dir, ".."))
    local_tpl = os.path.join(hub_root, "Template")
    if os.path.isdir(local_tpl):
        return local_tpl, None
    sibling_tpl = os.path.abspath(os.path.join(hub_root, "..", "Environment", "Template"))
    if os.path.isdir(sibling_tpl):
        return sibling_tpl, "Usando Template canônico irmão (../Environment/Template)"
    return local_tpl, None


def is_hub_repo(repo_dir: str) -> bool:
    """Return True when ``repo_dir`` is a master hub repository.

    Args:
        repo_dir: Filesystem path to the candidate Git repository root.

    Returns:
        True if ``repo_dir`` contains any marker in ``HUB_MARKERS``.
    """
    return any(os.path.isfile(os.path.join(repo_dir, marker)) for marker in HUB_MARKERS)


def has_sync_header(text: str) -> bool:
    """Return True when top lines declare a strict ``template:sync`` header.

    Supports an optional leading YAML frontmatter block delimited by ``---``
    lines so Markdown rules in ``.agents/rules/`` can declare their marker
    immediately after frontmatter.

    Args:
        text: Full UTF-8 content of a candidate file.

    Returns:
        True when an exact ``# template:sync`` or ``<!-- template:sync -->``
        marker line appears in the header window.
    """
    lines = text.splitlines()
    start_idx = 0
    if lines and lines[0].strip() == "---":
        for idx in range(1, len(lines)):
            if lines[idx].strip() == "---":
                start_idx = idx + 1
                break
    for line in lines[start_idx : start_idx + 5]:
        stripped = line.strip()
        if HASH_HEADER_RE.match(stripped) or HTML_HEADER_RE.match(stripped):
            return True
    return False


def _match_start(stripped: str) -> tuple[str, str | None] | None:
    m_hash = HASH_START_RE.match(stripped)
    if m_hash:
        return "hash", m_hash.group(1)
    m_html = HTML_START_RE.match(stripped)
    if m_html:
        return "html", m_html.group(1)
    return None


def _match_end(stripped: str) -> tuple[str, str | None] | None:
    m_hash = HASH_END_RE.match(stripped)
    if m_hash:
        return "hash", m_hash.group(1)
    m_html = HTML_END_RE.match(stripped)
    if m_html:
        return "html", m_html.group(1)
    return None


def _match_tail(stripped: str) -> tuple[str, str | None] | None:
    m_hash = HASH_TAIL_RE.match(stripped)
    if m_hash:
        return "hash", m_hash.group(1)
    m_html = HTML_TAIL_RE.match(stripped)
    if m_html:
        return "html", m_html.group(1)
    return None


def _is_tail_block(block_text: str) -> bool:
    lines = block_text.splitlines()
    if not lines:
        return False
    return _match_tail(lines[0].strip()) is not None


def _detect_eol(text: str) -> str:
    """Detect the dominant line ending used in ``text``.

    Args:
        text: Input string content.

    Returns:
        ``"\\r\\n"`` when CRLF sequences are present, otherwise ``"\\n"``.
    """
    return "\r\n" if "\r\n" in text else "\n"


def _normalize_eol(text: str, eol: str) -> str:
    """Normalize CR/CRLF/LF line endings in ``text`` to ``eol``.

    Args:
        text: Input string content.
        eol: Target line ending sequence (``"\\n"`` or ``"\\r\\n"``).

    Returns:
        String with uniform line endings matching ``eol``.
    """
    unified = text.replace("\r\n", "\n").replace("\r", "\n")
    if eol == "\n":
        return unified
    return unified.replace("\n", eol)


def _extract_blocks_internal(
    text: str,
    source: str = "<string>",
) -> list[tuple[str | None, str, bool]]:
    lines = text.splitlines(keepends=True)
    blocks: list[tuple[str | None, str, bool]] = []
    seen_names: set[str] = set()
    active: tuple[str, str | None, int] | None = None
    idx = 0
    total = len(lines)

    while idx < total:
        stripped = lines[idx].strip()
        start_match = _match_start(stripped)
        end_match = _match_end(stripped)
        tail_match = _match_tail(stripped)

        if start_match is not None:
            if active is not None:
                raise SyncError(
                    f"{source}:{idx + 1}: bloco template:sync:local aninhado não permitido"
                )
            style, name = start_match
            if name is not None and name in seen_names:
                raise SyncError(
                    f"{source}:{idx + 1}: bloco template:sync:local duplicado '{name}'"
                )
            active = (style, name, idx)
            idx += 1
            continue

        if end_match is not None:
            if active is None:
                raise SyncError(
                    f"{source}:{idx + 1}: marcador template:sync:local:end sem :start correspondente"
                )
            end_style, end_name = end_match
            start_style, start_name, start_idx = active
            if end_style != start_style:
                raise SyncError(
                    f"{source}:{idx + 1}: estilo de template:sync:local:end ({end_style}) "
                    f"diverge de :start ({start_style})"
                )
            if end_name != start_name:
                raise SyncError(
                    f"{source}:{idx + 1}: template:sync:local:end '{end_name or ''}' "
                    f"diverge de :start '{start_name or ''}'"
                )
            if start_name is not None:
                seen_names.add(start_name)
            blocks.append((start_name, "".join(lines[start_idx : idx + 1]), False))
            active = None
            idx += 1
            continue

        if tail_match is not None:
            if active is not None:
                raise SyncError(
                    f"{source}:{idx + 1}: marcador template:sync:local aninhado "
                    "dentro de bloco não fechado"
                )
            _, tail_name = tail_match
            if tail_name is not None and tail_name in seen_names:
                raise SyncError(
                    f"{source}:{idx + 1}: bloco template:sync:local duplicado '{tail_name}'"
                )
            if tail_name is not None:
                seen_names.add(tail_name)
            blocks.append((tail_name, "".join(lines[idx:]), True))
            break

        idx += 1

    if active is not None:
        _, start_name, start_idx = active
        label = start_name or "sem nome"
        raise SyncError(
            f"{source}:{start_idx + 1}: bloco template:sync:local não fechado ({label})"
        )

    return blocks


def extract_local_blocks(text: str, source: str = "<string>") -> list[tuple[str | None, str]]:
    """Extract and validate delimited or trailing ``template:sync:local`` blocks.

    Args:
        text: Destination file content.
        source: Display label used in error messages.

    Returns:
        List of ``(slot_name, block_text)`` tuples preserving line endings.

    Raises:
        SyncError: On nested, unclosed, duplicate, or mismatched markers.
    """
    return [(name, body) for name, body, _ in _extract_blocks_internal(text, source=source)]


def replace_named_block(
    text: str,
    name: str,
    replacement: str,
    source: str = "<template>",
) -> tuple[str, bool]:
    """Replace the named ``template:sync:local:start <name>`` block in ``text``.

    Args:
        text: Template content containing placeholder named slots.
        name: Identifier of the named slot to replace.
        replacement: Full delimited block extracted from the destination file.
        source: Display label used in error messages.

    Returns:
        Tuple ``(updated_text, replaced)``.

    Raises:
        SyncError: When the template slot is malformed, unclosed, or mismatched.
    """
    eol = _detect_eol(text)
    lines = text.splitlines(keepends=True)
    out: list[str] = []
    idx = 0
    replaced = False
    while idx < len(lines):
        stripped = lines[idx].strip()
        start_match = _match_start(stripped)
        if start_match is not None and start_match[1] == name and not replaced:
            start_style, start_name = start_match
            start_idx = idx
            idx += 1
            closed = False
            while idx < len(lines):
                inner_stripped = lines[idx].strip()
                if _match_start(inner_stripped) is not None:
                    raise SyncError(
                        f"{source}:{idx + 1}: bloco template:sync:local aninhado no template"
                    )
                end_match = _match_end(inner_stripped)
                if end_match is not None:
                    end_style, end_name = end_match
                    if end_style != start_style or end_name != start_name:
                        raise SyncError(
                            f"{source}:{idx + 1}: template:sync:local:end divergente no template"
                        )
                    closed = True
                    idx += 1
                    break
                idx += 1
            if not closed:
                raise SyncError(
                    f"{source}:{start_idx + 1}: bloco template:sync:local não fechado no template ({name})"
                )
            norm_rep = _normalize_eol(replacement, eol)
            out.append(norm_rep if norm_rep.endswith(eol) else norm_rep + eol)
            replaced = True
            continue
        out.append(lines[idx])
        idx += 1
    return "".join(out), replaced


def _strip_matching_tail_marker(text: str, tail_header: str) -> str:
    """Remove an existing trailing marker line matching ``tail_header`` from ``text``.

    Args:
        text: Template content being merged.
        tail_header: Stripped marker line from the trailing block being appended.

    Returns:
        Template text with any matching tail marker line removed.
    """
    target = _match_tail(tail_header.strip())
    if target is None:
        return text
    lines = text.splitlines(keepends=True)
    kept: list[str] = []
    for idx, line in enumerate(lines):
        found = _match_tail(line.strip())
        if found == target:
            kept = lines[:idx]
            break
    else:
        return text
    return "".join(kept)


def merge_hybrid(
    template_text: str,
    dst_text: str,
    source: str = "<string>",
    template_source: str = "<template>",
) -> str:
    """Merge template text with validated local blocks from ``dst_text``.

    Named delimited slots replace matching slots inline using the template's
    line ending. Trailing ``template:sync:local`` blocks never overwrite named
    delimited slots and deduplicate any matching tail marker in the template.

    Args:
        template_text: Authoritative template file text.
        dst_text: Existing destination file text.
        source: Destination file label for error reporting.
        template_source: Template file label for error reporting.

    Returns:
        Merged file text with consistent line endings matching the template.

    Raises:
        SyncError: On malformed local blocks in destination or template.
    """
    tpl_eol = _detect_eol(template_text)
    blocks = _extract_blocks_internal(dst_text, source=source)
    if not blocks:
        return template_text

    merged = template_text
    trailing: list[tuple[str, bool]] = []
    for name, block_text, is_tail in blocks:
        norm_block = _normalize_eol(block_text, tpl_eol)
        if name and not is_tail:
            merged, replaced = replace_named_block(
                merged,
                name,
                norm_block,
                source=template_source,
            )
            if replaced:
                continue
        trailing.append((norm_block.rstrip("\r\n"), is_tail or _is_tail_block(norm_block)))

    if trailing:
        for body, is_tail in trailing:
            if is_tail:
                first_line = body.splitlines()[0] if body else ""
                merged = _strip_matching_tail_marker(merged, first_line)
        merged_body = merged.rstrip("\r\n")
        sep = tpl_eol + tpl_eol
        joined = sep.join(body for body, _ in trailing)
        merged = (merged_body + sep + joined + tpl_eol) if merged_body else (joined + tpl_eol)
    return merged


def read_text(path: str) -> str:
    """Read a UTF-8 text file preserving exact line endings.

    Args:
        path: File path to read.

    Returns:
        Decoded file contents with exact CR/LF characters preserved.

    Raises:
        SyncError: When ``path`` contains invalid UTF-8 byte sequences.
    """
    try:
        with open(path, "r", encoding="utf-8", newline="") as fp:
            return fp.read()
    except UnicodeDecodeError as exc:
        raise SyncError(f"Arquivo não é UTF-8 válido: {path} ({exc})") from exc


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


def _should_sync_license(dst_text: str) -> bool:
    """Return True when an existing ``LICENSE`` is a managed MIT Gabriel Frigo license.

    Args:
        dst_text: Content of the destination ``LICENSE`` file.

    Returns:
        True when the file declares ``template:sync`` or matches a standard
        Gabriel Frigo MIT license without custom license markers.
    """
    if has_sync_header(dst_text):
        return True
    if CUSTOM_LICENSE_RE.search(dst_text):
        return False
    lines = [line.strip() for line in dst_text.splitlines() if line.strip()]
    if not lines or lines[0] != "MIT License":
        return False
    return any(MIT_COPYRIGHT_RE.match(line) for line in lines[1:5])


def _files_differ(src: str, dst: str) -> bool:
    """Return True when ``dst`` does not exist or its raw bytes differ from ``src``.

    Skips symlinks and directories so callers never follow broken links.

    Args:
        src: Existing source file path.
        dst: Candidate destination file path.

    Returns:
        True when copying ``src`` to ``dst`` would change a regular file.
    """
    if os.path.islink(dst):
        return False
    if os.path.lexists(dst) and not os.path.isfile(dst):
        return False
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
) -> bool:
    """Synchronize a single template file into ``dst`` respecting opt-in headers.

    Args:
        src: Source path inside the template directory.
        dst: Destination path inside the target repository.
        bootstrap: Adopt existing files lacking ``template:sync`` when eligible.
        dry_run: When True, compute whether a change is needed without writing.
        allow_missing: Create ``dst`` when it does not yet exist.

    Returns:
        True when ``dst`` was updated (or would be updated under ``dry_run``).

    Raises:
        SyncError: On malformed local blocks or invalid UTF-8 contents.
    """
    if not os.path.isfile(src):
        return False
    if os.path.islink(dst):
        return False
    if os.path.lexists(dst) and not os.path.isfile(dst):
        return False
    base = os.path.basename(dst)
    if not os.path.lexists(dst):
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
        should_sync = True

    if not should_sync:
        return False

    new_text = merge_hybrid(src_text, dst_text, source=dst, template_source=src)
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
    norm_template = (
        os.path.normcase(os.path.realpath(template_dir)) if template_dir else None
    )
    repos: list[str] = []
    seen_norm: set[str] = set()
    for root, dirs, files in os.walk(abs_root):
        abs_cur = os.path.abspath(root)
        norm_cur = os.path.normcase(os.path.realpath(abs_cur))
        if norm_template and norm_cur == norm_template:
            dirs[:] = []
            continue
        if (".git" in dirs or ".git" in files) and norm_cur not in seen_norm:
            seen_norm.add(norm_cur)
            repos.append(abs_cur)
        dirs[:] = [
            entry
            for entry in sorted(dirs)
            if entry not in PRUNE_DIRS and entry != ".git"
        ]
    return sorted(repos)


def safe_chmod(path: str, mode: int) -> None:
    """Apply ``mode`` to regular non-symlink ``path``, ignoring OS permission errors.

    Args:
        path: Target filesystem path.
        mode: POSIX mode bits to apply.
    """
    if os.path.isfile(path) and not os.path.islink(path):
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
    if not os.path.isfile(src):
        return False
    if os.path.islink(dst) or (os.path.lexists(dst) and not os.path.isfile(dst)):
        return False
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

    Raises:
        SyncError: When any managed file contains malformed sync markers or invalid UTF-8.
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
        ):
            changed.append(rel)

    for rel in RULE_FILES:
        src_rule = os.path.join(template_dir, rel)
        dst_rule = os.path.join(repo_dir, rel)
        if not os.path.isfile(src_rule):
            continue
        allow_missing = has_sync_header(read_text(src_rule))
        if sync_file(
            src_rule,
            dst_rule,
            bootstrap=bootstrap,
            dry_run=dry_run,
            allow_missing=allow_missing,
        ):
            changed.append(rel)

    if not is_hub:
        lic_src = os.path.join(template_dir, "LICENSE")
        lic_dst = os.path.join(repo_dir, "LICENSE")
        if os.path.isfile(lic_src) and not os.path.islink(lic_dst):
            can_sync_lic = not os.path.lexists(lic_dst) or (
                os.path.isfile(lic_dst) and _should_sync_license(read_text(lic_dst))
            )
            if can_sync_lic and _copy_if_changed(lic_src, lic_dst, dry_run):
                changed.append("LICENSE")

    pr_src = os.path.join(template_dir, ".prettierrc")
    pr_dst = os.path.join(repo_dir, ".prettierrc")
    if os.path.isfile(pr_src) and not os.path.islink(pr_dst):
        has_svelte = os.path.isfile(pr_dst) and "svelte" in read_text(pr_dst)
        if not has_svelte and _copy_if_changed(pr_src, pr_dst, dry_run):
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
        ):
            changed.append(dst_rel)
        if not dry_run:
            safe_chmod(dst_mapped, cfg_mode if is_vault else mode)

    if not dry_run:
        hooks_dir = os.path.join(repo_dir, ".githooks")
        if os.path.isdir(hooks_dir):
            for hname in os.listdir(hooks_dir):
                safe_chmod(os.path.join(hooks_dir, hname), hook_mode)
        for fname in os.listdir(repo_dir):
            if fname.endswith(".md"):
                safe_chmod(os.path.join(repo_dir, fname), cfg_mode)
        for rel in RULE_FILES:
            safe_chmod(os.path.join(repo_dir, rel), cfg_mode)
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
        git_res = subprocess.run(
            ["git", "-C", repo_dir, "config", "core.hooksPath", ".githooks"],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.PIPE,
            text=True,
            encoding="utf-8",
            errors="replace",
        )
        if git_res.returncode != 0:
            detail = (git_res.stderr or "").strip() or f"exit {git_res.returncode}"
            print(
                f"[AVISO] {repo_dir}: falha ao configurar core.hooksPath: {detail}",
                file=sys.stderr,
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

    Applies case-insensitive matching on Windows to align with NTFS semantics.

    Args:
        repos: Discovered absolute repository paths.
        workspace_root: Root directory used to compute relative labels.
        filters: Normalized tokens matching relative path, basename, or ``.``.

    Returns:
        Subset of ``repos`` matching at least one filter (or all when empty).
    """
    if not filters:
        return repos
    norm = str.casefold if os.name == "nt" else str
    abs_root = os.path.abspath(workspace_root)
    filter_set = {norm(token) for token in filters}
    matched: list[str] = []
    for repo_dir in repos:
        rel = os.path.relpath(repo_dir, abs_root).replace(os.sep, "/")
        base = os.path.basename(repo_dir)
        if norm(rel) in filter_set or norm(base) in filter_set:
            matched.append(repo_dir)
    return matched


def build_parser() -> argparse.ArgumentParser:
    """Construct the CLI argument parser for ``sync-template.py``.

    Returns:
        Configured ``argparse.ArgumentParser`` instance.
    """
    env_root = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
    default_workspace = os.environ.get("WORKSPACE_ROOT", env_root)
    parser = argparse.ArgumentParser(
        prog="sync-template.py",
        description="Synchronize or drift-check Git repositories against Template/.",
    )
    parser.add_argument(
        "--template-dir",
        default=None,
        help="Path to the authoritative Template directory (default: TEMPLATE_DIR, ./Template, or ../Environment/Template).",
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
        ``2`` on invalid paths, unmatched filters, or malformed sync markers.
    """
    _configure_stdio()
    args = build_parser().parse_args(argv)
    if args.template_dir is not None:
        template_dir = os.path.abspath(args.template_dir)
        source_note = None
    else:
        template_dir, source_note = resolve_default_template_dir()
    workspace_root = os.path.abspath(args.workspace_root)
    dry_run = args.dry_run or args.check

    if not os.path.isdir(template_dir):
        print(f"[ERRO] Diretório Template não encontrado: {template_dir}", file=sys.stderr)
        return 2
    if not os.path.isdir(workspace_root):
        print(f"[ERRO] Diretório raiz não encontrado: {workspace_root}", file=sys.stderr)
        return 2
    if source_note:
        print(f"[INFO] {source_note}: {template_dir}")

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
    try:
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
    except SyncError as exc:
        print(f"[ERRO] {exc}", file=sys.stderr)
        return 2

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
