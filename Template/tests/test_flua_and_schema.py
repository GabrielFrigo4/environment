"""Unit tests for FreeBSD flua policy/auditors and argparse JSON schema export."""

from __future__ import annotations

import argparse
import importlib.util
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPTS_DIR = Path(__file__).resolve().parents[1] / ".scripts"
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

from lib import cli_schema, policy


def _load_script_module(name: str, path: Path):
    """Load a script file directly by path to avoid stdlib/site-packages name collisions."""
    spec = importlib.util.spec_from_file_location(name, path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


audit_monoliths = _load_script_module("_template_audit_monoliths", SCRIPTS_DIR / "audit" / "monoliths.py")
audit_syntax = _load_script_module("_template_audit_syntax", SCRIPTS_DIR / "audit" / "syntax.py")


class FluaPolicyAndAuditTests(unittest.TestCase):
    """Verify FreeBSD flua support across policy, monolith, and syntax checks."""

    def test_policy_accepts_flua_shebang(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            flua_file = Path(tmp) / "probe.lua"
            flua_file.write_text("#!/usr/libexec/flua\nprint('ok')\n", encoding="utf-8")
            old_cwd = os.getcwd()
            try:
                os.chdir(tmp)
                res = policy.audit_static_policy(["probe.lua"], {}, {"probe.lua"})
            finally:
                os.chdir(old_cwd)
            self.assertEqual(res["shebang"], [])

    def test_monoliths_checks_flua_and_ignores_generic_lua(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            flua_ok = root / "ok.lua"
            flua_ok.write_text("#!/usr/libexec/flua\n" + "local x = 1\n" * 10, encoding="utf-8")
            flua_big = root / "_flua" / "big.lua"
            flua_big.parent.mkdir(parents=True)
            flua_big.write_text("local x = 1\n" * 260, encoding="utf-8")
            pandoc_lua = root / "mermaid.lua"
            pandoc_lua.write_text("local x = 1\n" * 300, encoding="utf-8")

            fatal, warn, clean = audit_monoliths.scan_repository(tmp)
            fatal_paths = [path for _, path, _ in fatal]
            clean_paths = [path for _, path in clean]
            self.assertIn(os.path.join("_flua", "big.lua"), fatal_paths)
            self.assertIn("ok.lua", clean_paths)
            self.assertNotIn("mermaid.lua", fatal_paths)
            self.assertEqual(warn, [])

    def test_syntax_checks_flua_shebang(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            good = root / "tool.lua"
            good.write_text("#!/usr/libexec/flua\nlocal x = 1\n", encoding="utf-8")
            rel, issues = audit_syntax.check_flua_script(str(good), tmp, luac_bin=None)
            self.assertEqual(rel, "tool.lua")
            self.assertEqual(issues, [])


class CliSchemaTests(unittest.TestCase):
    """Verify deterministic argparse -> JSON extraction."""

    def test_parser_to_json_extracts_options_and_subcommands(self) -> None:
        parser = argparse.ArgumentParser(prog="demo", description="Demo CLI")
        parser.add_argument("--json", action="store_true", help="Output JSON")
        subs = parser.add_subparsers(dest="command")
        sub = subs.add_parser("check", description="Run checks")
        sub.add_argument("target", help="Target path")

        payload = json.loads(cli_schema.parser_to_json(parser))
        self.assertEqual(payload["prog"], "demo")
        self.assertEqual(payload["options"][0]["flags"], ["--json"])
        self.assertIn("check", payload["subcommands"])
        self.assertEqual(payload["subcommands"]["check"]["positionals"][0]["dest"], "target")


if __name__ == "__main__":
    unittest.main()
