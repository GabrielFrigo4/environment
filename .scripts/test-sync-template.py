#!/usr/bin/env python3
# ----------------------------------------------------------------
# Test: Hybrid Static Template Synchronizer
# ----------------------------------------------------------------
"""Unit and integration tests for ``Environment/.scripts/sync-template.py``."""

from __future__ import annotations

import contextlib
import importlib.util
import io
import os
import tempfile

_SCRIPT = os.path.join(os.path.dirname(__file__), "sync-template.py")
_SPEC = importlib.util.spec_from_file_location("sync_template", _SCRIPT)
sync_mod = importlib.util.module_from_spec(_SPEC)
_SPEC.loader.exec_module(sync_mod)


def _assert_mode(path: str, expected: int) -> None:
    """Assert POSIX permission bits on non-Windows platforms.

    Args:
        path: Filesystem path to inspect.
        expected: Expected octal mode bits (masked with ``0o777``).
    """
    if os.name != "nt":
        assert (os.stat(path).st_mode & 0o777) == expected, (path, oct(os.stat(path).st_mode))


def _assert_sync_error(fn: object, *args: object, **kwargs: object) -> str:
    """Assert that calling ``fn`` raises ``sync_mod.SyncError``.

    Args:
        fn: Callable expected to fail validation.
        *args: Positional arguments passed to ``fn``.
        **kwargs: Keyword arguments passed to ``fn``.

    Returns:
        Error message text from the raised exception.
    """
    try:
        fn(*args, **kwargs)
    except sync_mod.SyncError as exc:
        return str(exc)
    raise AssertionError(f"Esperava SyncError em {fn!r}")


def _seed_template(tpl_dir: str) -> None:
    """Populate a minimal synthetic ``Template/`` directory for testing.

    Args:
        tpl_dir: Destination directory path to populate.
    """
    os.makedirs(os.path.join(tpl_dir, ".githooks"), exist_ok=True)
    os.makedirs(os.path.join(tpl_dir, ".github", "workflows"), exist_ok=True)
    files = (
        (".githooks/pre-commit", "#!/usr/bin/env sh\n# template:sync\necho hook_v2\n"),
        (".githooks/commit-msg", "#!/usr/bin/env sh\n# template:sync\necho msg_v2\n"),
        (".github/workflows/ci.yml", "# template:sync\nname: CI_V2\n"),
        (".editorconfig", "# template:sync\nroot = true\n"),
        (".gitattributes", "# template:sync\n* text=auto\n"),
        (".gitignore", "# template:sync\n*.tmp\n"),
        (".prettierrc", '{"useTabs": true}\n'),
        (".prettierignore", "# template:sync\n.git/\n"),
        ("PRINCIPLES.md", "<!-- template:sync -->\n# Principles V2\n"),
        ("CONTRIBUTING.md", "<!-- template:sync -->\n# Contributing V2\n"),
        ("AGENTS.md", "<!-- template:sync -->\n# Agents V2\n"),
        ("LICENSE", "MIT License\nCopyright (c) Gabriel Frigo\n"),
        (
            "Makefile",
            ".POSIX:\n# template:sync\n"
            "# template:sync:local:start actions_repos\n"
            "ACTIONS_REPOS = .\n"
            "# template:sync:local:end actions_repos\n"
            "actions:\n\t@echo ok\n"
            "actions-audit:\n\t@echo audit\n",
        ),
    )
    for rel, body in files:
        sync_mod.write_text(os.path.join(tpl_dir, rel), body)


def _run_cli(argv: list[str]) -> tuple[int, str, str]:
    """Invoke ``sync_mod.main`` capturing stdout and stderr streams.

    Args:
        argv: CLI arguments passed to ``main``.

    Returns:
        Tuple ``(exit_code, stdout_text, stderr_text)``.
    """
    out = io.StringIO()
    err = io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        code = sync_mod.main(argv)
    return code, out.getvalue(), err.getvalue()


def test_core_sync_and_opt_in() -> None:
    """Verify hybrid merge, frozen files, Vault modes, packages, and idempotency."""
    with tempfile.TemporaryDirectory() as tmp:
        tpl_dir = os.path.join(tmp, "Template")
        repo = os.path.join(tmp, "DemoRepo")
        vault = os.path.join(tmp, "Vault")
        _seed_template(tpl_dir)
        os.makedirs(os.path.join(repo, ".git"))
        os.makedirs(os.path.join(vault, ".git"))

        sync_mod.write_text(
            os.path.join(repo, ".gitattributes"),
            "# template:sync\n* text=old\n\n"
            "# template:sync:local:start\n*.secret filter=git-crypt\n# template:sync:local:end\n",
        )
        sync_mod.write_text(
            os.path.join(repo, ".gitignore"),
            "# template:sync\n*.old\n\n# template:sync:local\n/Vault/\n",
        )
        sync_mod.write_text(
            os.path.join(repo, "AGENTS.md"),
            "<!-- template:sync -->\n# Old Agents\n\n"
            "<!-- template:sync:local:start -->\n## Local Rules\n- Keep this\n"
            "<!-- template:sync:local:end -->\n",
        )
        sync_mod.write_text(os.path.join(repo, "CONTRIBUTING.md"), "# Custom Frozen Contributing\n")
        sync_mod.write_text(
            os.path.join(repo, "Makefile"),
            ".POSIX:\n# template:sync\n"
            "# template:sync:local:start actions_repos\n"
            "ACTIONS_REPOS = . SubA SubB\n"
            "# template:sync:local:end actions_repos\n"
            "# template:sync:local:start\ntest:\n\t@echo local\n# template:sync:local:end\n",
        )

        pending = sync_mod.sync_repo(repo, tpl_dir, bootstrap=False, dry_run=True)
        assert ".gitattributes" in pending
        assert "* text=old" in sync_mod.read_text(os.path.join(repo, ".gitattributes"))
        assert not os.path.exists(os.path.join(repo, ".githooks"))

        applied = sync_mod.sync_repo(repo, tpl_dir, bootstrap=False, dry_run=False)
        assert applied == pending
        ga = sync_mod.read_text(os.path.join(repo, ".gitattributes"))
        assert "* text=auto" in ga and "*.secret filter=git-crypt" in ga
        gi = sync_mod.read_text(os.path.join(repo, ".gitignore"))
        assert "*.tmp" in gi and "# template:sync:local\n/Vault/\n" in gi
        ag = sync_mod.read_text(os.path.join(repo, "AGENTS.md"))
        assert "# Agents V2" in ag and "## Local Rules\n- Keep this" in ag
        assert sync_mod.read_text(os.path.join(repo, "CONTRIBUTING.md")) == "# Custom Frozen Contributing\n"
        mk = sync_mod.read_text(os.path.join(repo, "Makefile"))
        assert "actions:" in mk and "actions-audit:" in mk
        assert "ACTIONS_REPOS = . SubA SubB" in mk and "echo local" in mk

        assert sync_mod.sync_repo(repo, tpl_dir, bootstrap=False, dry_run=False) == []
        assert sync_mod.sync_repo(repo, tpl_dir, bootstrap=False, dry_run=True) == []
        assert sync_mod.read_text(os.path.join(repo, ".gitattributes")) == ga
        assert sync_mod.read_text(os.path.join(repo, ".gitignore")) == gi
        assert sync_mod.read_text(os.path.join(repo, "AGENTS.md")) == ag

        sync_mod.write_text(os.path.join(repo, "LICENSE"), "MIT License\nCopyright (c) Gabriel Frigo OLD\n")
        assert sync_mod.sync_repo(repo, tpl_dir, bootstrap=False, dry_run=True) == ["LICENSE"]
        assert sync_mod.sync_repo(repo, tpl_dir, bootstrap=False, dry_run=False) == ["LICENSE"]
        assert sync_mod.sync_repo(repo, tpl_dir, bootstrap=False, dry_run=True) == []

        sync_mod.write_text(
            os.path.join(repo, "LICENSE"),
            "Apache License\nVersion 2.0\nMaintainer: Gabriel Frigo\n",
        )
        assert sync_mod.sync_repo(repo, tpl_dir, bootstrap=False, dry_run=True) == []
        assert "Apache License" in sync_mod.read_text(os.path.join(repo, "LICENSE"))

        sync_mod.write_text(os.path.join(repo, ".prettierrc"), '{"useTabs": false}\n')
        assert sync_mod.sync_repo(repo, tpl_dir, bootstrap=False, dry_run=True) == [".prettierrc"]
        assert sync_mod.sync_repo(repo, tpl_dir, bootstrap=False, dry_run=False) == [".prettierrc"]
        assert sync_mod.sync_repo(repo, tpl_dir, bootstrap=False, dry_run=True) == []

        sync_mod.sync_repo(vault, tpl_dir, bootstrap=False, dry_run=False)
        _assert_mode(os.path.join(vault, ".githooks", "pre-commit"), 0o700)
        _assert_mode(os.path.join(vault, "AGENTS.md"), 0o600)
        _assert_mode(os.path.join(repo, "AGENTS.md"), 0o644)
        _assert_mode(os.path.join(repo, ".githooks", "pre-commit"), 0o755)

        compat_v2 = "# template:sync\nMIN_PYTHON = (3, 11)\n"
        sync_mod.write_text(os.path.join(tpl_dir, ".scripts", "_compat.py"), compat_v2)
        sync_mod.sync_repo(repo, tpl_dir, bootstrap=True, dry_run=False)
        assert not os.path.exists(os.path.join(repo, "library", "_compat.py"))
        assert not os.path.exists(os.path.join(repo, "common", "vm", "_compat.py"))
        sync_mod.sync_repo(vault, tpl_dir, bootstrap=True, dry_run=False)
        assert not os.path.exists(os.path.join(vault, "library", "_compat.py"))

        shell_repo = os.path.join(tmp, "ShellLike")
        os.makedirs(os.path.join(shell_repo, ".git"))
        sh_compat = os.path.join(shell_repo, "library", "_compat.py")
        sync_mod.write_text(sh_compat, "# template:sync\nMIN_PYTHON = (3, 9)\n")
        assert "library/_compat.py" in sync_mod.sync_repo(shell_repo, tpl_dir, dry_run=True)
        assert "3, 9" in sync_mod.read_text(sh_compat)
        sync_mod.sync_repo(shell_repo, tpl_dir, dry_run=False)
        assert sync_mod.read_text(sh_compat) == compat_v2
        _assert_mode(sh_compat, 0o644)

        setup_repo = os.path.join(tmp, "SetupLike")
        os.makedirs(os.path.join(setup_repo, ".git"))
        vm_compat = os.path.join(setup_repo, "common", "vm", "_compat.py")
        sync_mod.write_text(vm_compat, "# template:sync\nMIN_PYTHON = (3, 10)\n")
        sync_mod.sync_repo(setup_repo, tpl_dir, dry_run=False)
        assert sync_mod.read_text(vm_compat) == compat_v2
        _assert_mode(vm_compat, 0o644)

        frozen_repo = os.path.join(tmp, "FrozenLike")
        os.makedirs(os.path.join(frozen_repo, ".git"))
        fr_compat = os.path.join(frozen_repo, "library", "_compat.py")
        sync_mod.write_text(fr_compat, "CUSTOM = True\n")
        sync_mod.sync_repo(frozen_repo, tpl_dir, bootstrap=True, dry_run=False)
        assert sync_mod.read_text(fr_compat) == "CUSTOM = True\n"

        v_compat = os.path.join(vault, "library", "_compat.py")
        sync_mod.write_text(v_compat, "# template:sync\nMIN_PYTHON = (3, 10)\n")
        sync_mod.sync_repo(vault, tpl_dir, dry_run=False)
        assert sync_mod.read_text(v_compat) == compat_v2
        _assert_mode(v_compat, 0o600)

        ui_v2 = "# template:sync\nDEFAULT_OS_ICON = \"\\ue8cc\"\n"
        sync_mod.write_text(os.path.join(tpl_dir, ".scripts", "_ui.py"), ui_v2)
        sync_mod.sync_repo(repo, tpl_dir, bootstrap=True, dry_run=False)
        assert not os.path.exists(os.path.join(repo, "library", "_ui.py"))
        assert not os.path.exists(os.path.join(repo, "common", "vm", "_ui.py"))
        sh_ui = os.path.join(shell_repo, "library", "_ui.py")
        sync_mod.write_text(sh_ui, "# template:sync\nDEFAULT_OS_ICON = \"old\"\n")
        assert "library/_ui.py" in sync_mod.sync_repo(shell_repo, tpl_dir, dry_run=True)
        sync_mod.sync_repo(shell_repo, tpl_dir, dry_run=False)
        assert sync_mod.read_text(sh_ui) == ui_v2
        _assert_mode(sh_ui, 0o644)
        vm_ui = os.path.join(setup_repo, "common", "vm", "_ui.py")
        sync_mod.write_text(vm_ui, "# template:sync\nDEFAULT_OS_ICON = \"old\"\n")
        sync_mod.sync_repo(setup_repo, tpl_dir, dry_run=False)
        assert sync_mod.read_text(vm_ui) == ui_v2
        _assert_mode(vm_ui, 0o644)

        for pkg, fname, body in (
            ("lib", "__init__.py", "# template:sync\nMIN_PYTHON = (3, 11)\n"),
            ("lib", "policy.py", "# template:sync\nPOLICY_V = 2\n"),
            ("hooks", "__init__.py", "# template:sync\n"),
            ("hooks", "pre_commit.py", "# template:sync\nHOOK_V = 2\n"),
            ("tasks", "__init__.py", "# template:sync\n"),
            ("tasks", "__main__.py", "# template:sync\n"),
            ("tasks", "cli.py", "# template:sync\nTASK_V = 1\n"),
        ):
            sync_mod.write_text(os.path.join(tpl_dir, ".scripts", pkg, fname), body)
        os.makedirs(os.path.join(tpl_dir, ".scripts", "lib", "__pycache__"), exist_ok=True)
        with open(os.path.join(tpl_dir, ".scripts", "lib", "stale.pyc"), "wb") as fp:
            fp.write(b"pyc")
        sync_mod.write_text(
            os.path.join(tpl_dir, ".githooks", "pre-commit"),
            "#!/usr/bin/env sh\n# template:sync\necho shim_v3\n"
            "# template:sync:local:start post-checks\n"
            "# template:sync:local:end post-checks\nexit 0\n",
        )
        sync_mod.write_text(
            os.path.join(shell_repo, ".githooks", "pre-commit"),
            "#!/usr/bin/env sh\n# template:sync\necho shim_old\n"
            "# template:sync:local:start post-checks\necho gen_completions\n"
            "# template:sync:local:end post-checks\nexit 0\n",
        )
        sync_mod.sync_repo(shell_repo, tpl_dir, dry_run=True)
        assert not os.path.exists(os.path.join(shell_repo, ".scripts", "lib", "policy.py"))
        sync_mod.sync_repo(shell_repo, tpl_dir, dry_run=False)
        pc = sync_mod.read_text(os.path.join(shell_repo, ".githooks", "pre-commit"))
        assert "shim_v3" in pc and "gen_completions" in pc
        assert pc.index("gen_completions") < pc.index("exit 0")
        _assert_mode(os.path.join(shell_repo, ".scripts", "lib", "policy.py"), 0o644)
        _assert_mode(os.path.join(shell_repo, ".scripts", "tasks", "cli.py"), 0o644)
        assert not os.path.exists(os.path.join(shell_repo, ".scripts", "lib", "stale.pyc"))

        sync_mod.write_text(os.path.join(tpl_dir, ".prettierignore"), "# template:sync\n.git/\ndist/\n")
        sync_mod.write_text(
            os.path.join(vault, ".prettierignore"),
            "# template:sync\n.git/\n\n# template:sync:local:start\ntokens/*\n# template:sync:local:end\n",
        )
        sync_mod.write_text(
            os.path.join(vault, "Makefile"),
            ".POSIX:\n# template:sync\n"
            "# template:sync:local:start actions_repos\nACTIONS_REPOS = .\n"
            "# template:sync:local:end actions_repos\n",
        )
        if os.name != "nt":
            os.chmod(os.path.join(vault, "Makefile"), 0o644)
        sync_mod.sync_repo(vault, tpl_dir, dry_run=False)
        v_pi = sync_mod.read_text(os.path.join(vault, ".prettierignore"))
        assert "dist/" in v_pi and "tokens/*" in v_pi
        _assert_mode(os.path.join(vault, ".prettierignore"), 0o600)
        _assert_mode(os.path.join(vault, ".scripts", "tasks", "cli.py"), 0o600)
        _assert_mode(os.path.join(vault, "Makefile"), 0o600)
        assert sync_mod.sync_repo(vault, tpl_dir, dry_run=True) == []


def test_hub_detection_audit_opt_in_and_cli() -> None:
    """Verify generic hub detection, audit opt-in, pruning, and CLI flags."""
    with tempfile.TemporaryDirectory() as tmp:
        ws = os.path.join(tmp, "Workspace")
        hub_env = os.path.join(ws, "Environment")
        tpl_dir = os.path.join(hub_env, "Template")
        hub_foundation = os.path.join(ws, "Foundation")
        hub_venture = os.path.join(ws, "Venture")
        child_doctor_only = os.path.join(hub_foundation, "DoctorOnly")
        child_audited = os.path.join(hub_foundation, "Editor", "Vim")
        child_vault = os.path.join(hub_env, "Vault")
        pruned_repo = os.path.join(hub_foundation, "__pycache__", "Ignored")

        _seed_template(tpl_dir)
        sync_mod.write_text(
            os.path.join(tpl_dir, ".scripts", "audit", "all.py"),
            "#!/usr/bin/env python3\n# template:sync\nprint('ok')\n",
        )
        sync_mod.write_text(
            os.path.join(tpl_dir, ".scripts", "audit", "README.md"),
            "<!-- template:sync -->\n# Audit\n",
        )
        os.makedirs(os.path.join(tpl_dir, ".git"))

        for repo in (hub_env, hub_foundation, hub_venture, child_doctor_only, child_audited, child_vault, pruned_repo):
            os.makedirs(os.path.join(repo, ".git"))

        sync_mod.write_text(os.path.join(hub_foundation, ".gitmodules"), "")
        sync_mod.write_text(os.path.join(hub_venture, ".template-hub"), "")
        sync_mod.write_text(os.path.join(child_doctor_only, ".scripts", "audit", "doctor.sh"), "#!/usr/bin/env sh\n")
        sync_mod.write_text(os.path.join(child_audited, ".scripts", "audit", "all.py"), "#!/usr/bin/env python3\n# template:sync\nprint('old')\n")
        sync_mod.write_text(os.path.join(child_vault, ".scripts", "audit", "all.py"), "#!/usr/bin/env python3\n# template:sync\nprint('old')\n")

        assert sync_mod.is_hub_repo(hub_foundation)
        assert sync_mod.is_hub_repo(hub_venture)
        assert not sync_mod.is_hub_repo(child_doctor_only)

        discovered = sync_mod.find_git_repos(ws, template_dir=tpl_dir)
        assert os.path.abspath(tpl_dir) not in discovered
        assert os.path.abspath(pruned_repo) not in discovered
        assert os.path.abspath(hub_foundation) in discovered

        code, out, err = _run_cli(["--template-dir", tpl_dir, "--workspace-root", hub_foundation, "--check"])
        assert code == 1, (code, out, err)
        assert "[DRIFT]" in out and "Drift detectado" in err
        assert not os.path.exists(os.path.join(hub_foundation, ".githooks"))

        code, out, err = _run_cli(["--template-dir", tpl_dir, "--workspace-root", hub_foundation, "--dry-run"])
        assert code == 0, (code, out, err)
        assert "[DRY-RUN]" in out
        assert not os.path.exists(os.path.join(hub_foundation, ".githooks"))

        only_arg = "doctoronly,editor/vim" if os.name == "nt" else "DoctorOnly,Editor/Vim"
        code, out, err = _run_cli([
            "--template-dir", tpl_dir,
            "--workspace-root", hub_foundation,
            "--only", only_arg,
            "--only", ".",
        ])
        assert code == 0, (code, out, err)
        assert not os.path.exists(os.path.join(hub_foundation, "AGENTS.md"))
        assert not os.path.exists(os.path.join(hub_foundation, "LICENSE"))
        assert os.path.isfile(os.path.join(child_doctor_only, "AGENTS.md"))
        assert not os.path.exists(os.path.join(child_doctor_only, ".scripts", "audit", "all.py"))
        assert "print('ok')" in sync_mod.read_text(os.path.join(child_audited, ".scripts", "audit", "all.py"))
        assert os.path.isfile(os.path.join(child_audited, ".scripts", "audit", "README.md"))
        _assert_mode(os.path.join(child_audited, ".scripts", "audit", "all.py"), 0o755)
        _assert_mode(os.path.join(child_audited, ".scripts", "audit", "README.md"), 0o644)

        sync_mod.sync_repo(hub_venture, tpl_dir, dry_run=False)
        assert not os.path.exists(os.path.join(hub_venture, "AGENTS.md"))
        assert not os.path.exists(os.path.join(hub_venture, "LICENSE"))

        sync_mod.sync_repo(child_vault, tpl_dir, dry_run=False)
        _assert_mode(os.path.join(child_vault, ".scripts", "audit", "all.py"), 0o700)
        _assert_mode(os.path.join(child_vault, ".scripts", "audit", "README.md"), 0o600)

        code, out, err = _run_cli(["--template-dir", tpl_dir, "--workspace-root", hub_foundation, "--check"])
        assert code == 0, (code, out, err)
        assert "0 drift" in out and err == ""

        code, _, err = _run_cli(["--template-dir", tpl_dir, "--workspace-root", hub_foundation, "--only", "DoesNotExist"])
        assert code == 2 and "DoesNotExist" in err

        code, _, err = _run_cli(["--template-dir", os.path.join(tmp, "Missing"), "--workspace-root", hub_foundation])
        assert code == 2 and "Template" in err


def test_local_block_validation_and_tail_safety() -> None:
    """Reject nested, duplicate, mismatched, and unclosed local blocks cleanly."""
    nested = (
        "# template:sync\n"
        "# template:sync:local:start outer\n"
        "# template:sync:local:start inner\n"
        "x = 1\n"
        "# template:sync:local:end inner\n"
        "# template:sync:local:end outer\n"
    )
    assert "aninhado" in _assert_sync_error(sync_mod.extract_local_blocks, nested)

    duplicate = (
        "# template:sync\n"
        "# template:sync:local:start vars\nA = 1\n# template:sync:local:end vars\n"
        "# template:sync:local:start vars\nB = 2\n# template:sync:local:end vars\n"
    )
    assert "duplicado" in _assert_sync_error(sync_mod.extract_local_blocks, duplicate)

    mismatched = (
        "# template:sync\n"
        "# template:sync:local:start foo\nA = 1\n# template:sync:local:end bar\n"
    )
    assert "diverge" in _assert_sync_error(sync_mod.extract_local_blocks, mismatched)

    mismatched_unnamed_end = (
        "# template:sync\n"
        "# template:sync:local:start foo\nA = 1\n# template:sync:local:end\n"
    )
    assert "diverge" in _assert_sync_error(sync_mod.extract_local_blocks, mismatched_unnamed_end)

    unclosed = (
        "# template:sync\n"
        "# template:sync:local:start open_slot\nA = 1\n"
    )
    assert "não fechado" in _assert_sync_error(sync_mod.extract_local_blocks, unclosed)

    orphan_end = "# template:sync\n# template:sync:local:end orphan\n"
    assert "sem :start" in _assert_sync_error(sync_mod.extract_local_blocks, orphan_end)

    style_mismatch = (
        "<!-- template:sync -->\n"
        "<!-- template:sync:local:start note -->\ntext\n# template:sync:local:end note\n"
    )
    assert "estilo" in _assert_sync_error(sync_mod.extract_local_blocks, style_mismatch)

    tpl_with_slot_and_tail = (
        "# template:sync\n"
        "# template:sync:local:start named\nDEFAULT = 1\n# template:sync:local:end named\n"
        "# template:sync:local named\n"
    )
    dst_with_tail = (
        "# template:sync\n"
        "# template:sync:local named\nCUSTOM_TAIL = 2\n"
    )
    merged = sync_mod.merge_hybrid(tpl_with_slot_and_tail, dst_with_tail)
    assert "DEFAULT = 1" in merged
    assert merged.count("# template:sync:local named") == 1
    assert "CUSTOM_TAIL = 2" in merged

    with tempfile.TemporaryDirectory() as tmp:
        tpl_dir = os.path.join(tmp, "Template")
        repo = os.path.join(tmp, "BadRepo")
        _seed_template(tpl_dir)
        os.makedirs(os.path.join(repo, ".git"))
        sync_mod.write_text(os.path.join(repo, ".gitattributes"), unclosed)
        code, _, err = _run_cli(["--template-dir", tpl_dir, "--workspace-root", tmp, "--check"])
        assert code == 2, (code, err)
        assert "não fechado" in err


def test_rules_sync_crlf_headers_and_safety() -> None:
    """Verify .agents/rules sync, CRLF drift detection, strict headers, UTF-8, and sibling resolution."""
    assert sync_mod.has_sync_header("# template:sync\nline2\n")
    assert sync_mod.has_sync_header("<!-- template:sync -->\n# Title\n")
    assert sync_mod.has_sync_header(
        "---\ndescription: Rule\nalways_on: true\n---\n\n<!-- template:sync -->\n# Rule\n"
    )
    assert not sync_mod.has_sync_header("# disabled template:sync-legacy\n")
    assert not sync_mod.has_sync_header("# template:sync:local\n")
    assert not sync_mod.has_sync_header("Documentation mentioning template:sync marker.\n")

    with tempfile.TemporaryDirectory() as tmp:
        ws = os.path.join(tmp, "Workspace")
        env_hub = os.path.join(ws, "Environment")
        tpl_dir = os.path.join(env_hub, "Template")
        other_hub = os.path.join(ws, "Foundation")
        other_scripts = os.path.join(other_hub, ".scripts")
        repo = os.path.join(tmp, "RuleRepo")
        os.makedirs(other_scripts, exist_ok=True)
        os.makedirs(os.path.join(repo, ".git"))
        _seed_template(tpl_dir)

        old_env = os.environ.pop("TEMPLATE_DIR", None)
        try:
            resolved, note = sync_mod.resolve_default_template_dir(other_scripts)
            assert os.path.normcase(resolved) == os.path.normcase(os.path.abspath(tpl_dir))
            assert note is not None and "Environment/Template" in note
        finally:
            if old_env is not None:
                os.environ["TEMPLATE_DIR"] = old_env

        clean_rule_tpl = (
            "---\ndescription: Clean\nalways_on: true\n---\n\n"
            "<!-- template:sync -->\n# Clean Code V2\n"
            "<!-- template:sync:local:start extra -->\n<!-- template:sync:local:end extra -->\n"
        )
        principles_rule_tpl = (
            "---\ndescription: Principles\nalways_on: true\n---\n\n"
            "<!-- template:sync -->\n# Principles V2\n"
        )
        sync_mod.write_text(os.path.join(tpl_dir, ".agents", "rules", "clean-code.md"), clean_rule_tpl)
        sync_mod.write_text(os.path.join(tpl_dir, ".agents", "rules", "principles.md"), principles_rule_tpl)

        sync_mod.write_text(
            os.path.join(repo, ".agents", "rules", "clean-code.md"),
            "---\ndescription: Clean\nalways_on: true\n---\n\n"
            "<!-- template:sync -->\n# Clean Code OLD\n"
            "<!-- template:sync:local:start extra -->\n- Local rule\n<!-- template:sync:local:end extra -->\n",
        )
        sync_mod.write_text(
            os.path.join(repo, ".gitattributes"),
            "# template:sync\r\n* text=auto\r\n",
        )

        pending = sync_mod.sync_repo(repo, tpl_dir, dry_run=True)
        assert ".agents/rules/clean-code.md" in pending
        assert ".agents/rules/principles.md" in pending
        assert ".gitattributes" in pending

        sync_mod.sync_repo(repo, tpl_dir, dry_run=False)
        clean_dst = sync_mod.read_text(os.path.join(repo, ".agents", "rules", "clean-code.md"))
        assert "# Clean Code V2" in clean_dst and "- Local rule" in clean_dst
        assert os.path.isfile(os.path.join(repo, ".agents", "rules", "principles.md"))
        ga_raw = sync_mod.read_text(os.path.join(repo, ".gitattributes"))
        assert "\r\n" not in ga_raw and "* text=auto\n" in ga_raw

        sync_mod.write_text(
            os.path.join(repo, ".agents", "rules", "principles.md"),
            "# Custom frozen rule without header\n",
        )
        sync_mod.sync_repo(repo, tpl_dir, dry_run=False)
        assert (
            sync_mod.read_text(os.path.join(repo, ".agents", "rules", "principles.md"))
            == "# Custom frozen rule without header\n"
        )

        bad_utf8 = os.path.join(repo, ".editorconfig")
        with open(bad_utf8, "wb") as fp:
            fp.write(b"# template:sync\n\xff\xfeinvalid\n")
        assert "UTF-8" in _assert_sync_error(sync_mod.read_text, bad_utf8)
        sync_mod.write_text(bad_utf8, "# template:sync\nroot = true\n")

        dir_path = os.path.join(repo, "dir.md")
        os.makedirs(dir_path, exist_ok=True)
        if os.name != "nt":
            os.chmod(dir_path, 0o755)
            sync_mod.safe_chmod(dir_path, 0o644)
            _assert_mode(dir_path, 0o755)

        lic_path = os.path.join(repo, "LICENSE")
        if os.path.isfile(lic_path):
            os.unlink(lic_path)
        os.makedirs(lic_path, exist_ok=True)
        assert "LICENSE" not in sync_mod.sync_repo(repo, tpl_dir, dry_run=True)

        broken_link = os.path.join(repo, "CONTRIBUTING.md")
        if os.path.isfile(broken_link):
            os.unlink(broken_link)
        try:
            os.symlink(os.path.join(tmp, "nonexistent-target.md"), broken_link)
        except OSError:
            pass
        else:
            assert "CONTRIBUTING.md" not in sync_mod.sync_repo(repo, tpl_dir, dry_run=True)
            assert "CONTRIBUTING.md" not in sync_mod.sync_repo(repo, tpl_dir, dry_run=False)


def run_tests() -> None:
    """Execute all ``sync-template.py`` verification routines."""
    test_core_sync_and_opt_in()
    test_hub_detection_audit_opt_in_and_cli()
    test_local_block_validation_and_tail_safety()
    test_rules_sync_crlf_headers_and_safety()
    print("OK: test-sync-template.py")


if __name__ == "__main__":
    run_tests()
