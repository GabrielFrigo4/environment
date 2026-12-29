# ----------------------------------------------------------------
# Test: Unified 3-Tier UI Engine & OS Glyph Parity
# ----------------------------------------------------------------
"""Unit and PTY tests for ``Template/.scripts/_ui.py`` and ``ui.sh``."""

from __future__ import annotations

import errno
import importlib.util
import io
import os
import select
import shutil
import subprocess
import sys
import time
import unittest
from pathlib import Path
from unittest import mock

_TEMPLATE_ROOT = Path(__file__).resolve().parent.parent
_UI_PY_PATH = _TEMPLATE_ROOT / ".scripts" / "_ui.py"
_UI_SH_PATH = _TEMPLATE_ROOT / ".scripts" / "ui.sh"
_SHELL_UI_SH_PATH = _TEMPLATE_ROOT.parent / "Shell" / "core" / "ui.sh"

_SPEC = importlib.util.spec_from_file_location("template_ui", _UI_PY_PATH)
assert _SPEC is not None and _SPEC.loader is not None
_ui = importlib.util.module_from_spec(_SPEC)
sys.modules["template_ui"] = _ui
_SPEC.loader.exec_module(_ui)

_EMOJI_FORBIDDEN = ("✅", "⚠", "❌", "ℹ")


class _FakeTty(io.StringIO):
    """In-memory text stream double exposing a configurable ``isatty()`` flag."""

    def __init__(self, tty: bool) -> None:
        """Initialize the fake stream.

        Args:
            tty: Boolean value returned by ``isatty()``.
        """
        super().__init__()
        self._tty = tty

    def isatty(self) -> bool:
        """Return whether this stub simulates an interactive terminal."""
        return self._tty


class _FakeFrozenDict(dict):
    """Minimal mapping stub simulating Python 3.15 ``builtins.frozendict``."""


def _run_pty(script: str, args: list[str], extra_env: dict[str, str]) -> str:
    """Run ``sh -c script _ *args`` attached to a real pseudo-terminal.

    Args:
        script: POSIX shell snippet executed inside the PTY.
        args: Positional parameters forwarded after ``_``.
        extra_env: Environment overrides merged over ``PATH`` and ``TERM``.

    Returns:
        Decoded UTF-8 output captured from the PTY master descriptor.
    """
    import pty

    master, slave = pty.openpty()
    os.set_blocking(master, False)
    env = {"PATH": os.environ.get("PATH", ""), "TERM": "xterm-256color", **extra_env}
    chunks: list[bytes] = []
    try:
        proc = subprocess.Popen(
            ["sh", "-c", script, "_", *args],
            stdin=slave,
            stdout=slave,
            stderr=slave,
            env=env,
            close_fds=True,
        )
        deadline = time.monotonic() + 10.0
        while True:
            exited = proc.poll() is not None
            remaining = max(0.0, deadline - time.monotonic())
            timeout = 0.05 if exited else min(0.2, remaining)
            ready, _, _ = select.select([master], [], [], timeout)
            if ready:
                try:
                    data = os.read(master, 4096)
                except BlockingIOError:
                    if time.monotonic() < deadline:
                        continue
                    break
                except OSError as exc:
                    if exc.errno in (errno.EIO, errno.EBADF):
                        break
                    raise
                if not data:
                    break
                chunks.append(data)
                continue
            if exited:
                break
            if remaining <= 0.0:
                proc.kill()
                raise TimeoutError("PTY child timed out")
        rc = proc.wait(timeout=5)
        if rc != 0:
            raise subprocess.CalledProcessError(rc, proc.args)
    finally:
        for fd in (slave, master):
            try:
                os.close(fd)
            except OSError:
                pass
    return b"".join(chunks).decode("utf-8", errors="replace")


class TestTemplateUiPython(unittest.TestCase):
    """Verify 3-tier dispatch, immutability, and glyph lookup in ``_ui.py``."""

    def test_sync_header_and_immutable_tables(self) -> None:
        """Confirm ``_ui.py`` declares ``template:sync`` and freezes tables."""
        head = _UI_PY_PATH.read_text(encoding="utf-8").splitlines()[:5]
        self.assertTrue(any("template:sync" in line for line in head))
        with self.assertRaises(TypeError):
            _ui.OS_ICONS["x"] = "y"  # type: ignore[index]
        with self.assertRaises(TypeError):
            _ui.STATUS_GLYPHS["ok"] = "x"  # type: ignore[index]
        for glyph in _ui.STATUS_GLYPHS.values():
            for forbidden in _EMOJI_FORBIDDEN:
                self.assertNotIn(forbidden, glyph)
        with mock.patch.object(_ui, "_FROZENDICT", _FakeFrozenDict):
            frozen = _ui._freeze({"a": "b"})
        self.assertIsInstance(frozen, _FakeFrozenDict)
        self.assertEqual(frozen["a"], "b")

    def test_three_tier_matrix(self) -> None:
        """Confirm ``ui_tier`` and emitters enforce rich, ansi, and plain tiers."""
        base = {"TERM": "xterm-256color"}
        cases = (
            ({}, True, "rich"),
            ({"RAW_TTY": "1"}, True, "ansi"),
            ({"LC_RAW_TTY": "true"}, True, "ansi"),
            ({"UNIVERSAL_RAW_TTY": "yes"}, True, "ansi"),
            ({"FORCE_RAW_TTY": "1"}, True, "ansi"),
            ({"NO_ICONS": "1"}, True, "ansi"),
            ({"TERM": "linux"}, True, "ansi"),
            ({"TERM": "cons25"}, True, "ansi"),
            ({"TERM": "wvt25"}, True, "ansi"),
            ({"TERM": "wsvt25"}, True, "ansi"),
            ({"TERM": "vt100"}, True, "ansi"),
            ({"TERM": "linux", "RAW_TTY": "0"}, True, "rich"),
            ({"RAW_TTY": "1", "LC_RAW_TTY": "false"}, True, "rich"),
            ({"FORCE_RAW_TTY": "1", "RAW_TTY": "0"}, True, "ansi"),
            ({"NO_COLOR": "1"}, True, "plain"),
            ({"CLICOLOR": "0"}, True, "plain"),
            ({"CLICOLOR": ""}, True, "rich"),
            ({"TERM": "dumb"}, True, "plain"),
            ({"TERM": ""}, True, "plain"),
            ({}, False, "plain"),
        )
        for extra, is_tty, expected in cases:
            buf = _FakeTty(is_tty)
            with mock.patch.dict(os.environ, {**base, **extra}, clear=True):
                self.assertEqual(_ui.ui_tier(buf), expected, (extra, is_tty))
                _ui.ok("done", stream=buf)
            out = buf.getvalue()
            if expected == "rich":
                self.assertIn("\x1b[", out, extra)
                self.assertIn(_ui.STATUS_GLYPHS["ok"], out, extra)
                self.assertNotIn("OK", out, extra)
            elif expected == "ansi":
                self.assertIn("\x1b[", out, extra)
                self.assertIn("OK", out, extra)
                self.assertNotIn(_ui.STATUS_GLYPHS["ok"], out, extra)
            else:
                self.assertEqual(out, "  OK done\n", (extra, is_tty))

    def test_all_emitters_and_default_streams(self) -> None:
        """Confirm ``warn`` and ``err`` target stderr while others target stdout."""
        for is_tty, expect_glyph in ((True, True), (False, False)):
            out = _FakeTty(is_tty)
            err = _FakeTty(is_tty)
            with (
                mock.patch.dict(os.environ, {"TERM": "xterm-256color"}, clear=True),
                mock.patch.object(sys, "stdout", out),
                mock.patch.object(sys, "stderr", err),
            ):
                _ui.step("s")
                _ui.sub("u")
                _ui.ok("o")
                _ui.info("i")
                _ui.warn("w")
                _ui.err("e")
                _ui.banner("Title")
            stdout_text = out.getvalue()
            stderr_text = err.getvalue()
            if expect_glyph:
                self.assertIn(_ui.STATUS_GLYPHS["sub"], stdout_text)
                self.assertIn(_ui.STATUS_GLYPHS["ok"], stdout_text)
                self.assertIn(_ui.STATUS_GLYPHS["info"], stdout_text)
                self.assertIn(_ui.STATUS_GLYPHS["warn"], stderr_text)
                self.assertIn(_ui.STATUS_GLYPHS["err"], stderr_text)
                self.assertIn("\x1b[", stdout_text)
            else:
                self.assertIn("==> s\n", stdout_text)
                self.assertIn("  -> u\n", stdout_text)
                self.assertIn("  OK o\n", stdout_text)
                self.assertIn("  INFO i\n", stdout_text)
                self.assertIn("  WARN w\n", stderr_text)
                self.assertIn("  FAIL e\n", stderr_text)
                self.assertNotIn("\x1b[", stdout_text)
                self.assertNotIn("\x1b[", stderr_text)
            for forbidden in _EMOJI_FORBIDDEN:
                self.assertNotIn(forbidden, stdout_text + stderr_text)

    def test_os_icon_lookup_and_raw_tty_omission(self) -> None:
        """Confirm ``os_icon`` returns canonical glyphs and omits them off-rich."""
        rich = _FakeTty(True)
        pipe = _FakeTty(False)
        with mock.patch.dict(os.environ, {"TERM": "xterm-256color"}, clear=True):
            self.assertEqual(_ui.os_icon("debian", stream=rich), "\uf306 ")
            self.assertEqual(_ui.os_icon("Android", stream=rich), "\uf17b ")
            self.assertEqual(_ui.os_icon("netbsd", stream=rich), "\uf024 ")
            self.assertEqual(_ui.os_icon("dragonfly", stream=rich), "\ue28e ")
            self.assertEqual(_ui.os_icon("opensuse-tumbleweed", stream=rich), "\uf314 ")
            self.assertEqual(_ui.os_icon("windows10", stream=rich), "\uf17a ")
            self.assertEqual(_ui.os_icon("windows", stream=rich), "\ue62a ")
            self.assertEqual(_ui.os_icon("mystery", fallback_os="linux", stream=rich), "\uf31a ")
            self.assertEqual(_ui.os_icon("mystery", stream=rich), "\ue8cc ")
            self.assertEqual(_ui.os_icon("debian", stream=rich, trailing_space=False), "\uf306")
            self.assertEqual(f"1:{_ui.os_icon('debian', stream=pipe)}debian", "1:debian")
            self.assertEqual(_ui.os_icon("android", stream=pipe, raw=True), "\uf17b ")
        with mock.patch.dict(os.environ, {"TERM": "linux"}, clear=True):
            self.assertEqual(f"1:{_ui.os_icon('debian', stream=rich)}debian", "1:debian")


class TestTemplateUiShell(unittest.TestCase):
    """Verify ``Template/.scripts/ui.sh`` under PTY and cross-parity with Shell."""

    @unittest.skipUnless(shutil.which("sh"), "sh not installed")
    def test_template_ui_sh_pty_and_pipe(self) -> None:
        """Confirm ``ui.sh`` degrades cleanly across PTY, RAW_TTY, CLICOLOR, and pipe."""
        try:
            import pty
        except ImportError:
            self.skipTest("pty unavailable")
        _ = pty
        snippet = 'set -eu; . "$1"; _ui_ok a; _ui_warn b; _ui_err c; _ui_info d; _ui_sub e'
        rich = _run_pty(snippet, [str(_UI_SH_PATH)], {})
        self.assertIn("\x1b[", rich)
        for key in ("ok", "warn", "err", "info", "sub"):
            self.assertIn(_ui.STATUS_GLYPHS[key], rich)
        for forbidden in _EMOJI_FORBIDDEN:
            self.assertNotIn(forbidden, rich)

        for env_extra in ({"RAW_TTY": "1"}, {"NO_ICONS": "1"}, {"TERM": "linux"}):
            raw = _run_pty(snippet, [str(_UI_SH_PATH)], env_extra)
            self.assertIn("\x1b[", raw, env_extra)
            for token in ("OK", "WARN", "FAIL", "INFO", "->"):
                self.assertIn(token, raw, env_extra)
            for key in ("ok", "warn", "err", "info", "sub"):
                self.assertNotIn(_ui.STATUS_GLYPHS[key], raw, env_extra)

        for env_extra in ({"NO_COLOR": "1"}, {"CLICOLOR": "0"}, {"TERM": "dumb"}):
            plain = _run_pty(snippet, [str(_UI_SH_PATH)], env_extra)
            self.assertNotIn("\x1b[", plain, env_extra)
            self.assertIn("OK a", plain, env_extra)

        override = _run_pty(snippet, [str(_UI_SH_PATH)], {"TERM": "linux", "RAW_TTY": "0"})
        self.assertIn(_ui.STATUS_GLYPHS["ok"], override)

    @unittest.skipUnless(shutil.which("sh"), "sh not installed")
    def test_shell_os_icon_parity(self) -> None:
        """Confirm every key in ``_ui.OS_ICONS`` matches ``Shell/core/ui.sh``."""
        if not _SHELL_UI_SH_PATH.is_file():
            self.skipTest("standalone Template without sibling Shell repo")
        probes: list[tuple[str, str]] = [(key, "") for key in sorted(_ui.OS_ICONS)]
        probes.extend([
            ("opensuse-tumbleweed", ""),
            ("opensuse-leap", ""),
            ("msys2", ""),
            ("mingw64", ""),
            ("cygwin_nt", ""),
            ("Debian", ""),
            ("FreeBSD", ""),
            ("Android", ""),
            ("mystery", "linux"),
            ("mystery", "freebsd"),
            ("mystery", "netbsd"),
            ("mystery", "dragonfly"),
            ("mystery", "unknown"),
            ("", ""),
        ])
        lines = ['. "$1"']
        for idx, (distro, fb) in enumerate(probes):
            lines.append(f"printf '%d:%s\\n' {idx} \"$(_ui_os_icon --raw '{distro}' '{fb}')\"")
        res = subprocess.run(
            ["sh", "-c", "\n".join(lines), "_", str(_SHELL_UI_SH_PATH)],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            check=True,
        )
        got = res.stdout.splitlines()
        self.assertEqual(len(got), len(probes))
        for idx, (distro, fb) in enumerate(probes):
            expected = _ui.os_icon(distro, fallback_os=fb, raw=True, trailing_space=True)
            self.assertEqual(got[idx], f"{idx}:{expected}", (distro, fb))


if __name__ == "__main__":
    unittest.main()
