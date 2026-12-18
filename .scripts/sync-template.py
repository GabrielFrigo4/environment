#!/usr/bin/env python3
# ----------------------------------------------------------------
# Utility: Hybrid Static Template Synchronizer
# ----------------------------------------------------------------

import os
import re
import shutil
import subprocess
import sys

PRUNE_DIRS = {"usr", "elpaca", "node_modules", ".venv", "var", "tmp"}
OPT_IN_MAPPED = (
    (".scripts/_compat.py", "library/_compat.py", 0o644),
    (".scripts/_compat.py", "common/vm/_compat.py", 0o644),
)
SYNC_SCRIPT_PACKAGES = ("lib", "hooks", "tasks")

HASH_START_RE = re.compile(r"^#\s*template:sync:local:start(?:\s+([A-Za-z0-9._-]+))?\s*$")
HASH_END_RE = re.compile(r"^#\s*template:sync:local:end(?:\s+[A-Za-z0-9._-]+)?\s*$")
HTML_START_RE = re.compile(r"^<!--\s*template:sync:local:start(?:\s+([A-Za-z0-9._-]+))?\s*-->$")
HTML_END_RE = re.compile(r"^<!--\s*template:sync:local:end(?:\s+[A-Za-z0-9._-]+)?\s*-->$")
HASH_TAIL_RE = re.compile(r"^#\s*template:sync:local(?:\s+([A-Za-z0-9._-]+))?\s*$")
HTML_TAIL_RE = re.compile(r"^<!--\s*template:sync:local(?:\s+([A-Za-z0-9._-]+))?\s*-->$")


def has_sync_header(text):
    lines = text.splitlines()[:5]
    for line in lines:
        if "template:sync" in line and "template:sync:local" not in line:
            return True
    return False


def extract_local_blocks(text):
    lines = text.splitlines(keepends=True)
    blocks = []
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


def replace_named_block(text, name, replacement):
    lines = text.splitlines(keepends=True)
    out = []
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


def merge_hybrid(template_text, dst_text):
    blocks = extract_local_blocks(dst_text)
    if not blocks:
        return template_text
    merged = template_text
    trailing = []
    for name, block_text in blocks:
        if name:
            merged, replaced = replace_named_block(merged, name, block_text)
            if replaced:
                continue
        trailing.append(block_text.rstrip("\r\n"))
    if trailing:
        merged = merged.rstrip("\r\n") + "\n\n" + "\n\n".join(trailing) + "\n"
    return merged


def read_text(path):
    with open(path, "r", encoding="utf-8", errors="replace") as fp:
        return fp.read()


def write_text(path, content):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="") as fp:
        fp.write(content)


def sync_file(src, dst, bootstrap=False, dry_run=False, allow_missing=True, is_env_root=False):
    if not os.path.isfile(src):
        return False
    base = os.path.basename(dst)
    if not os.path.exists(dst):
        if not allow_missing:
            return False
        if not dry_run:
            os.makedirs(os.path.dirname(dst), exist_ok=True)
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


def find_git_repos(workspace_root):
    repos = []
    for root, dirs, files in os.walk(workspace_root):
        if ".git" in dirs or ".git" in files:
            repos.append(root)
        dirs[:] = [d for d in sorted(dirs) if d not in PRUNE_DIRS and d != ".git"]
    return sorted(repos)


def safe_chmod(path, mode):
    if os.path.exists(path):
        try:
            os.chmod(path, mode)
        except OSError:
            pass


def sync_repo(repo_dir, template_dir, bootstrap=False, dry_run=False):
    repo_name = os.path.basename(os.path.abspath(repo_dir))
    is_env_root = repo_name == "Environment"
    if not dry_run:
        os.makedirs(os.path.join(repo_dir, ".githooks"), exist_ok=True)
        os.makedirs(os.path.join(repo_dir, ".github", "workflows"), exist_ok=True)

    pairs = [
        (".githooks/pre-commit", True),
        (".githooks/commit-msg", True),
        (".github/workflows/ci.yml", True),
        (".scripts/actions.py", True),
        (".scripts/ui.sh", True),
        (".editorconfig", True),
        (".gitattributes", True),
        (".gitignore", False),
        (".prettierignore", True),
        ("Makefile", False),
    ]
    if not is_env_root:
        pairs.extend([
            ("PRINCIPLES.md", True),
            ("CONTRIBUTING.md", True),
            ("AGENTS.md", True),
        ])

    for rel, allow_missing in pairs:
        sync_file(
            os.path.join(template_dir, rel),
            os.path.join(repo_dir, rel),
            bootstrap=bootstrap,
            dry_run=dry_run,
            allow_missing=allow_missing,
            is_env_root=is_env_root,
        )

    if not is_env_root:
        lic_src = os.path.join(template_dir, "LICENSE")
        lic_dst = os.path.join(repo_dir, "LICENSE")
        if os.path.isfile(lic_src) and (not os.path.exists(lic_dst) or "Gabriel Frigo" in read_text(lic_dst)):
            if not dry_run:
                shutil.copy2(lic_src, lic_dst)

    pr_src = os.path.join(template_dir, ".prettierrc")
    pr_dst = os.path.join(repo_dir, ".prettierrc")
    if os.path.isfile(pr_src):
        if not (os.path.isfile(pr_dst) and "svelte" in read_text(pr_dst)):
            if not dry_run:
                shutil.copy2(pr_src, pr_dst)

    audit_dst_dir = os.path.join(repo_dir, ".scripts", "audit")
    audit_src_dir = os.path.join(template_dir, ".scripts", "audit")
    if os.path.isdir(audit_dst_dir) and os.path.isdir(audit_src_dir):
        for fname in sorted(os.listdir(audit_src_dir)):
            sfile = os.path.join(audit_src_dir, fname)
            dfile = os.path.join(audit_dst_dir, fname)
            if os.path.isfile(sfile):
                sync_file(sfile, dfile, bootstrap=bootstrap, dry_run=dry_run, allow_missing=True)
                if not dry_run and fname.endswith(".py"):
                    safe_chmod(dfile, 0o755)

    is_vault = repo_name == "Vault"
    cfg_mode = 0o600 if is_vault else 0o644
    for pkg_name in SYNC_SCRIPT_PACKAGES:
        pkg_src_dir = os.path.join(template_dir, ".scripts", pkg_name)
        pkg_dst_dir = os.path.join(repo_dir, ".scripts", pkg_name)
        if os.path.isdir(pkg_src_dir):
            for fname in sorted(os.listdir(pkg_src_dir)):
                if fname == "__pycache__" or fname.endswith((".pyc", ".pyo", ".pyd")):
                    continue
                sfile = os.path.join(pkg_src_dir, fname)
                dfile = os.path.join(pkg_dst_dir, fname)
                if os.path.isfile(sfile):
                    sync_file(
                        sfile,
                        dfile,
                        bootstrap=bootstrap,
                        dry_run=dry_run,
                        allow_missing=True,
                        is_env_root=is_env_root,
                    )
                    if not dry_run:
                        safe_chmod(dfile, cfg_mode)

    for src_rel, dst_rel, mode in OPT_IN_MAPPED:
        src_mapped = os.path.join(template_dir, src_rel)
        dst_mapped = os.path.join(repo_dir, dst_rel)
        sync_file(
            src_mapped,
            dst_mapped,
            bootstrap=False,
            dry_run=dry_run,
            allow_missing=False,
            is_env_root=is_env_root,
        )
        if not dry_run and os.path.isfile(dst_mapped):
            safe_chmod(dst_mapped, 0o600 if repo_name == "Vault" else mode)

    if not dry_run:
        is_vault = repo_name == "Vault"
        hook_mode = 0o700 if is_vault else 0o755
        cfg_mode = 0o600 if is_vault else 0o644
        hooks_dir = os.path.join(repo_dir, ".githooks")
        if os.path.isdir(hooks_dir):
            for hname in os.listdir(hooks_dir):
                safe_chmod(os.path.join(hooks_dir, hname), hook_mode)
        for fname in os.listdir(repo_dir):
            if fname.endswith(".md"):
                safe_chmod(os.path.join(repo_dir, fname), cfg_mode)
        for rel in (".editorconfig", ".gitattributes", ".prettierrc", ".prettierignore", ".github/workflows/ci.yml", "LICENSE", "Makefile"):
            safe_chmod(os.path.join(repo_dir, rel), cfg_mode)
        safe_chmod(os.path.join(repo_dir, ".scripts", "actions.py"), hook_mode)
        safe_chmod(os.path.join(repo_dir, ".scripts", "ui.sh"), hook_mode)
        subprocess.run(
            ["git", "-C", repo_dir, "config", "core.hooksPath", ".githooks"],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )


def main():
    env_root = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
    template_dir = os.environ.get("TEMPLATE_DIR", os.path.join(env_root, "Template"))
    workspace_root = os.environ.get("WORKSPACE_ROOT", os.path.abspath(os.path.join(env_root, "..")))
    bootstrap = os.environ.get("BOOTSTRAP_SYNC", "0") == "1"
    dry_run = os.environ.get("DRY_RUN", "0") == "1"

    print("🔄 Sincronizando arquétipo Template em todos os repositórios Git...")
    for repo_dir in find_git_repos(workspace_root):
        repo_name = os.path.basename(repo_dir)
        print(f"  📦 Sincronizando: {repo_name} ({repo_dir})")
        sync_repo(repo_dir, template_dir, bootstrap=bootstrap, dry_run=dry_run)
    print("✅ Todos os repositórios foram sincronizados com o Template!")


if __name__ == "__main__":
    main()
