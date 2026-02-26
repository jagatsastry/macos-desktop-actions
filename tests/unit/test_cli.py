"""Unit tests for cli.py — argument parsing and dispatch."""

from __future__ import annotations

import json
import subprocess
from io import StringIO
from unittest.mock import MagicMock, patch

import pytest

pytestmark = pytest.mark.unit


def run_cli_capture(*args: str) -> tuple[str, str, int]:
    """Run the CLI main() with given args, capturing stdout/stderr and exit code."""
    from desktop_actions.cli import main

    captured_out = StringIO()
    captured_err = StringIO()
    exit_code = 0

    with patch("sys.stdout", captured_out), \
         patch("sys.stderr", captured_err):
        try:
            main(list(args))
        except SystemExit as e:
            exit_code = e.code if e.code is not None else 0

    return captured_out.getvalue(), captured_err.getvalue(), exit_code


class TestCLIHelp:
    """Test --help and basic CLI structure."""

    def test_help_flag(self):
        stdout, stderr, code = run_cli_capture("--help")
        assert code == 0
        combined = stdout + stderr
        assert "usage" in combined.lower() or "da" in combined.lower()

    def test_no_subcommand_shows_error(self):
        """Running with no subcommand should exit 1 with JSON error."""
        stdout, stderr, code = run_cli_capture()
        assert code == 1
        data = json.loads(stdout)
        assert data["success"] is False
        assert "no command" in data["error"].lower()


class TestCLISubcommandDispatch:
    """Test that each subcommand is registered and has --help."""

    @pytest.mark.parametrize("subcommand", [
        "click", "type", "key", "activate", "quit", "state",
        "screenshot", "open-url"
    ])
    def test_subcommand_help(self, subcommand):
        stdout, stderr, code = run_cli_capture(subcommand, "--help")
        assert code == 0


class TestCLIExitCodes:
    """Test that exit codes follow the spec (0 success, 1 failure)."""

    def test_unknown_subcommand_exits_nonzero(self):
        stdout, stderr, code = run_cli_capture("nonexistent")
        assert code != 0

    def test_click_missing_args_exits_nonzero(self):
        """click requires x and y arguments."""
        stdout, stderr, code = run_cli_capture("click")
        assert code != 0


class TestCLIOutputContract:
    """Test that CLI output follows the JSON contract."""

    @patch("desktop_actions.commands.click.pyautogui")
    def test_click_stdout_is_valid_json(self, mock_pag):
        mock_pag.size.return_value = (1440, 900)
        mock_pag.click = MagicMock()
        mock_pag.FAILSAFE = True
        stdout, stderr, code = run_cli_capture("click", "500", "300")
        data = json.loads(stdout)
        assert "success" in data

    @patch("desktop_actions.commands.state.pyautogui")
    @patch("desktop_actions.commands.state.subprocess")
    def test_state_stdout_is_valid_json(self, mock_sub, mock_pag):
        mock_pag.size.return_value = (1440, 900)
        mock_sub.run.return_value = subprocess.CompletedProcess(
            args=[], returncode=0,
            stdout="Finder\ncom.apple.finder\nDesktop\n0\n25\n1440\n875",
            stderr=""
        )
        stdout, stderr, code = run_cli_capture("state")
        data = json.loads(stdout)
        assert data["success"] is True


class TestCLIGlobalOptions:
    """Test global options are accepted."""

    @patch("desktop_actions.commands.state.pyautogui")
    @patch("desktop_actions.commands.state.subprocess")
    def test_timeout_option_is_passed(self, mock_sub, mock_pag):
        mock_pag.size.return_value = (1440, 900)
        mock_sub.run.return_value = subprocess.CompletedProcess(
            args=[], returncode=0,
            stdout="Finder\ncom.apple.finder\nDesktop\n0\n25\n1440\n875",
            stderr=""
        )
        stdout, stderr, code = run_cli_capture("--timeout", "5", "state")
        data = json.loads(stdout)
        assert data["success"] is True

    def test_quiet_option_accepted(self):
        stdout, stderr, code = run_cli_capture("--quiet", "state", "--help")
        assert code == 0

    def test_verbose_option_accepted(self):
        stdout, stderr, code = run_cli_capture("--verbose", "state", "--help")
        assert code == 0


class TestCLIExceptionHandling:
    """Test that unhandled exceptions become JSON errors."""

    @patch("desktop_actions.commands.click.pyautogui")
    def test_unhandled_exception_becomes_json_error(self, mock_pag):
        mock_pag.size.side_effect = RuntimeError("Something unexpected")
        stdout, stderr, code = run_cli_capture("click", "100", "100")
        data = json.loads(stdout)
        assert data["success"] is False
        assert "Something unexpected" in data["error"]
        assert code == 1
