# ----------------------------------------------------------------
# Test: Offline Unit & Shim Suite for Shared Hook Engine
# ----------------------------------------------------------------
"""Unit and end-to-end tests for ``Template/.scripts/{lib,hooks}`` and shims."""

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

from hooks import ci_gate, commit_msg  # noqa: E402
from lib import policy, syntax, testing  # noqa: E402


@contextmanager
def _chdir(path: Path):
    """Temporarily change the process working directory to ``path``."""
    prev = Path.cwd()
    os.chdir(path)
    try:
        yield
    finally:
        os.chdir(prev)


def _git(repo: Path, *args: str) -> subprocess.CompletedProcess[str]:
    """Run a Git command inside ``repo`` and capture text output."""
    return subprocess.run(
        ["git", "-C", str(repo), *args],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        env=testing.build_test_env(),
        check=True,
    )


def _init_repo(repo: Path) -> None:
    """Initialize a minimal Git repository with local author identity."""
    repo.mkdir(parents=True, exist_ok=True)
    subprocess.run(["git", "init", "-q", str(repo)], env=testing.build_test_env(), check=True)
    _git(repo, "config", "user.email", "test@example.invalid")
    _git(repo, "config", "user.name", "Hook Tester")


def _install_template_hooks(repo: Path) -> None:
    """Copy Template shims and ``.scripts/{lib,hooks}`` into ``repo``."""
    hooks_dst = repo / ".githooks"
    hooks_dst.mkdir(parents=True, exist_ok=True)
    for name in ("pre-commit", "commit-msg"):
        dst = hooks_dst / name
        shutil.copy2(_TEMPLATE_ROOT / ".githooks" / name, dst)
        os.chmod(dst, 0o755)
    for pkg in ("lib", "hooks"):
        src_pkg = _SCRIPTS_DIR / pkg
        dst_pkg = repo / ".scripts" / pkg
        dst_pkg.mkdir(parents=True, exist_ok=True)
        for item in src_pkg.iterdir():
            if item.is_file() and item.suffix == ".py":
                shutil.copy2(item, dst_pkg / item.name)
                os.chmod(dst_pkg / item.name, 0o644)


def _write_text(path: Path, text: str) -> None:
    """Write UTF-8 text verbatim preserving exact line endings."""
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="") as fp:
        fp.write(text)


class TestCommitMsg(unittest.TestCase):
    """Tests covering Conventional Commit normalization and validation."""

    def test_normalize_commit_subject(self) -> None:
        """Normalize valid types, scopes, whitespace, unknown types, and exemptions."""
        self.assertEqual(commit_msg.normalize_commit_subject("FIX(hooks):  trim"), "fix(hooks): trim")
        self.assertEqual(commit_msg.normalize_commit_subject("FEAT!:  break api"), "feat!: break api")
        self.assertEqual(commit_msg.normalize_commit_subject("FIX(ci/cd)!:  drop v1"), "fix(ci/cd)!: drop v1")
        self.assertEqual(commit_msg.normalize_commit_subject("plain summary"), "chore: plain summary")
        self.assertEqual(commit_msg.normalize_commit_subject("bogus: keep"), "chore: bogus: keep")
        self.assertEqual(commit_msg.normalize_commit_subject("Merge branch 'main'"), "Merge branch 'main'")
        self.assertEqual(commit_msg.normalize_commit_subject("Revert \"feat: x\""), "Revert \"feat: x\"")
        self.assertEqual(commit_msg.normalize_commit_subject("fixup! old"), "fixup! old")
        self.assertEqual(commit_msg.normalize_commit_subject("squash! old"), "squash! old")
        self.assertEqual(commit_msg.normalize_commit_subject("# comment"), "# comment")

    def test_normalize_message_file_crlf_and_comments(self) -> None:
        """Convert CRLF to LF while leaving empty or comment-only files untouched."""
        with tempfile.TemporaryDirectory() as tmp:
            msg = Path(tmp) / "COMMIT_EDITMSG"
            _write_text(msg, "FEAT(core): add gate\r\n\r\nbody line\r\n")
            self.assertTrue(commit_msg.normalize_message_file(str(msg)))
            self.assertEqual(msg.read_bytes(), b"feat(core): add gate\n\nbody line\n")
            self.assertFalse(commit_msg.normalize_message_file(str(msg)))

            _write_text(msg, "# only a comment\n")
            self.assertFalse(commit_msg.normalize_message_file(str(msg)))
            self.assertEqual(msg.read_text(encoding="utf-8"), "# only a comment\n")

            _write_text(msg, "   \n")
            self.assertFalse(commit_msg.normalize_message_file(str(msg)))

    def test_validate_message_rules(self) -> None:
        """Accept valid semantic and special messages while rejecting invalid inputs."""
        self.assertEqual(commit_msg.validate_message("feat(ci): add shared gate\n# ignored\n"), [])
        self.assertEqual(commit_msg.validate_message("feat!: breaking contract change\n"), [])
        self.assertEqual(commit_msg.validate_message("fix(ci/cd): handle shallow clones\n"), [])
        self.assertEqual(commit_msg.validate_message("Merge pull request #1"), [])
        self.assertEqual(commit_msg.validate_message("Revert \"fix: y\""), [])
        self.assertEqual(commit_msg.validate_message("fixup! something"), [])
        self.assertEqual(commit_msg.validate_message("squash! something"), [])
        self.assertTrue(commit_msg.validate_message("# comment only\n"))
        self.assertTrue(commit_msg.validate_message("\nfeat: empty first line\n"))
        self.assertTrue(commit_msg.validate_message("MergeWithoutSpace"))
        self.assertTrue(commit_msg.validate_message("fix: a"))
        self.assertTrue(commit_msg.validate_message("invalid subject without colon"))


class TestPolicy(unittest.TestCase):
    """Tests covering permissions, policy scanning, and staged self-healing."""

    def test_is_entrypoint_and_artifacts(self) -> None:
        """Classify executables, prohibited artifacts, and sensitive Vault paths."""
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            hook = root / ".githooks" / "pre-commit"
            script = root / "bin" / "tool.sh"
            lib_py = root / ".scripts" / "lib" / "mod.py"
            md = root / "README.md"
            makefile = root / "Makefile"
            _write_text(hook, "echo hi\n")
            _write_text(script, "#!/usr/bin/env sh\n")
            _write_text(lib_py, "VALUE = 1\n")
            _write_text(md, "#!/usr/bin/env sh\n")
            _write_text(makefile, "#!/usr/bin/env make\n")
            with _chdir(root):
                self.assertTrue(policy.is_entrypoint(".githooks/pre-commit"))
                self.assertTrue(policy.is_entrypoint("bin/tool.sh"))
                self.assertFalse(policy.is_entrypoint(".scripts/lib/mod.py"))
                self.assertFalse(policy.is_entrypoint("README.md"))
                self.assertFalse(policy.is_entrypoint("Makefile"))

        self.assertTrue(policy.is_prohibited_artifact("a/__pycache__/x.pyc"))
        self.assertTrue(policy.is_prohibited_artifact(".DS_Store"))
        self.assertTrue(policy.is_prohibited_artifact("vault_env_tmp.bat"))
        self.assertFalse(policy.is_prohibited_artifact("node_modules/.DS_Store"))
        self.assertFalse(policy.is_prohibited_artifact(".venv/x.pyc"))
        self.assertFalse(policy.is_prohibited_artifact("venv/x.pyc"))
        self.assertFalse(policy.is_prohibited_artifact("docs/vault_env_notes.md"))
        self.assertFalse(policy.is_prohibited_artifact("my_Thumbs.db"))
        self.assertTrue(policy.is_prohibited_artifact("Thumbs.db"))

        self.assertTrue(policy.is_sensitive_vault_path("ssh/id.key"))
        self.assertTrue(policy.is_sensitive_vault_path("tokens/api.txt"))
        self.assertFalse(policy.is_sensitive_vault_path("ssh/id.pub"))
        self.assertFalse(policy.is_sensitive_vault_path("tokens/README.md"))
        self.assertFalse(policy.is_sensitive_vault_path("vault.key"))
        self.assertFalse(policy.is_sensitive_vault_path("age.key"))

    def test_static_policy_and_exemptions(self) -> None:
        """Report policy violations while honoring canonical exemptions."""
        bad_octal = chr(92) + "033[31m"
        bad_home = "/" + "home/" + "gab" + "riel" + "/secret"
        bad_redir = "echo hi " + ">" + "/dev/null"
        bad_banner = "### --------------------------------\n### bad lowercase (x)\n### --------------------------------\n"
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            _init_repo(root)
            _write_text(root / "bad.sh", f"#!/bin/sh\necho '{bad_octal}'\n{bad_redir}\necho {bad_home}\n{bad_banner}")
            _write_text(root / "bad_env.sh", "#!/usr/bin/envfoo\necho nope\n")
            _write_text(root / "svc.sh", "#!/sbin/openrc-run\ndepend() { :; }\n")
            _write_text(root / ".githooks" / "pre-commit", f"#!/usr/bin/env sh\n{bad_redir}\n")
            _write_text(root / ".scripts" / "audit" / "check.py", f"X = '{bad_octal}'\n")
            _write_text(root / "Template" / ".scripts" / "lib" / "policy.py", f"X = '{bad_octal}'\n")
            _write_text(root / "conflict.txt", "<" * 7 + " HEAD\n")
            _write_text(root / "img.png", "<" * 7 + " HEAD\n")
            _git(root, "add", ".")
            with _chdir(root):
                tracked = policy.ls_files()
                findings = policy.audit_static_policy(tracked)
                self.assertEqual(len(findings["shebang"]), 2)
                self.assertTrue(any("bad_env.sh" in item for item in findings["shebang"]))
                self.assertFalse(any("svc.sh" in item for item in findings["shebang"]))
                self.assertEqual(findings["octal"], ["bad.sh:2"])
                self.assertEqual(findings["redirect"], ["bad.sh:3"])
                self.assertEqual(findings["identity"], ["bad.sh:4"])
                self.assertEqual(len(findings["banner"]), 1)
                self.assertEqual(policy.audit_conflict_markers(tracked), ["conflict.txt:1"])

    def test_heal_staged_files_and_vault_modes(self) -> None:
        """Normalize CRLF, whitespace, modes, and keep Vault files at 0600 after formatting."""
        with tempfile.TemporaryDirectory() as tmp:
            vault = Path(tmp) / "Vault"
            _init_repo(vault)
            _write_text(vault / ".gitattributes", "* text=auto eol=lf\n")
            _write_text(vault / "run.sh", "#!/usr/bin/env sh\necho ok   \r\n")
            _write_text(vault / "notes.md", "line  \r\n")
            _write_text(vault / "cfg.yml", "key: 1\r\n")
            _git(vault, "add", ".")

            def fake_prettier(targets: list[str]) -> int:
                """Simulate Prettier rewriting YAML with default 0644 permissions."""
                for target in targets:
                    if target.endswith(".yml"):
                        _write_text(vault / target, "key: 1\n")
                    os.chmod(vault / target, 0o644)
                return 0

            with _chdir(vault):
                staged = policy.heal_staged_files(is_vault=True, format_fn=fake_prettier)
                self.assertIn("run.sh", staged)
                self.assertEqual((vault / "run.sh").read_bytes(), b"#!/usr/bin/env sh\necho ok\n")
                self.assertEqual((vault / "notes.md").read_bytes(), b"line  \n")
                if os.name != "nt":
                    self.assertEqual(stat.S_IMODE((vault / "run.sh").stat().st_mode), 0o700)
                    self.assertEqual(stat.S_IMODE((vault / "cfg.yml").stat().st_mode), 0o600)
                    self.assertEqual(stat.S_IMODE((vault / "notes.md").stat().st_mode), 0o600)
                mode_errors, crlf_errors, _, _ = policy.audit_modes_and_eol()
                self.assertEqual(mode_errors, [])
                self.assertEqual(crlf_errors, [])


class TestSyntax(unittest.TestCase):
    """Tests covering interpreter discovery and syntax classification."""

    def test_resolve_luac_prefers_highest_version(self) -> None:
        """Select direct luac first, otherwise the highest luacX.Y binary."""
        suffix = ".exe" if os.name == "nt" else ""
        with tempfile.TemporaryDirectory() as tmp:
            bindir = Path(tmp)
            for name in (f"luac5.1{suffix}", f"luac5.4{suffix}", f"luac5.3{suffix}"):
                exe = bindir / name
                _write_text(exe, "#!/usr/bin/env sh\nexit 0\n")
                os.chmod(exe, 0o755)
            with mock.patch.dict(os.environ, {"PATH": str(bindir)}):
                self.assertEqual(Path(syntax.resolve_luac() or "").name.lower(), f"luac5.4{suffix}")
                direct = bindir / f"luac{suffix}"
                _write_text(direct, "#!/usr/bin/env sh\nexit 0\n")
                os.chmod(direct, 0o755)
                self.assertEqual(Path(syntax.resolve_luac() or "").name.lower(), f"luac{suffix}")

    def test_classify_and_run_syntax_checks(self) -> None:
        """Handle missing sh safely and reject broken Python without bytecode."""
        self.assertFalse(syntax.has_hyphen_function_support(None))
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            _write_text(root / "ok.py", "x = 1 + 1\n")
            _write_text(root / "bad.py", "def broken(:\n")
            _write_text(root / "hook.sh", "#!/usr/bin/env sh\necho ok\n")
            _write_text(root / "init.lua", "local x = 1\n")
            with _chdir(root):
                buckets = syntax.classify_targets(["ok.py", "hook.sh", "init.lua"], sh_compat=False)
                self.assertEqual(buckets["py"], ["ok.py"])
                self.assertEqual(buckets["sh"], ["hook.sh"])
                self.assertEqual(buckets["lua"], ["init.lua"])
                self.assertEqual(syntax.run_syntax_checks(["ok.py", "hook.sh"]), 0)
                with redirect_stderr(io.StringIO()):
                    self.assertNotEqual(syntax.run_syntax_checks(["bad.py"]), 0)
                self.assertFalse((root / "__pycache__").exists())


class TestSelectiveTesting(unittest.TestCase):
    """Tests covering selective test matching and AST-gated doctest execution."""

    def test_matching_skips_examples_and_matches_scopes(self) -> None:
        """Exclude example directories and match self, ancestor dir, token, and lib modules."""
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            paths = [
                "agents/skills/demo/examples/python/test_parser.py",
                "common/vm/test_vm.py",
                "common/vm/_vm/cli.py",
                "test/test_archive.py",
                "test/test_desktop.py",
                "library/functions/_archive/pack.py",
                "Template/tests/test_hooks.py",
                "Template/.scripts/lib/policy.py",
                ".scripts/sync-template.py",
                ".scripts/test-sync-template.py",
                ".scripts/gen-completions.py",
            ]
            for rel in paths:
                _write_text(root / rel, "pass\n")
            with _chdir(root):
                cands = testing.find_candidate_tests(paths)
                self.assertNotIn("agents/skills/demo/examples/python/test_parser.py", cands)
                self.assertEqual(
                    testing.find_matching_tests(["common/vm/_vm/cli.py"], cands),
                    ["common/vm/test_vm.py"],
                )
                self.assertEqual(
                    testing.find_matching_tests(["library/functions/_archive/pack.py"], cands),
                    ["test/test_archive.py"],
                )
                self.assertEqual(
                    testing.find_matching_tests(["Template/.scripts/lib/policy.py"], cands),
                    ["Template/tests/test_hooks.py"],
                )
                self.assertEqual(
                    testing.find_matching_tests([".scripts/gen-completions.py"], cands),
                    [],
                )
                self.assertEqual(
                    testing.find_matching_tests([".scripts/sync-template.py"], cands),
                    [".scripts/test-sync-template.py"],
                )
                self.assertEqual(
                    testing.find_matching_tests(["test/test_archive.py"], cands),
                    ["test/test_archive.py"],
                )
                _write_text(root / "Template" / ".scripts" / "_ui.py", "X = 1\n")
                _write_text(root / "Template" / "tests" / "test_ui.py", "pass\n")
                ui_cands = testing.find_candidate_tests([*paths, "Template/tests/test_ui.py"])
                self.assertEqual(
                    testing.find_matching_tests(["Template/.scripts/_ui.py"], ui_cands),
                    ["Template/tests/test_ui.py"],
                )

    def test_doctest_detection_and_real_modules(self) -> None:
        """Detect doctests via AST and verify dogfooded examples in policy and commit_msg."""
        self.assertTrue(testing.has_doctest_examples(str(_SCRIPTS_DIR / "lib" / "policy.py")))
        self.assertTrue(testing.has_doctest_examples(str(_SCRIPTS_DIR / "hooks" / "commit_msg.py")))
        self.assertEqual(testing.run_doctest_file(str(_SCRIPTS_DIR / "lib" / "policy.py")), 0)
        self.assertEqual(testing.run_doctest_file(str(_SCRIPTS_DIR / "hooks" / "commit_msg.py")), 0)

    def test_run_selective_tests_skip_and_fail(self) -> None:
        """Honor SKIP_HOOK_TESTS=1 and propagate failing unittest exit codes."""
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            _write_text(
                root / "pkg" / "test_alpha.py",
                "import unittest\nclass T(unittest.TestCase):\n    def test_fail(self):\n        self.fail('boom')\n",
            )
            _write_text(root / "pkg" / "alpha.py", "def ok():\n    return 1\n")
            with _chdir(root):
                with mock.patch.dict(os.environ, {"SKIP_HOOK_TESTS": "1"}):
                    self.assertEqual(
                        testing.run_selective_tests(["pkg/alpha.py"], ["pkg/alpha.py", "pkg/test_alpha.py"]),
                        0,
                    )
                env_clean = {k: v for k, v in os.environ.items() if k != "SKIP_HOOK_TESTS"}
                real_run = subprocess.run

                def quiet_run(*args, **kwargs):
                    """Forward subprocess.run while silencing expected failure output."""
                    kwargs.setdefault("stdout", subprocess.DEVNULL)
                    kwargs.setdefault("stderr", subprocess.DEVNULL)
                    return real_run(*args, **kwargs)

                with mock.patch.dict(os.environ, env_clean, clear=True):
                    with mock.patch.object(testing.subprocess, "run", side_effect=quiet_run):
                        with redirect_stderr(io.StringIO()):
                            self.assertNotEqual(
                                testing.run_selective_tests(
                                    ["pkg/alpha.py"],
                                    ["pkg/alpha.py", "pkg/test_alpha.py"],
                                ),
                                0,
                            )


    def test_build_test_env_and_selective_tests_strip_git_local_vars(self) -> None:
        """Strip Git repo-local env vars so nested ``git init`` cannot mutate outer repos."""
        dirty = {
            "PATH": os.environ.get("PATH", ""),
            "GIT_AUTHOR_NAME": "Hook Tester",
            "GIT_DIR": "/tmp/outer/.git/modules/sub",
            "GIT_INDEX_FILE": "/tmp/outer/.git/modules/sub/index",
            "GIT_WORK_TREE": "/tmp/outer/sub",
            "GIT_COMMON_DIR": "/tmp/outer/.git/modules/sub",
            "GIT_PREFIX": "",
            "GIT_CONFIG_COUNT": "1",
            "GIT_CONFIG_KEY_0": "core.bare",
            "GIT_CONFIG_VALUE_0": "true",
        }
        cleaned = testing.build_test_env(dirty)
        self.assertEqual(cleaned["PYTHONDONTWRITEBYTECODE"], "1")
        self.assertEqual(cleaned["GIT_AUTHOR_NAME"], "Hook Tester")
        for forbidden in (
            "GIT_DIR",
            "GIT_INDEX_FILE",
            "GIT_WORK_TREE",
            "GIT_COMMON_DIR",
            "GIT_PREFIX",
            "GIT_CONFIG_COUNT",
            "GIT_CONFIG_KEY_0",
            "GIT_CONFIG_VALUE_0",
        ):
            self.assertNotIn(forbidden, cleaned)

        if not shutil.which("git"):
            return
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            outer_git = base / "outer" / ".git" / "modules" / "sub"
            outer_wt = base / "outer" / "sub"
            outer_git.mkdir(parents=True)
            outer_wt.mkdir(parents=True)
            clean = testing.build_test_env()
            subprocess.run(["git", "init", "-q", "--bare", str(outer_git)], env=clean, check=True)
            subprocess.run(
                ["git", "config", "--file", str(outer_git / "config"), "core.bare", "false"],
                env=clean,
                check=True,
            )
            subprocess.run(
                ["git", "config", "--file", str(outer_git / "config"), "core.worktree", str(outer_wt)],
                env=clean,
                check=True,
            )
            root = base / "repo"
            _write_text(
                root / "pkg" / "beta.py",
                "def value() -> int:\n    return 1\n",
            )
            _write_text(
                root / "pkg" / "test_beta.py",
                "import os, subprocess, tempfile, unittest\n"
                "from pathlib import Path\n"
                "class T(unittest.TestCase):\n"
                "    def test_isolated(self):\n"
                "        self.assertNotIn('GIT_DIR', os.environ)\n"
                "        with tempfile.TemporaryDirectory() as d:\n"
                "            subprocess.run(['git', '-C', d, 'init', '-q'], check=True)\n"
                "            self.assertTrue((Path(d) / '.git').is_dir())\n",
            )
            hook_env = dict(clean)
            hook_env.pop("SKIP_HOOK_TESTS", None)
            hook_env["GIT_DIR"] = str(outer_git)
            hook_env["GIT_INDEX_FILE"] = str(outer_git / "index")
            hook_env["GIT_PREFIX"] = ""
            with _chdir(root), mock.patch.dict(os.environ, hook_env, clear=True):
                self.assertEqual(
                    testing.run_selective_tests(["pkg/beta.py"], ["pkg/beta.py", "pkg/test_beta.py"]),
                    0,
                )
            bare = subprocess.check_output(
                ["git", "config", "--file", str(outer_git / "config"), "--get", "core.bare"],
                env=clean,
                text=True,
                encoding="utf-8",
                errors="replace",
            ).strip()
            self.assertEqual(bare, "false")


class TestShimsEndToEnd(unittest.TestCase):
    """End-to-end tests invoking the POSIX sh hook shims and ci_gate CLI."""

    def test_pre_commit_shim_skips_windowsapps_and_runs_post_checks(self) -> None:
        """Skip WindowsApps stub, pass clean staged files, and execute post-checks slot."""
        sh_bin = shutil.which("sh")
        if not sh_bin:
            self.skipTest("sh not installed")
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            repo = tmp_path / "Demo"
            _init_repo(repo)
            _install_template_hooks(repo)
            marker = repo / "post.ok"
            hook_path = repo / ".githooks" / "pre-commit"
            hook_text = hook_path.read_text(encoding="utf-8").replace(
                "# template:sync:local:start post-checks\n# template:sync:local:end post-checks",
                "# template:sync:local:start post-checks\nprintf 'ran\\n' > post.ok\n# template:sync:local:end post-checks",
            )
            _write_text(hook_path, hook_text)
            os.chmod(hook_path, 0o755)
            _write_text(repo / ".gitattributes", "* text=auto eol=lf\n")
            _write_text(repo / "hello.sh", "#!/usr/bin/env sh\necho ok\n")
            _git(repo, "add", ".")

            fake_win = tmp_path / "WindowsApps"
            fake_win.mkdir()
            stub = fake_win / "python3"
            _write_text(stub, "#!/usr/bin/env sh\nexit 99\n")
            os.chmod(stub, 0o755)

            env = dict(os.environ)
            env["PATH"] = f"{fake_win}{os.pathsep}{env.get('PATH', '')}"
            res = subprocess.run(
                [sh_bin, str(hook_path)],
                cwd=str(repo),
                env=env,
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
            )
            self.assertEqual(res.returncode, 0, msg=res.stdout + res.stderr)
            self.assertTrue(marker.is_file())
            self.assertIn("Quality gates passed cleanly", res.stdout)

            marker.unlink()
            _git(repo, "commit", "--no-verify", "-q", "-m", "chore: initial import")
            with _chdir(repo), redirect_stdout(io.StringIO()):
                for gate in ("conflicts", "modes", "policy", "syntax"):
                    self.assertEqual(ci_gate.main([gate]), 0)

    def test_commit_msg_shim_from_subdirectory(self) -> None:
        """Resolve relative commit message paths before changing directory to repo root."""
        sh_bin = shutil.which("sh")
        if not sh_bin:
            self.skipTest("sh not installed")
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp) / "Demo"
            _init_repo(repo)
            _install_template_hooks(repo)
            sub = repo / "nested" / "dir"
            sub.mkdir(parents=True)
            msg = sub / "msg.txt"
            _write_text(msg, "FEAT(demo):  works cleanly\n")
            res = subprocess.run(
                [sh_bin, str(repo / ".githooks" / "commit-msg"), "msg.txt"],
                cwd=str(sub),
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
            )
            self.assertEqual(res.returncode, 0, msg=res.stderr)
            self.assertEqual(msg.read_text(encoding="utf-8"), "feat(demo): works cleanly\n")

            empty_res = subprocess.run(
                [sh_bin, str(repo / ".githooks" / "commit-msg")],
                cwd=str(sub),
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
            )
            self.assertEqual(empty_res.returncode, 0)

    def test_pre_commit_shim_fails_closed_when_entrypoint_missing(self) -> None:
        """Exit non-zero when .scripts/hooks/pre_commit.py is absent."""
        sh_bin = shutil.which("sh")
        if not sh_bin:
            self.skipTest("sh not installed")
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp) / "Broken"
            _init_repo(repo)
            hook = repo / ".githooks" / "pre-commit"
            hook.parent.mkdir(parents=True)
            shutil.copy2(_TEMPLATE_ROOT / ".githooks" / "pre-commit", hook)
            os.chmod(hook, 0o755)
            res = subprocess.run(
                [sh_bin, str(hook)],
                cwd=str(repo),
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
            )
            self.assertNotEqual(res.returncode, 0)
            self.assertIn("Missing .scripts/hooks/pre_commit.py", res.stderr)


if __name__ == "__main__":
    unittest.main()
