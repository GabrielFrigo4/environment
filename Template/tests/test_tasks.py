# ----------------------------------------------------------------
# Test: Offline Unit & CLI Suite for Shared Task Runner
# ----------------------------------------------------------------
"""Unit and CLI tests for ``Template/.scripts/tasks``."""

from __future__ import annotations

import io
import os
import shutil
import stat
import subprocess
import sys
import tempfile
import unittest
from contextlib import contextmanager, redirect_stderr, redirect_stdout
from pathlib import Path
from unittest import mock

_TEMPLATE_ROOT = Path(__file__).resolve().parent.parent
_SCRIPTS_DIR = _TEMPLATE_ROOT / ".scripts"
if str(_SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(_SCRIPTS_DIR))

from tasks import cli  # noqa: E402


@contextmanager
def _chdir(path: Path):
    """Temporarily change the working directory to ``path``."""
    prev = Path.cwd()
    os.chdir(path)
    try:
        yield
    finally:
        os.chdir(prev)


def _write_text(path: Path, text: str) -> None:
    """Write UTF-8 text creating parent directories as needed."""
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="") as fp:
        fp.write(text)


def _install_tasks(repo: Path) -> None:
    """Copy ``.scripts/{lib,tasks}`` into ``repo``."""
    for pkg in ("lib", "tasks"):
        src_dir = _SCRIPTS_DIR / pkg
        dst_dir = repo / ".scripts" / pkg
        dst_dir.mkdir(parents=True, exist_ok=True)
        for item in src_dir.iterdir():
            if item.is_file() and item.suffix == ".py":
                shutil.copy2(item, dst_dir / item.name)
                os.chmod(dst_dir / item.name, 0o644)


class TestTasksCli(unittest.TestCase):
    """Tests covering shared task subcommands and direct package invocation."""

    def test_direct_entrypoint_check_py_and_help(self) -> None:
        """Run ``python3 -B .scripts/tasks`` for check-py, help, and Makefile listing."""
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)
            _install_tasks(repo)
            _write_text(
                repo / "Makefile",
                'help:\n\t_ui_help_cmd "demo" "Run demo"\n\t$(UI) help-cmd "build" "Build all"\n',
            )
            env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1")

            probe = subprocess.run(
                [sys.executable, "-B", ".scripts/tasks", "check-py"],
                cwd=str(repo),
                env=env,
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
            )
            self.assertEqual(probe.returncode, 0)
            self.assertEqual(probe.stdout.strip(), "ok")

            help_res = subprocess.run(
                [sys.executable, "-B", ".scripts/tasks", "help"],
                cwd=str(repo),
                env=env,
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
            )
            self.assertEqual(help_res.returncode, 0)
            self.assertIn("demo", help_res.stdout)
            self.assertIn("build", help_res.stdout)
            self.assertFalse((repo / ".scripts" / "tasks" / "__pycache__").exists())

    def test_hooks_sets_modes_for_standard_and_vault_repos(self) -> None:
        """Apply 0755 to normal repos, 0700 to Vault, and set core.hooksPath."""
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            normal = root / "Demo"
            vault = root / "Vault"
            for repo in (normal, vault):
                subprocess.run(["git", "init", "-q", str(repo)], check=True)
                _write_text(repo / ".githooks" / "pre-commit", "#!/usr/bin/env sh\nexit 0\n")
                os.chmod(repo / ".githooks" / "pre-commit", 0o644)
            plain_dir = root / "Template"
            _write_text(plain_dir / ".githooks" / "commit-msg", "#!/usr/bin/env sh\nexit 0\n")
            os.chmod(plain_dir / ".githooks" / "commit-msg", 0o644)

            with _chdir(root), redirect_stdout(io.StringIO()):
                rc = cli.main(["hooks", "Demo", "Vault", "Template", "Missing"])
            self.assertEqual(rc, 0)
            if os.name != "nt":
                self.assertEqual(stat.S_IMODE((normal / ".githooks" / "pre-commit").stat().st_mode), 0o755)
                self.assertEqual(stat.S_IMODE((vault / ".githooks" / "pre-commit").stat().st_mode), 0o700)
                self.assertEqual(stat.S_IMODE((plain_dir / ".githooks" / "commit-msg").stat().st_mode), 0o755)
            for repo in (normal, vault):
                cfg = subprocess.check_output(
                    ["git", "-C", str(repo), "config", "--get", "core.hooksPath"],
                    text=True,
                    encoding="utf-8",
                    errors="replace",
                ).strip()
                self.assertEqual(cfg, ".githooks")

    def test_clean_preserves_bin_by_default_and_honors_flags(self) -> None:
        """Keep bin/ unless --dir bin is passed and skip nested Git repositories."""
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "repo"
            root.mkdir()
            _write_text(root / "bin" / "keep.sh", "echo hi\n")
            _write_text(root / ".tmp" / "scratch.txt", "x\n")
            _write_text(root / "sub" / "__pycache__" / "mod.pyc", "x\n")
            _write_text(root / "sub" / "file.tmp", "x\n")
            autosave = root / "sub" / (chr(35) + "init.el" + chr(35))
            _write_text(autosave, "x\n")
            _write_text(root / "nested" / ".git", "gitdir: ../.git/modules/nested\n")
            _write_text(root / "nested" / "keep.tmp", "x\n")
            outside = Path(tmp) / "outside_secret"
            _write_text(outside, "keep\n")
            if os.name != "nt":
                os.symlink(outside, root / "build")

            with _chdir(root), redirect_stdout(io.StringIO()):
                rc = cli.main(["clean", "--glob", "*.tmp", "--emacs"])
            self.assertEqual(rc, 0)
            self.assertTrue((root / "bin" / "keep.sh").is_file())
            self.assertFalse((root / ".tmp").exists())
            self.assertFalse((root / "sub" / "__pycache__").exists())
            self.assertFalse((root / "sub" / "file.tmp").exists())
            self.assertFalse(autosave.exists())
            self.assertTrue((root / "nested" / "keep.tmp").is_file())
            if os.name != "nt":
                self.assertFalse((root / "build").is_symlink())
            self.assertTrue(outside.is_file())

            with _chdir(root), redirect_stdout(io.StringIO()):
                rc = cli.main(["clean", "--dir", "bin"])
            self.assertEqual(rc, 0)
            self.assertFalse((root / "bin").exists())

    def test_doctest_pass_empty_and_fail(self) -> None:
        """Pass on empty trees, pass on valid doctests, and fail on broken doctests."""
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            _write_text(root / "plain.py", '"""No examples."""\nX = 1\n')
            with _chdir(root), redirect_stdout(io.StringIO()):
                self.assertEqual(cli.main(["doctest"]), 0)

            _write_text(
                root / "good.py",
                'def inc(n: int) -> int:\n    """Add one.\n\n    >>> inc(2)\n    3\n    """\n    return n + 1\n',
            )
            with _chdir(root), redirect_stdout(io.StringIO()):
                self.assertEqual(cli.main(["doctest"]), 0)

            _write_text(
                root / "bad.py",
                'def inc(n: int) -> int:\n    """Broken.\n\n    >>> inc(2)\n    99\n    """\n    return n + 1\n',
            )
            with _chdir(root), mock.patch.object(cli, "run_doctest_file", return_value=1):
                with redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()):
                    self.assertNotEqual(cli.main(["doctest", "bad.py"]), 0)

    def test_check_toml_valid_and_invalid(self) -> None:
        """Validate TOML syntax and fail on malformed files."""
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            _write_text(root / "ok.toml", 'title = "Helix"\n')
            with _chdir(root), redirect_stdout(io.StringIO()):
                self.assertEqual(cli.main(["check-toml"]), 0)

            _write_text(root / "broken.toml", "title = [\n")
            with _chdir(root), redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()):
                self.assertNotEqual(cli.main(["check-toml"]), 0)

    def test_check_pipe_clean_accepts_plain_and_rejects_ansi_or_pua(self) -> None:
        """Reject ANSI CSI escapes and Nerd Font PUA glyphs on stdin."""
        for payload, expected in (
            ("Makefile\nREADME.md\n", 0),
            ("ok " + chr(27) + "[31mred\n", 1),
            ("glyph " + chr(0xE0A0) + "\n", 1),
        ):
            with mock.patch.object(sys, "stdin", io.StringIO(payload)):
                self.assertEqual(cli.main(["check-pipe-clean"]), expected)

    def test_check_bytecode_detects_pycache_and_pyc(self) -> None:
        """Return zero when clean and non-zero when bytecode artifacts exist."""
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            _write_text(root / "mod.py", "X = 1\n")
            with _chdir(root):
                self.assertEqual(cli.main(["check-bytecode"]), 0)
                _write_text(root / "pkg" / "__pycache__" / "mod.pyc", "x\n")
                with redirect_stderr(io.StringIO()):
                    self.assertNotEqual(cli.main(["check-bytecode"]), 0)

    def test_prettier_absent_and_vault_mode_restoration(self) -> None:
        """Skip when absent unless --require, and restore 0600 on Vault after write."""
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            vault = root / "Vault"
            _write_text(vault / "README.md", "# Vault\n")
            os.chmod(vault / "README.md", 0o600)

            with _chdir(root), mock.patch.object(cli, "resolve_prettier_cmd", return_value=None):
                with redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()):
                    self.assertEqual(cli.main(["prettier"]), 0)
                    self.assertEqual(cli.main(["lint"]), 0)
                    self.assertEqual(cli.main(["lint", "--require"]), 1)

            def fake_run(cmd: list[str], cwd: str) -> subprocess.CompletedProcess[str]:
                """Simulate Prettier resetting file mode to 0644 on write."""
                os.chmod(Path(cwd) / "README.md", 0o644)
                return subprocess.CompletedProcess(cmd, 0)

            with _chdir(root):
                with mock.patch.object(cli, "resolve_prettier_cmd", return_value=["prettier"]):
                    with mock.patch.object(cli.subprocess, "run", side_effect=fake_run):
                        with redirect_stdout(io.StringIO()):
                            self.assertEqual(cli.main(["prettier", "Vault"]), 0)
            if os.name != "nt":
                self.assertEqual(stat.S_IMODE((vault / "README.md").stat().st_mode), 0o600)


if __name__ == "__main__":
    unittest.main()
