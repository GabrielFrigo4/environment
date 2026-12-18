#!/usr/bin/env python3
# ----------------------------------------------------------------
# Test: Hybrid Static Template Synchronizer
# ----------------------------------------------------------------

import importlib.util
import os
import tempfile

_SCRIPT = os.path.join(os.path.dirname(__file__), "sync-template.py")
_SPEC = importlib.util.spec_from_file_location("sync_template", _SCRIPT)
sync_mod = importlib.util.module_from_spec(_SPEC)
_SPEC.loader.exec_module(sync_mod)


def run_tests():
    with tempfile.TemporaryDirectory() as tmp:
        tpl_dir = os.path.join(tmp, "Template")
        repo = os.path.join(tmp, "DemoRepo")
        vault = os.path.join(tmp, "Vault")
        os.makedirs(os.path.join(tpl_dir, ".githooks"))
        os.makedirs(os.path.join(tpl_dir, ".github", "workflows"))
        os.makedirs(os.path.join(repo, ".git"))
        os.makedirs(os.path.join(vault, ".git"))

        for fname, body in (
            (".githooks/pre-commit", "#!/usr/bin/env sh\n# template:sync\necho hook_v2\n"),
            (".githooks/commit-msg", "#!/usr/bin/env sh\n# template:sync\necho msg_v2\n"),
            (".github/workflows/ci.yml", "# template:sync\nname: CI_V2\n"),
            (".editorconfig", "# template:sync\nroot = true\n"),
            (".gitattributes", "# template:sync\n* text=auto\n"),
            (".gitignore", "# template:sync\n*.tmp\n"),
            (".prettierrc", "{\"useTabs\": true}\n"),
            ("PRINCIPLES.md", "<!-- template:sync -->\n# Principles V2\n"),
            ("CONTRIBUTING.md", "<!-- template:sync -->\n# Contributing V2\n"),
            ("AGENTS.md", "<!-- template:sync -->\n# Agents V2\n"),
            ("LICENSE", "MIT License\nCopyright (c) Gabriel Frigo\n"),
            ("Makefile", ".POSIX:\n# template:sync\n# template:sync:local:start actions_repos\nACTIONS_REPOS = .\n# template:sync:local:end actions_repos\nactions:\n\t@echo ok\nactions-audit:\n\t@echo audit\n"),
        ):
            p = os.path.join(tpl_dir, fname)
            os.makedirs(os.path.dirname(p), exist_ok=True)
            with open(p, "w", encoding="utf-8", newline="") as fp:
                fp.write(body)

        with open(os.path.join(repo, ".gitattributes"), "w", encoding="utf-8") as fp:
            fp.write(
                "# template:sync\n* text=old\n\n"
                "# template:sync:local:start\n*.secret filter=git-crypt\n# template:sync:local:end\n"
            )
        with open(os.path.join(repo, ".gitignore"), "w", encoding="utf-8") as fp:
            fp.write("# template:sync\n*.old\n\n# template:sync:local\n/Vault/\n")
        with open(os.path.join(repo, "AGENTS.md"), "w", encoding="utf-8") as fp:
            fp.write(
                "<!-- template:sync -->\n# Old Agents\n\n"
                "<!-- template:sync:local:start -->\n## Local Rules\n- Keep this\n<!-- template:sync:local:end -->\n"
            )
        with open(os.path.join(repo, "CONTRIBUTING.md"), "w", encoding="utf-8") as fp:
            fp.write("# Custom Frozen Contributing\n")
        with open(os.path.join(repo, "Makefile"), "w", encoding="utf-8") as fp:
            fp.write(".POSIX:\n# template:sync\n# template:sync:local:start actions_repos\nACTIONS_REPOS = . SubA SubB\n# template:sync:local:end actions_repos\n# template:sync:local:start\ntest:\n\t@echo local\n# template:sync:local:end\n")

        sync_mod.sync_repo(repo, tpl_dir, bootstrap=False, dry_run=True)
        assert "* text=old" in sync_mod.read_text(os.path.join(repo, ".gitattributes"))

        sync_mod.sync_repo(repo, tpl_dir, bootstrap=False, dry_run=False)
        ga = sync_mod.read_text(os.path.join(repo, ".gitattributes"))
        assert "* text=auto" in ga and "*.secret filter=git-crypt" in ga
        gi = sync_mod.read_text(os.path.join(repo, ".gitignore"))
        assert "*.tmp" in gi and "# template:sync:local\n/Vault/\n" in gi
        ag = sync_mod.read_text(os.path.join(repo, "AGENTS.md"))
        assert "# Agents V2" in ag and "## Local Rules\n- Keep this" in ag
        assert sync_mod.read_text(os.path.join(repo, "CONTRIBUTING.md")) == "# Custom Frozen Contributing\n"
        mk = sync_mod.read_text(os.path.join(repo, "Makefile"))
        assert "actions:" in mk and "actions-audit:" in mk and "ACTIONS_REPOS = . SubA SubB" in mk and "echo local" in mk

        sync_mod.sync_repo(repo, tpl_dir, bootstrap=False, dry_run=False)
        assert sync_mod.read_text(os.path.join(repo, ".gitattributes")) == ga
        assert sync_mod.read_text(os.path.join(repo, ".gitignore")) == gi
        assert sync_mod.read_text(os.path.join(repo, "AGENTS.md")) == ag

        sync_mod.sync_repo(vault, tpl_dir, bootstrap=False, dry_run=False)
        assert (os.stat(os.path.join(vault, ".githooks", "pre-commit")).st_mode & 0o777) == 0o700
        assert (os.stat(os.path.join(vault, "AGENTS.md")).st_mode & 0o777) == 0o600
        assert (os.stat(os.path.join(repo, "AGENTS.md")).st_mode & 0o777) == 0o644
        assert (os.stat(os.path.join(repo, ".githooks", "pre-commit")).st_mode & 0o777) == 0o755
        compat_tpl = os.path.join(tpl_dir, ".scripts", "_compat.py")
        os.makedirs(os.path.dirname(compat_tpl), exist_ok=True)
        compat_v2 = "# template:sync\nMIN_PYTHON = (3, 11)\n"
        with open(compat_tpl, "w", encoding="utf-8", newline="") as fp:
            fp.write(compat_v2)
        sync_mod.sync_repo(repo, tpl_dir, bootstrap=True, dry_run=False)
        assert not os.path.exists(os.path.join(repo, "library", "_compat.py"))
        assert not os.path.exists(os.path.join(repo, "common", "vm", "_compat.py"))
        sync_mod.sync_repo(vault, tpl_dir, bootstrap=True, dry_run=False)
        assert not os.path.exists(os.path.join(vault, "library", "_compat.py"))
        shell_repo = os.path.join(tmp, "ShellLike")
        os.makedirs(os.path.join(shell_repo, ".git"))
        os.makedirs(os.path.join(shell_repo, "library"))
        sh_compat = os.path.join(shell_repo, "library", "_compat.py")
        with open(sh_compat, "w", encoding="utf-8", newline="") as fp:
            fp.write("# template:sync\nMIN_PYTHON = (3, 9)\n")
        sync_mod.sync_repo(shell_repo, tpl_dir, bootstrap=False, dry_run=True)
        assert "3, 9" in sync_mod.read_text(sh_compat)
        sync_mod.sync_repo(shell_repo, tpl_dir, bootstrap=False, dry_run=False)
        assert sync_mod.read_text(sh_compat) == compat_v2
        assert (os.stat(sh_compat).st_mode & 0o777) == 0o644
        setup_repo = os.path.join(tmp, "SetupLike")
        os.makedirs(os.path.join(setup_repo, ".git"))
        os.makedirs(os.path.join(setup_repo, "common", "vm"))
        vm_compat = os.path.join(setup_repo, "common", "vm", "_compat.py")
        with open(vm_compat, "w", encoding="utf-8", newline="") as fp:
            fp.write("# template:sync\nMIN_PYTHON = (3, 10)\n")
        sync_mod.sync_repo(setup_repo, tpl_dir, bootstrap=False, dry_run=False)
        assert sync_mod.read_text(vm_compat) == compat_v2
        assert (os.stat(vm_compat).st_mode & 0o777) == 0o644
        frozen_repo = os.path.join(tmp, "FrozenLike")
        os.makedirs(os.path.join(frozen_repo, ".git"))
        os.makedirs(os.path.join(frozen_repo, "library"))
        fr_compat = os.path.join(frozen_repo, "library", "_compat.py")
        with open(fr_compat, "w", encoding="utf-8", newline="") as fp:
            fp.write("CUSTOM = True\n")
        sync_mod.sync_repo(frozen_repo, tpl_dir, bootstrap=True, dry_run=False)
        assert sync_mod.read_text(fr_compat) == "CUSTOM = True\n"
        os.makedirs(os.path.join(vault, "library"))
        v_compat = os.path.join(vault, "library", "_compat.py")
        with open(v_compat, "w", encoding="utf-8", newline="") as fp:
            fp.write("# template:sync\nMIN_PYTHON = (3, 10)\n")
        sync_mod.sync_repo(vault, tpl_dir, bootstrap=False, dry_run=False)
        assert sync_mod.read_text(v_compat) == compat_v2
        assert (os.stat(v_compat).st_mode & 0o777) == 0o600

        for pkg, fname, body in (
            ("lib", "__init__.py", "# template:sync\nMIN_PYTHON = (3, 11)\n"),
            ("lib", "policy.py", "# template:sync\nPOLICY_V = 2\n"),
            ("hooks", "__init__.py", "# template:sync\n"),
            ("hooks", "pre_commit.py", "# template:sync\nHOOK_V = 2\n"),
        ):
            p = os.path.join(tpl_dir, ".scripts", pkg, fname)
            os.makedirs(os.path.dirname(p), exist_ok=True)
            with open(p, "w", encoding="utf-8", newline="") as fp:
                fp.write(body)
        os.makedirs(os.path.join(tpl_dir, ".scripts", "lib", "__pycache__"), exist_ok=True)
        with open(os.path.join(tpl_dir, ".scripts", "lib", "stale.pyc"), "wb") as fp:
            fp.write(b"pyc")
        sync_mod.write_text(
            os.path.join(tpl_dir, ".githooks", "pre-commit"),
            "#!/usr/bin/env sh\n# template:sync\necho shim_v3\n# template:sync:local:start post-checks\n# template:sync:local:end post-checks\nexit 0\n",
        )
        sync_mod.write_text(
            os.path.join(shell_repo, ".githooks", "pre-commit"),
            "#!/usr/bin/env sh\n# template:sync\necho shim_old\n# template:sync:local:start post-checks\necho gen_completions\n# template:sync:local:end post-checks\nexit 0\n",
        )
        sync_mod.sync_repo(shell_repo, tpl_dir, bootstrap=False, dry_run=True)
        assert not os.path.exists(os.path.join(shell_repo, ".scripts", "lib", "policy.py"))
        sync_mod.sync_repo(shell_repo, tpl_dir, bootstrap=False, dry_run=False)
        pc = sync_mod.read_text(os.path.join(shell_repo, ".githooks", "pre-commit"))
        assert "shim_v3" in pc and "gen_completions" in pc
        assert pc.index("gen_completions") < pc.index("exit 0")
        assert (os.stat(os.path.join(shell_repo, ".scripts", "lib", "policy.py")).st_mode & 0o777) == 0o644
        assert (os.stat(os.path.join(shell_repo, ".scripts", "hooks", "pre_commit.py")).st_mode & 0o777) == 0o644
        assert not os.path.exists(os.path.join(shell_repo, ".scripts", "lib", "stale.pyc"))
        sync_mod.sync_repo(shell_repo, tpl_dir, bootstrap=False, dry_run=False)
        assert sync_mod.read_text(os.path.join(shell_repo, ".githooks", "pre-commit")) == pc
        sync_mod.sync_repo(vault, tpl_dir, bootstrap=False, dry_run=False)
        assert (os.stat(os.path.join(vault, ".scripts", "lib", "policy.py")).st_mode & 0o777) == 0o600
        assert (os.stat(os.path.join(vault, ".scripts", "hooks", "pre_commit.py")).st_mode & 0o777) == 0o600
        assert (os.stat(os.path.join(vault, ".githooks", "pre-commit")).st_mode & 0o777) == 0o700


        for fname, body in (
            ("__init__.py", "# template:sync\n"),
            ("__main__.py", "# template:sync\n"),
            ("cli.py", "# template:sync\nTASK_V = 1\n"),
        ):
            sync_mod.write_text(os.path.join(tpl_dir, ".scripts", "tasks", fname), body)
        sync_mod.write_text(os.path.join(tpl_dir, ".prettierignore"), "# template:sync\n.git/\ndist/\n")
        sync_mod.write_text(
            os.path.join(vault, ".prettierignore"),
            "# template:sync\n.git/\n\n# template:sync:local:start\ntokens/*\n# template:sync:local:end\n",
        )
        sync_mod.write_text(
            os.path.join(vault, "Makefile"),
            ".POSIX:\n# template:sync\n# template:sync:local:start actions_repos\nACTIONS_REPOS = .\n# template:sync:local:end actions_repos\n",
        )
        os.chmod(os.path.join(vault, "Makefile"), 0o644)
        sync_mod.sync_repo(shell_repo, tpl_dir, bootstrap=False, dry_run=False)
        assert (os.stat(os.path.join(shell_repo, ".scripts", "tasks", "cli.py")).st_mode & 0o777) == 0o644
        assert (os.stat(os.path.join(shell_repo, ".prettierignore")).st_mode & 0o777) == 0o644
        assert "dist/" in sync_mod.read_text(os.path.join(shell_repo, ".prettierignore"))
        sync_mod.sync_repo(vault, tpl_dir, bootstrap=False, dry_run=False)
        v_pi = sync_mod.read_text(os.path.join(vault, ".prettierignore"))
        assert "dist/" in v_pi and "tokens/*" in v_pi
        assert (os.stat(os.path.join(vault, ".prettierignore")).st_mode & 0o777) == 0o600
        assert (os.stat(os.path.join(vault, ".scripts", "tasks", "cli.py")).st_mode & 0o777) == 0o600
        assert (os.stat(os.path.join(vault, "Makefile")).st_mode & 0o777) == 0o600
        sync_mod.sync_repo(vault, tpl_dir, bootstrap=False, dry_run=False)
        assert sync_mod.read_text(os.path.join(vault, ".prettierignore")) == v_pi

    print("OK: test-sync-template.py")


if __name__ == "__main__":
    run_tests()
