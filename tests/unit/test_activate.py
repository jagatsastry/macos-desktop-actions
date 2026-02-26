"""Unit tests for the activate command."""

from __future__ import annotations

import argparse
import json
import subprocess
from io import StringIO
from unittest.mock import patch

import pytest

pytestmark = pytest.mark.unit


def make_activate_args(app: str = "Calculator",
                       timeout: float = 10.0) -> argparse.Namespace:
    return argparse.Namespace(app=app, timeout=timeout)


def run_activate_capture(args: argparse.Namespace) -> tuple[dict, int]:
    from desktop_actions.commands.activate import run_activate
    captured = StringIO()
    with patch("sys.stdout", captured), pytest.raises(SystemExit) as exc_info:
        run_activate(args)
    return json.loads(captured.getvalue()), exc_info.value.code


class TestActivateHappyPath:

    @patch("desktop_actions.commands.activate._get_frontmost_app", return_value=("Calculator", 12345))
    @patch("desktop_actions.commands.activate.subprocess")
    def test_activate_known_app(self, mock_sub, mock_frontmost):
        mock_sub.run.return_value = subprocess.CompletedProcess(
            args=[], returncode=0, stdout="", stderr=""
        )
        data, code = run_activate_capture(make_activate_args("Calculator"))
        assert data["success"] is True
        assert data["app"] == "Calculator"
        assert data["pid"] == 12345
        assert code == 0

    @patch("desktop_actions.commands.activate._get_frontmost_app", return_value=("Google Chrome", 9999))
    @patch("desktop_actions.commands.activate.subprocess")
    def test_activate_app_with_spaces(self, mock_sub, mock_frontmost):
        mock_sub.run.return_value = subprocess.CompletedProcess(
            args=[], returncode=0, stdout="", stderr=""
        )
        data, code = run_activate_capture(make_activate_args("Google Chrome"))
        assert data["success"] is True
        assert data["app"] == "Google Chrome"

    @patch("desktop_actions.commands.activate._get_frontmost_app", return_value=("Safari", 5555))
    @patch("desktop_actions.commands.activate.subprocess")
    def test_activate_returns_pid(self, mock_sub, mock_frontmost):
        mock_sub.run.return_value = subprocess.CompletedProcess(
            args=[], returncode=0, stdout="", stderr=""
        )
        data, code = run_activate_capture(make_activate_args("Safari"))
        assert "pid" in data
        assert isinstance(data["pid"], int)


class TestActivateErrors:

    @patch("desktop_actions.commands.activate.subprocess")
    def test_activate_app_not_found(self, mock_sub):
        mock_sub.run.return_value = subprocess.CompletedProcess(
            args=[], returncode=1, stdout="", stderr="Unable to find application named \"NonExistent\""
        )
        data, code = run_activate_capture(make_activate_args("NonExistent"))
        assert data["success"] is False
        assert code == 1

    @patch("desktop_actions.commands.activate.subprocess")
    def test_activate_timeout_from_subprocess(self, mock_sub):
        mock_sub.run.side_effect = subprocess.TimeoutExpired(cmd=["open"], timeout=10)
        mock_sub.TimeoutExpired = subprocess.TimeoutExpired
        from desktop_actions.cli import main
        captured = StringIO()
        with patch("sys.stdout", captured), \
             patch("sys.argv", ["da", "activate", "SlowApp"]), \
             pytest.raises(SystemExit):
            main()
        data = json.loads(captured.getvalue())
        assert data["success"] is False

    @patch("desktop_actions.commands.activate._get_frontmost_app", return_value=("Calculator", 123))
    @patch("desktop_actions.commands.activate.subprocess")
    def test_activate_result_is_valid_json(self, mock_sub, mock_front):
        mock_sub.run.return_value = subprocess.CompletedProcess(
            args=[], returncode=0, stdout="", stderr=""
        )
        data, _ = run_activate_capture(make_activate_args("Calculator"))
        json_str = json.dumps(data)
        json.loads(json_str)
