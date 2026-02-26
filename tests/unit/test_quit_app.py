"""Unit tests for the quit command."""

from __future__ import annotations

import argparse
import json
import subprocess
from io import StringIO
from unittest.mock import patch

import pytest

pytestmark = pytest.mark.unit


def make_quit_args(app: str = "Safari", force: bool = False,
                   timeout: float = 10.0) -> argparse.Namespace:
    return argparse.Namespace(app=app, force=force, timeout=timeout)


def run_quit_capture(args: argparse.Namespace) -> tuple[dict, int]:
    from desktop_actions.commands.quit_app import run_quit
    captured = StringIO()
    with patch("sys.stdout", captured), pytest.raises(SystemExit) as exc_info:
        run_quit(args)
    return json.loads(captured.getvalue()), exc_info.value.code


class TestQuitHappyPath:

    @patch("desktop_actions.commands.quit_app._is_running", return_value=True)
    @patch("desktop_actions.commands.quit_app.subprocess")
    def test_quit_running_app(self, mock_sub, mock_running):
        mock_sub.run.return_value = subprocess.CompletedProcess(
            args=[], returncode=0, stdout="", stderr=""
        )
        data, code = run_quit_capture(make_quit_args("Safari"))
        assert data["success"] is True
        assert data["app"] == "Safari"
        assert data["was_running"] is True
        assert code == 0

    @patch("desktop_actions.commands.quit_app._is_running", return_value=False)
    @patch("desktop_actions.commands.quit_app.subprocess")
    def test_quit_app_not_running(self, mock_sub, mock_running):
        data, code = run_quit_capture(make_quit_args("Safari"))
        assert data["success"] is True
        assert data["was_running"] is False
        assert code == 0

    @patch("desktop_actions.commands.quit_app._is_running", return_value=True)
    @patch("desktop_actions.commands.quit_app.subprocess")
    def test_quit_app_with_spaces(self, mock_sub, mock_running):
        mock_sub.run.return_value = subprocess.CompletedProcess(
            args=[], returncode=0, stdout="", stderr=""
        )
        data, code = run_quit_capture(make_quit_args("Google Chrome"))
        assert data["success"] is True
        assert data["app"] == "Google Chrome"


class TestQuitForce:

    @patch("desktop_actions.commands.quit_app._is_running", return_value=True)
    @patch("desktop_actions.commands.quit_app.subprocess")
    def test_force_quit_calls_killall(self, mock_sub, mock_running):
        mock_sub.run.return_value = subprocess.CompletedProcess(
            args=[], returncode=0, stdout="", stderr=""
        )
        data, code = run_quit_capture(make_quit_args("Safari", force=True))
        assert data["success"] is True
        assert data["was_running"] is True
        # Verify killall was called
        calls = mock_sub.run.call_args_list
        killall_called = any("killall" in str(c) for c in calls)
        assert killall_called

    @patch("desktop_actions.commands.quit_app._is_running", return_value=True)
    @patch("desktop_actions.commands.quit_app.subprocess")
    def test_force_quit_app_not_running(self, mock_sub, mock_running):
        # Even with --force, if not running should report was_running=False
        mock_running.return_value = False
        data, code = run_quit_capture(make_quit_args("Safari", force=True))
        assert data["success"] is True
        assert data["was_running"] is False


class TestQuitErrors:

    @patch("desktop_actions.commands.quit_app._is_running", return_value=True)
    @patch("desktop_actions.commands.quit_app.subprocess")
    def test_quit_osascript_fails(self, mock_sub, mock_running):
        mock_sub.run.return_value = subprocess.CompletedProcess(
            args=[], returncode=1, stdout="", stderr="osascript error"
        )
        data, code = run_quit_capture(make_quit_args("Safari"))
        assert data["success"] is False
        assert code == 1

    @patch("desktop_actions.commands.quit_app._is_running", return_value=True)
    @patch("desktop_actions.commands.quit_app.subprocess")
    def test_quit_exception(self, mock_sub, mock_running):
        mock_sub.run.side_effect = Exception("osascript not found")
        from desktop_actions.cli import main
        captured = StringIO()
        with patch("sys.stdout", captured), \
             patch("sys.argv", ["da", "quit", "Safari"]), \
             pytest.raises(SystemExit):
            main()
        data = json.loads(captured.getvalue())
        assert data["success"] is False

    @patch("desktop_actions.commands.quit_app._is_running", return_value=True)
    @patch("desktop_actions.commands.quit_app.subprocess")
    def test_quit_result_is_valid_json(self, mock_sub, mock_running):
        mock_sub.run.return_value = subprocess.CompletedProcess(
            args=[], returncode=0, stdout="", stderr=""
        )
        data, _ = run_quit_capture(make_quit_args("Safari"))
        json_str = json.dumps(data)
        json.loads(json_str)
