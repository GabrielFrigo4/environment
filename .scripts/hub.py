#!/usr/bin/env python3
# ----------------------------------------------------------------
# Script: Environment Hub Cross-Platform Orchestrator
# ----------------------------------------------------------------
"""Cross-platform orchestrator for Environment hub (Windows, Linux, FreeBSD).

Pure Python 3.11+ stdlib replacement for POSIX shell loops, ``find``,
``xargs``, and ``rm -rf`` recipes in the root ``Makefile``.
"""

from __future__ import annotations

import argparse
import os
import re
import shutil
import stat
import subprocess
import sys
from pathlib import Path
from typing import Sequence

SCRIPT_DIR = Path(__file__).resolve().parent
ROOT = SCRIPT_DIR.parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

import _ui as ui  # noqa: E402

HUB_NAME = 'Environment'
REPOS: tuple[str, ...] = ('Setup', 'Shell', 'Vault', 'Profile')
EDITORS: tuple[str, ...] = ('Editor/Emacs', 'Editor/Helix', 'Editor/NeoVim', 'Editor/Vim')
ALL_REPOS: tuple[str, ...] = REPOS + EDITORS
PRIVATE_REPOS: tuple[tuple[str, str], ...] = (('Vault', 'GabrielFrigo4/vault'),)
CLEAN_SUBDIRS: tuple[str, ...] = ('Setup', 'Shell', 'Vault', 'Profile', 'Editor/Emacs', 'Editor/Helix', 'Editor/NeoVim', 'Editor/Vim')
CLEAN_EXTRA_DIRS: tuple[str, ...] = ()
SKIP_OSS: bool = False
HAS_GITMODULES_GUARD: bool = False
PRETTIER_EXCLUDES: tuple[str, ...] = ()
TEST_SH_EXCLUDES: tuple[str, ...] = ()
CHECK_SUBMODULES_IN_AUDIT: bool = False
CHECK_GITIGNORE_PRIVATE: bool = False
HOOKS_IN_PRIVATE: bool = False
PORTFOLIO_PRETTIER: bool = False
CLONE_ORDER: str = 'gh_then_ssh'
AUDIT_EXTRA_MAKE_CHECK: tuple[tuple[str, str], ...] = ()
IS_ENVIRONMENT: bool = True

COMMON_EXCLUDE_DIRS: frozenset[str] = frozenset({
    ".git",
    ".venv",
    "node_modules",
    "var",
    "tmp",
    "build",
    "dist",
    "target",
    ".cache",
})
PRETTIER_EXTS: frozenset[str] = frozenset({
    ".md",
    ".json",
    ".jsonc",
    ".yml",
    ".yaml",
    ".html",
    ".css",
})
CACHE_DIR_NAMES: frozenset[str] = frozenset({
    "__pycache__",
    ".pytest_cache",
    ".ruff_cache",
    ".mypy_cache",
})
TEMP_FILE_RE = re.compile(
    r"(__pycache__/|\.pyc$|\.DS_Store$|\.bak$|\.swp$|\.tmp$)"
)
CONFLICT_MARKER_RE = re.compile(rb"^(<<<<<<< |>>>>>>> )", re.MULTILINE)


def _is_oss_path(rel_path: str) -> bool:
    norm = rel_path.replace("\\", "/").strip("/")
    parts = norm.split("/")
    return "OSS" in parts


def _is_excluded_rel(rel_posix: str, prefixes: Sequence[str]) -> bool:
    norm = rel_posix.replace("\\", "/").lstrip("./")
    for prefix in prefixes:
        p = prefix.replace("\\", "/").strip("/")
        if norm == p or norm.startswith(p + "/"):
            return True
    return False


def _run(
    cmd: Sequence[str],
    *,
    cwd: Path | None = None,
    check: bool = False,
    capture: bool = False,
) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        list(cmd),
        cwd=str(cwd or ROOT),
        check=check,
        text=True,
        encoding="utf-8",
        errors="replace",
        stdout=subprocess.PIPE if capture else None,
        stderr=subprocess.PIPE if capture else None,
    )


def _find_sh() -> str | None:
    for candidate in ("sh", "bash", "zsh"):
        found = shutil.which(candidate)
        if found:
            return found
    return None


def _find_audit_sh() -> str | None:
    for candidate in ("bash", "zsh", "sh"):
        found = shutil.which(candidate)
        if found:
            return found
    return None


def _find_make() -> str:
    return shutil.which("make") or "make"


def _has_git_marker(path: Path) -> bool:
    return (path / ".git").exists()


def _iter_git_repos(root: Path) -> list[Path]:
    found: list[Path] = []
    for dirpath, dirnames, filenames in os.walk(root):
        current = Path(dirpath)
        if ".git" in dirnames:
            found.append(current)
            dirnames.remove(".git")
        elif ".git" in filenames:
            found.append(current)
    found.sort(key=lambda p: (len(p.relative_to(root).parts), str(p)))
    return found


def _iter_files(
    base: Path,
    *,
    exts: frozenset[str] | None = None,
    exclude_dirs: frozenset[str] = COMMON_EXCLUDE_DIRS,
    exclude_prefixes: Sequence[str] = (),
) -> list[Path]:
    results: list[Path] = []
    for dirpath, dirnames, filenames in os.walk(base):
        current = Path(dirpath)
        pruned: list[str] = []
        for d in sorted(dirnames):
            if d in exclude_dirs:
                continue
            rel = (current / d).relative_to(ROOT).as_posix()
            if _is_excluded_rel(rel, exclude_prefixes):
                continue
            pruned.append(d)
        dirnames[:] = pruned
        for name in sorted(filenames):
            file_path = current / name
            if exts is not None and file_path.suffix.lower() not in exts:
                continue
            rel = file_path.relative_to(ROOT).as_posix()
            if _is_excluded_rel(rel, exclude_prefixes):
                continue
            results.append(file_path)
    return results


def _remove_tree(path: Path) -> None:
    if not path.exists() and not path.is_symlink():
        return
    if path.is_file() or path.is_symlink():
        try:
            path.chmod(stat.S_IWUSR | stat.S_IRUSR)
        except OSError:
            pass
        path.unlink(missing_ok=True)
        return

    def _on_rm_error(func: object, target: str, _exc: object) -> None:
        try:
            os.chmod(target, stat.S_IWUSR | stat.S_IRUSR | stat.S_IXUSR)
        except OSError:
            pass
        if callable(func):
            func(target)

    try:
        shutil.rmtree(path, onerror=_on_rm_error)
    except OSError:
        pass


def _git_branch(repo_dir: Path) -> str:
    res = _run(
        ["git", "-C", str(repo_dir), "branch", "--show-current"],
        capture=True,
    )
    branch = (res.stdout or "").strip() if res.returncode == 0 else ""
    return branch or "detached"


def _git_switch_main(repo_dir: Path) -> bool:
    for args in (["checkout", "main"], ["switch", "main"]):
        res = _run(["git", "-C", str(repo_dir), *args], capture=True)
        if res.returncode == 0:
            return True
    return False


def _git_pull(repo_dir: Path) -> bool:
    res = _run(
        ["git", "-C", str(repo_dir), "pull", "--ff-only"],
        capture=True,
    )
    if res.returncode == 0:
        return True
    res2 = _run(["git", "-C", str(repo_dir), "pull"])
    return res2.returncode == 0


def _clone_private(dir_name: str, slug: str) -> None:
    target = ROOT / dir_name
    if _has_git_marker(target):
        ui.info(f"{dir_name} ja clonado.")
        return

    ssh_url = f"git@github.com:{slug}.git"
    has_gh = shutil.which("gh") is not None
    attempts = (
        ("gh", ["gh", "repo", "clone", slug, str(target)])
        if CLONE_ORDER == "gh_then_ssh"
        else ("SSH", ["git", "clone", ssh_url, str(target)])
    )
    fallback = (
        ("SSH", ["git", "clone", ssh_url, str(target)])
        if CLONE_ORDER == "gh_then_ssh"
        else ("gh", ["gh", "repo", "clone", slug, str(target)])
    )

    for label, cmd in (attempts, fallback):
        if label == "gh" and not has_gh:
            continue
        res = _run(cmd, capture=True)
        if res.returncode == 0:
            ui.ok(f"{dir_name} clonado com sucesso via {label}!")
            return

    ui.warn(f"{dir_name}: clone falhou (verifique SSH ou login no gh).")


def _submodule_paths() -> list[str]:
    if not (ROOT / ".gitmodules").is_file():
        return []
    res = _run(
        ["git", "config", "--file", ".gitmodules", "--get-regexp", "path"],
        capture=True,
    )
    paths: list[str] = []
    if res.returncode == 0 and res.stdout:
        for line in res.stdout.splitlines():
            parts = line.split(None, 1)
            if len(parts) == 2:
                paths.append(parts[1].strip())
    return paths


def cmd_clone(_args: argparse.Namespace) -> int:
    if not HAS_GITMODULES_GUARD or (ROOT / ".gitmodules").is_file():
        ui.step(f"Inicializando submodulos de {HUB_NAME}...")
        _run(["git", "submodule", "update", "--init", "--recursive"])
        ui.ok("Submodulos publicos inicializados!")

    if PRIVATE_REPOS:
        ui.step("Verificando repositorios privados...")
        for dir_name, slug in PRIVATE_REPOS:
            _clone_private(dir_name, slug)

    rc = cmd_main(_args)
    if IS_ENVIRONMENT:
        rc = cmd_hooks(_args) or rc
    ui.ok(f"{HUB_NAME} pronto!")
    return rc


def cmd_main(_args: argparse.Namespace) -> int:
    ui.step("Alternando repositorios clonados para a branch main...")
    if IS_ENVIRONMENT:
        targets = list(ALL_REPOS)
        for rel in targets:
            repo_dir = ROOT / rel
            if _has_git_marker(repo_dir):
                ui.sub(f"{rel} -> main")
                if not _git_switch_main(repo_dir):
                    ui.warn(f"{rel}: falha ao alternar para main.")
            else:
                ui.info(f"{rel}: nao clonado, pulando.")
    else:
        if not HAS_GITMODULES_GUARD or (ROOT / ".gitmodules").is_file():
            for sm in _submodule_paths():
                sm_dir = ROOT / sm
                if _has_git_marker(sm_dir):
                    _git_switch_main(sm_dir)
        targets = list(REPOS) + [d for d, _ in PRIVATE_REPOS]
        for rel in targets:
            if SKIP_OSS and _is_oss_path(rel):
                continue
            repo_dir = ROOT / rel
            if _has_git_marker(repo_dir):
                ui.sub(f"{rel} -> main")
                if not _git_switch_main(repo_dir):
                    ui.warn(f"{rel}: falha ao alternar para main.")
            else:
                ui.info(f"{rel}: nao clonado, pulando.")
    ui.ok("Repositorios ativos configurados na branch main!")
    return 0


def cmd_pull(_args: argparse.Namespace) -> int:
    cmd_main(_args)
    if IS_ENVIRONMENT:
        ui.step("Atualizando submodulos publicos...")
        _run(["git", "submodule", "update", "--remote", "--merge"])
        for rel in ALL_REPOS:
            repo_dir = ROOT / rel
            if _has_git_marker(repo_dir):
                ui.sub(f"Pulling {rel}...")
                if not _git_pull(repo_dir):
                    ui.warn(f"{rel}: pull falhou.")
        home = Path.home()
        osh = Path(os.environ.get("OSH") or (home / ".oh-my-bash"))
        if osh.is_dir():
            ui.sub("Pulling Oh-My-Bash...")
            _run(["git", "-C", str(osh), "pull", "--ff-only"], capture=True)
        zsh = Path(os.environ.get("ZSH") or (home / ".oh-my-zsh"))
        if zsh.is_dir():
            ui.sub("Pulling Oh-My-Zsh...")
            _run(["git", "-C", str(zsh), "pull", "--ff-only"], capture=True)
    elif PRIVATE_REPOS:
        if not HAS_GITMODULES_GUARD or (ROOT / ".gitmodules").is_file():
            ui.step("Sincronizando submodulos publicos...")
            for sm in _submodule_paths():
                sm_dir = ROOT / sm
                if _has_git_marker(sm_dir):
                    ui.sub(f"Pulling {sm}...")
                    if not _git_pull(sm_dir):
                        ui.warn(f"Falha ao atualizar {sm}")
        ui.step("Atualizando repositorios privados...")
        for rel, _ in PRIVATE_REPOS:
            if SKIP_OSS and _is_oss_path(rel):
                continue
            repo_dir = ROOT / rel
            if _has_git_marker(repo_dir):
                ui.sub(f"Pulling {rel}...")
                if not _git_pull(repo_dir):
                    ui.warn(f"Falha ao atualizar {rel}")
    else:
        ui.step("Sincronizando submodulos com os branches remotos...")
        _run(["git", "submodule", "update", "--remote", "--merge"])
    ui.ok("Sincronizacao concluida!")
    return 0


def cmd_uped(_args: argparse.Namespace) -> int:
    ui.step("Atualizando a Suite de Editores (git pull --ff-only)...")
    for ed in EDITORS:
        ed_dir = ROOT / ed
        if _has_git_marker(ed_dir):
            ui.sub(f"Pulling {ed}...")
            res = _run(["git", "-C", str(ed_dir), "pull", "--ff-only"])
            if res.returncode != 0:
                ui.warn(f"{ed}: git pull falhou.")
        else:
            ui.info(f"{ed}: nao inicializado, pulando.")
    ui.ok("Suite de Editores atualizada")
    return 0


def cmd_upgit(_args: argparse.Namespace) -> int:
    ui.step("Atualizando repositorios Git...")
    for repo_dir in _iter_git_repos(ROOT):
        rel = repo_dir.relative_to(ROOT).as_posix() or "."
        if SKIP_OSS and _is_oss_path(rel):
            continue
        ui.sub(rel)
        if not _git_pull(repo_dir):
            ui.warn(f"Falha ao atualizar {rel}")
    ui.ok("Repositorios Git atualizados!")
    return 0


def cmd_status(_args: argparse.Namespace) -> int:
    if IS_ENVIRONMENT:
        ui.banner("Hub Orquestrador")
        ui.sub(f"[{_git_branch(ROOT)}] Environment:")
        _run(["git", "status", "-s"])
        ui.banner("O Quarteto de Infraestrutura")
        for rel in REPOS:
            repo_dir = ROOT / rel
            if _has_git_marker(repo_dir):
                ui.sub(f"[{_git_branch(repo_dir)}] {rel}:")
                _run(["git", "-C", str(repo_dir), "status", "-s"])
            else:
                ui.info(f"[nao clonado] {rel}")
        ui.banner("A Suite de Editores")
        for ed in EDITORS:
            ed_dir = ROOT / ed
            if _has_git_marker(ed_dir):
                ui.sub(f"[{_git_branch(ed_dir)}] {ed}:")
                _run(["git", "-C", str(ed_dir), "status", "-s"])
            else:
                ui.info(f"[nao clonado] {ed}")
        return 0

    if not HAS_GITMODULES_GUARD or (ROOT / ".gitmodules").is_file():
        ui.step("Submodulos Publicos")
        _run(["git", "submodule", "status"])
    if PRIVATE_REPOS:
        ui.step("Repositorios Privados")
        for rel, _ in PRIVATE_REPOS:
            repo_dir = ROOT / rel
            if _has_git_marker(repo_dir):
                print(f"[{_git_branch(repo_dir)}] {rel}:")
                _run(["git", "-C", str(repo_dir), "status", "-s"])
            else:
                print(f"[nao clonado] {rel} (privado)")
    return 0


def cmd_hooks(_args: argparse.Namespace) -> int:
    hooks_dir = ROOT / ".githooks"
    if os.name != "nt" and hooks_dir.is_dir():
        for entry in hooks_dir.iterdir():
            if entry.is_file():
                try:
                    entry.chmod(0o755)
                except OSError:
                    pass
    _run(["git", "config", "core.hooksPath", ".githooks"], capture=True)
    if HOOKS_IN_PRIVATE:
        for rel, _ in PRIVATE_REPOS:
            repo_dir = ROOT / rel
            if _has_git_marker(repo_dir):
                _run(
                    ["git", "-C", str(repo_dir), "config", "core.hooksPath", ".githooks"],
                    capture=True,
                )
    ui.ok("Hooks configurados com sucesso em .githooks!")
    return 0


def _check_sh_syntax(files: Sequence[Path], sh_bin: str) -> int:
    for path in files:
        res = _run([sh_bin, "-n", str(path)])
        if res.returncode != 0:
            ui.err(f"Erro de sintaxe em: {path}")
            return res.returncode or 1
    return 0


def cmd_test(_args: argparse.Namespace) -> int:
    ui.step("Validando integridade e scripts de automacao...")
    sh_bin = _find_audit_sh() if IS_ENVIRONMENT else _find_sh()
    if sh_bin is None:
        ui.warn("Shell POSIX nao encontrado no PATH; pulando verificacao de .sh.")
    else:
        if IS_ENVIRONMENT:
            for d in ("Setup", "Vault", "Profile", "Editor"):
                target_dir = ROOT / d
                if target_dir.is_dir():
                    sh_files = _iter_files(
                        target_dir,
                        exts=frozenset({".sh"}),
                        exclude_dirs=frozenset({".git"}),
                    )
                    rc = _check_sh_syntax(sh_files, sh_bin)
                    if rc != 0:
                        return rc
        else:
            sh_files = _iter_files(
                ROOT,
                exts=frozenset({".sh"}),
                exclude_dirs=frozenset({".git", ".venv", "node_modules"}),
                exclude_prefixes=TEST_SH_EXCLUDES,
            )
            rc = _check_sh_syntax(sh_files, sh_bin)
            if rc != 0:
                return rc
            hooks_dir = ROOT / ".githooks"
            if hooks_dir.is_dir():
                hook_files = _iter_files(hooks_dir, exclude_dirs=frozenset())
                rc = _check_sh_syntax(hook_files, sh_bin)
                if rc != 0:
                    return rc

    if IS_ENVIRONMENT:
        test_sync = ROOT / ".scripts" / "test-sync-template.py"
        if test_sync.is_file():
            res = _run([sys.executable, "-B", "-X", "utf8", str(test_sync)])
            if res.returncode != 0:
                return res.returncode
        make_bin = _find_make()
        if (ROOT / "Template" / "tests").is_dir():
            res = _run([make_bin, "test"], cwd=ROOT / "Template")
            if res.returncode != 0:
                return res.returncode
        cmd_doctest_optional(_args)
        if (ROOT / "Shell").is_dir():
            res = _run([make_bin, "test"], cwd=ROOT / "Shell")
            if res.returncode != 0:
                return res.returncode

    ui.ok("Validacao de sintaxe aprovada!")
    return 0


def _run_env_audit() -> int:
    py = [sys.executable, "-B", "-X", "utf8"]
    make_bin = _find_make()
    sh_bin = _find_audit_sh()

    if sh_bin and (ROOT / "environment.sh").is_file():
        if _run([sh_bin, "-n", "environment.sh"]).returncode != 0:
            return 1

    ui.step("[1/7] Auditando Setup...")
    if _run([*py, "Setup/.scripts/audit/all.py"]).returncode != 0:
        return 1

    ui.step("[2/7] Auditando Profile...")
    if _run([*py, "Profile/.scripts/audit/all.py"]).returncode != 0:
        return 1

    ui.step("[3/7] Validando sintaxe do Shell...")
    if sh_bin and (ROOT / "Shell").is_dir():
        shell_sh = _iter_files(
            ROOT / "Shell",
            exts=frozenset({".sh"}),
            exclude_dirs=frozenset({".git"}),
        )
        if _check_sh_syntax(shell_sh, sh_bin) != 0:
            return 1
    luac = shutil.which("luac")
    lua_file = ROOT / "Shell/target/windows/cmd/profile.lua"
    if luac and lua_file.is_file():
        if _run([luac, "-p", str(lua_file)]).returncode != 0:
            return 1

    ui.step("[4/7] Validando sintaxe e auditoria do Vault...")
    if (ROOT / "Vault/vault.sh").is_file() and sh_bin:
        vault_sh = _iter_files(
            ROOT / "Vault",
            exts=frozenset({".sh"}),
            exclude_dirs=frozenset({".git"}),
        )
        if _check_sh_syntax(vault_sh, sh_bin) != 0:
            return 1
        if _run([sh_bin, "Vault/vault.sh", "audit"]).returncode != 0:
            return 1
    else:
        ui.info("Vault privado ausente neste clone; pulando.")

    ui.step("[5/7] Validando a Suite de Editores (Sintaxe & Headless)...")
    if _run([make_bin, "test"], cwd=ROOT / "Editor/Helix").returncode != 0:
        return 1
    if sh_bin and (ROOT / "Editor").is_dir():
        editor_sh = _iter_files(
            ROOT / "Editor",
            exts=frozenset({".sh"}),
            exclude_dirs=frozenset({".git"}),
        )
        if _check_sh_syntax(editor_sh, sh_bin) != 0:
            return 1
        ui.ok("Editor Shell Scripts: sintaxe POSIX OK")
    for ed in ("Editor/NeoVim", "Editor/Vim", "Editor/Emacs"):
        if _run([make_bin, "test"], cwd=ROOT / ed).returncode != 0:
            return 1

    ui.step("[6/7] Auditando Template...")
    if _run([*py, "Template/.scripts/audit/all.py"]).returncode != 0:
        return 1

    ui.step("[7/7] Auditando skills, rules e AGENTS.md em todo o ecossistema...")
    for rel in (
        ".",
        "Shell",
        "Vault",
        "Editor/Emacs",
        "Editor/Helix",
        "Editor/NeoVim",
        "Editor/Vim",
    ):
        if (ROOT / rel).is_dir():
            if _run([*py, "Template/.scripts/audit/skills.py", "--root", rel]).returncode != 0:
                return 1

    ui.sub("[Trava] Verificando drift de arquivos sincronizados com Template...")
    if _run([*py, ".scripts/sync-template.py", "--check", "--workspace-root", "."]).returncode != 0:
        return 1

    ui.sub("[Trava] Verificando ausencia de __pycache__ e *.py[cod] na arvore...")
    if _run([*py, ".scripts/tasks", "check-bytecode"]).returncode != 0:
        return 1

    ui.ok("Todas as auditorias estaticas aprovadas")
    return 0


def cmd_audit(_args: argparse.Namespace) -> int:
    if IS_ENVIRONMENT:
        return _run_env_audit()

    rc = cmd_test(_args)
    if rc != 0:
        return rc

    ui.step("Executando auditoria estatica de integridade e padroes...")
    make_bin = _find_make()
    for subdir, target in AUDIT_EXTRA_MAKE_CHECK:
        sub_path = ROOT / subdir
        if (sub_path / "Makefile").is_file():
            res = _run([make_bin, target], cwd=sub_path)
            if res.returncode != 0:
                return res.returncode

    if CHECK_SUBMODULES_IN_AUDIT and (ROOT / ".gitmodules").is_file():
        sm_res = _run(["git", "submodule", "status"], capture=True)
        for line in (sm_res.stdout or "").splitlines():
            parts = line.split()
            if parts and parts[0].startswith("U"):
                path = parts[1] if len(parts) > 1 else "?"
                ui.err(f"Conflito no submodulo: {path}")
                return 1

    hooks_dir = ROOT / ".githooks"
    if os.name != "nt" and hooks_dir.is_dir():
        for entry in sorted(hooks_dir.iterdir()):
            if entry.is_file() and not os.access(entry, os.X_OK):
                ui.err(f"Gancho sem permissao executavel: {entry}")
                return 1

    if CHECK_GITIGNORE_PRIVATE and PRIVATE_REPOS:
        gitignore = ROOT / ".gitignore"
        lines = set()
        if gitignore.is_file():
            lines = {
                ln.strip()
                for ln in gitignore.read_text(encoding="utf-8", errors="replace").splitlines()
            }
        for rel, _ in PRIVATE_REPOS:
            if not ({rel, f"{rel}/", f"/{rel}/"} & lines):
                ui.err(f"Repositorio privado ausente do .gitignore: {rel}")
                return 1

    tracked_res = _run(["git", "ls-files"], capture=True)
    tracked = [ln for ln in (tracked_res.stdout or "").splitlines() if ln]
    bad_temp = [p for p in tracked if TEMP_FILE_RE.search(p)]
    if bad_temp:
        ui.err("Arquivos temporarios rastreados: " + ", ".join(bad_temp[:10]))
        return 1

    for rel in tracked:
        fp = ROOT / rel
        if not fp.is_file():
            continue
        try:
            data = fp.read_bytes()
        except OSError:
            continue
        if CONFLICT_MARKER_RE.search(data):
            ui.err(f"Marcador de conflito encontrado em: {rel}")
            return 1

    ui.ok("Auditoria estatica aprovada!")
    return 0


def cmd_prettier(args: argparse.Namespace) -> int:
    check_mode = bool(args.check)
    flag = "--check" if check_mode else "--write"
    if check_mode:
        ui.step("Validando formatacao (MD, JSON, YAML, HTML, CSS) com Prettier...")
    else:
        ui.step("Formatando arquivos (MD, JSON, YAML, HTML, CSS) com Prettier...")

    prettier_bin = shutil.which("prettier")
    npx_bin = shutil.which("npx")
    if prettier_bin:
        base_cmd = [prettier_bin, flag]
    elif npx_bin:
        base_cmd = [npx_bin, "--yes", "prettier", flag]
    else:
        if check_mode:
            ui.info("Prettier nao instalado; pulando validacao.")
        else:
            ui.warn("Prettier nao encontrado no PATH.")
        return 0

    files = _iter_files(
        ROOT,
        exts=PRETTIER_EXTS,
        exclude_dirs=COMMON_EXCLUDE_DIRS,
        exclude_prefixes=PRETTIER_EXCLUDES,
    )
    chunk_size = 64
    for idx in range(0, len(files), chunk_size):
        chunk = [str(p.relative_to(ROOT)) for p in files[idx : idx + chunk_size]]
        res = _run([*base_cmd, *chunk])
        if res.returncode != 0:
            return res.returncode

    if PORTFOLIO_PRETTIER:
        portfolio_dir = ROOT / "Identity/Portfolio"
        if (portfolio_dir / "Makefile").is_file():
            if check_mode:
                if (portfolio_dir / "node_modules").is_dir():
                    _run([_find_make(), "lint"], cwd=portfolio_dir)
            else:
                _run([_find_make(), "format"], cwd=portfolio_dir)

    if check_mode:
        ui.ok("Formatacao 100% em conformidade!")
    else:
        ui.ok(f"Arquivos de {HUB_NAME} formatados com Prettier!")
    return 0


def cmd_clean(_args: argparse.Namespace) -> int:
    ui.step(f"Limpando artefatos, caches e ambientes virtuais em {HUB_NAME}...")
    make_bin = _find_make()
    for rel in CLEAN_SUBDIRS:
        if SKIP_OSS and _is_oss_path(rel):
            continue
        sub_dir = ROOT / rel
        if (sub_dir / "Makefile").is_file():
            _run([make_bin, "clean"], cwd=sub_dir, capture=True)

    _remove_tree(ROOT / ".venv")
    for extra in CLEAN_EXTRA_DIRS:
        _remove_tree(ROOT / extra)

    for dirpath, dirnames, _filenames in os.walk(ROOT):
        current = Path(dirpath)
        keep: list[str] = []
        for d in dirnames:
            if d in CACHE_DIR_NAMES:
                _remove_tree(current / d)
            elif d == ".git":
                continue
            else:
                keep.append(d)
        dirnames[:] = keep

    ui.ok(f"Limpeza de {HUB_NAME} concluida!")
    return 0


def cmd_sync_template(args: argparse.Namespace) -> int:
    cmd = [sys.executable, "-B", "-X", "utf8", str(ROOT / ".scripts/sync-template.py")]
    if args.check:
        cmd.append("--check")
    cmd.extend(["--workspace-root", "."])
    if args.only:
        cmd.extend(["--only", args.only])
    return _run(cmd).returncode


def cmd_sync_docs(_args: argparse.Namespace) -> int:
    ui.step("Sincronizando documentacao canonica do hub (ENVIRONMENT.md e PRINCIPLES.md)...")
    for rel in ALL_REPOS:
        target_dir = ROOT / rel
        if target_dir.is_dir():
            for doc in ("ENVIRONMENT.md", "PRINCIPLES.md"):
                src = ROOT / doc
                dst = target_dir / doc
                if src.is_file():
                    shutil.copy2(src, dst)
                    if os.name != "nt":
                        try:
                            dst.chmod(0o600 if rel == "Vault" else 0o644)
                        except OSError:
                            pass
            ui.ok(f"{rel}: ENVIRONMENT.md e PRINCIPLES.md sincronizados")
    ui.ok("Documentacao do ecossistema sincronizada")
    return 0


def cmd_scaffold(args: argparse.Namespace) -> int:
    if not args.dir:
        ui.err("Uso: make scaffold DIR=<caminho> [NAME=<nome>] [DESC=<descricao>] [APP=<app>]")
        ui.info(
            'Exemplo: make scaffold DIR="../Personal/Laboratory/NovoProjeto" '
            'NAME="NovoProjeto" DESC="Descricao do projeto"'
        )
        return 1
    target = Path(args.dir).expanduser()
    name = args.name or target.name
    desc = args.desc or f"Repositorio soberano {name}"
    app = args.app or name.lower().replace(" ", "-")
    ui.step(f"Scaffolding novo repositorio em {target}...")
    target.mkdir(parents=True, exist_ok=True)
    shutil.copytree(ROOT / "Template", target, dirs_exist_ok=True)
    _run(["git", "init"], cwd=target, capture=True)
    init_sh = target / "init.sh"
    sh_bin = _find_sh()
    if init_sh.is_file() and sh_bin:
        _run([sh_bin, str(init_sh), name, desc, app], cwd=target, capture=True)
        init_sh.unlink(missing_ok=True)
    if os.name != "nt":
        for folder in (".githooks", ".scripts/audit"):
            p = target / folder
            if p.is_dir():
                for f in p.iterdir():
                    if f.is_file():
                        try:
                            f.chmod(0o755)
                        except OSError:
                            pass
        ui_sh = target / ".scripts/ui.sh"
        if ui_sh.is_file():
            try:
                ui_sh.chmod(0o755)
            except OSError:
                pass
    _run(["git", "config", "core.hooksPath", ".githooks"], cwd=target, capture=True)
    ui.ok(f"Repositorio {name} scaffolded em {target}")
    return 0


def cmd_strip(args: argparse.Namespace) -> int:
    if not args.target:
        ui.err("Uso: make strip TARGET=<diretorio>")
        ui.info("Exemplo: make strip TARGET=~/.emacs.d")
        return 1
    target = Path(args.target).expanduser()
    if not target.is_dir():
        ui.err(f"Diretorio '{target}' nao encontrado.")
        return 1
    ui.step(f"Aplicando purga Zero-Bloat em {target}...")
    for entry in list(target.iterdir()):
        if entry.name.startswith(".git") or entry.name in (".agents", "docs"):
            _remove_tree(entry)
        elif entry.is_file() and entry.suffix.lower() == ".md":
            entry.unlink(missing_ok=True)
    ui.ok(f"{target} purgado para modo Standalone Limpo (Zero-Bloat)")
    return 0


def cmd_env_script(args: argparse.Namespace) -> int:
    sh_bin = _find_sh()
    if sh_bin is None:
        ui.err("Shell POSIX nao encontrado no PATH para executar script.")
        return 1
    return _run([sh_bin, args.script, *args.extra], cwd=ROOT / args.cwd).returncode


def cmd_doctest_optional(_args: argparse.Namespace) -> int:
    tasks_cmd = [sys.executable, "-B", "-X", "utf8", ".scripts/tasks"]
    res = _run([*tasks_cmd, "check-py"], capture=True)
    if (res.stdout or "").strip() == "ok":
        return _run([*tasks_cmd, "doctest"]).returncode
    ui.info("Python 3.11+ ausente; pulando doctests.")
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=f"{HUB_NAME} Hub Orchestrator")
    sub = parser.add_subparsers(dest="command", required=True)

    sub.add_parser("clone").set_defaults(func=cmd_clone)
    sub.add_parser("main").set_defaults(func=cmd_main)
    sub.add_parser("pull").set_defaults(func=cmd_pull)
    sub.add_parser("upgit").set_defaults(func=cmd_upgit)
    sub.add_parser("status").set_defaults(func=cmd_status)
    sub.add_parser("hooks").set_defaults(func=cmd_hooks)
    sub.add_parser("test").set_defaults(func=cmd_test)
    sub.add_parser("audit").set_defaults(func=cmd_audit)
    sub.add_parser("clean").set_defaults(func=cmd_clean)

    p_prettier = sub.add_parser("prettier")
    p_prettier.add_argument("--check", action="store_true")
    p_prettier.set_defaults(func=cmd_prettier)

    p_sync = sub.add_parser("sync-template")
    p_sync.add_argument("--check", action="store_true")
    p_sync.add_argument("--only", default="")
    p_sync.set_defaults(func=cmd_sync_template)

    if IS_ENVIRONMENT:
        sub.add_parser("uped").set_defaults(func=cmd_uped)
        sub.add_parser("sync-docs").set_defaults(func=cmd_sync_docs)
        sub.add_parser("doctest-optional").set_defaults(func=cmd_doctest_optional)

        p_scaf = sub.add_parser("scaffold")
        p_scaf.add_argument("--dir", default="")
        p_scaf.add_argument("--name", default="")
        p_scaf.add_argument("--desc", default="")
        p_scaf.add_argument("--app", default="")
        p_scaf.set_defaults(func=cmd_scaffold)

        p_strip = sub.add_parser("strip")
        p_strip.add_argument("--target", default="")
        p_strip.set_defaults(func=cmd_strip)

        p_env = sub.add_parser("env-script")
        p_env.add_argument("--cwd", default=".")
        p_env.add_argument("script")
        p_env.add_argument("extra", nargs="*")
        p_env.set_defaults(func=cmd_env_script)

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    return int(args.func(args))


if __name__ == "__main__":
    raise SystemExit(main())
