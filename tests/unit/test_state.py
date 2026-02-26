"""Unit tests for the state command."""

from __future__ import annotations

import argparse
import json
import subprocess
from io import StringIO
from unittest.mock import patch

import pytest

pytestmark = pytest.mark.unit


def make_state_args(timeout: float = 10.0) -> argparse.Namespace:
    return argparse.Namespace(timeout=timeout)


def run_state_capture(args: argparse.Namespace) -> tuple[dict, int]:
    from desktop_actions.commands.state import run_state
    captured = StringIO()
    with patch("sys.stdout", captured), pytest.raises(SystemExit) as exc_info:
        run_state(args)
    return json.loads(captured.getvalue()), exc_info.value.code


class TestStateHappyPath:

    @patch("desktop_actions.commands.state.pyautogui")
    @patch("desktop_actions.commands.state.subprocess")
    def test_state_returns_all_fields(self, mock_sub, mock_pag):
        mock_pag.size.return_value = (1440, 900)
        mock_sub.run.return_value = subprocess.CompletedProcess(
            args=[], returncode=0,
            stdout="Safari\ncom.apple.Safari\nGoogle - Safari\n0\n25\n1440\n875",
            stderr=""
        )
        data, code = run_state_capture(make_state_args())
        assert data["success"] is True
        assert code == 0
        for field in ["app_name", "app_bundle", "window_title",
                      "window_x", "window_y", "window_w", "window_h",
                      "screen_w", "screen_h"]:
            assert field in data, f"Missing field: {field}"

    @patch("desktop_actions.commands.state.pyautogui")
    @patch("desktop_actions.commands.state.subprocess")
    def test_state_screen_dimensions(self, mock_sub, mock_pag):
        mock_pag.size.return_value = (2560, 1440)
        mock_sub.run.return_value = subprocess.CompletedProcess(
            args=[], returncode=0,
            stdout="Finder\ncom.apple.finder\nDesktop\n0\n25\n2560\n1415",
            stderr=""
        )
        data, _ = run_state_capture(make_state_args())
        assert data["screen_w"] == 2560
        assert data["screen_h"] == 1440

    @patch("desktop_actions.commands.state.pyautogui")
    @patch("desktop_actions.commands.state.subprocess")
    def test_state_values_are_correct_types(self, mock_sub, mock_pag):
        mock_pag.size.return_value = (1440, 900)
        mock_sub.run.return_value = subprocess.CompletedProcess(
            args=[], returncode=0,
            stdout="Safari\ncom.apple.Safari\nGoogle\n0\n25\n1440\n875",
            stderr=""
        )
        data, _ = run_state_capture(make_state_args())
        assert isinstance(data["app_name"], str)
        assert isinstance(data["app_bundle"], str)
        assert isinstance(data["window_title"], str)
        for field in ["window_x", "window_y", "window_w", "window_h",
                      "screen_w", "screen_h"]:
            assert isinstance(data[field], int), f"{field} should be int, got {type(data[field])}"

    @patch("desktop_actions.commands.state.pyautogui")
    @patch("desktop_actions.commands.state.subprocess")
    def test_state_parses_app_name(self, mock_sub, mock_pag):
        mock_pag.size.return_value = (1440, 900)
        mock_sub.run.return_value = subprocess.CompletedProcess(
            args=[], returncode=0,
            stdout="Safari\ncom.apple.Safari\nGoogle - Safari\n0\n25\n1440\n875",
            stderr=""
        )
        data, _ = run_state_capture(make_state_args())
        assert data["app_name"] == "Safari"
        assert data["app_bundle"] == "com.apple.Safari"
        assert data["window_title"] == "Google - Safari"


class TestStateNoWindows:

    @patch("desktop_actions.commands.state.pyautogui")
    @patch("desktop_actions.commands.state.subprocess")
    def test_state_osascript_fails_returns_empty(self, mock_sub, mock_pag):
        """When osascript fails, should return minimal state with zeros."""
        mock_pag.size.return_value = (1440, 900)
        mock_sub.run.return_value = subprocess.CompletedProcess(
            args=[], returncode=1, stdout="", stderr="Can't get window 1"
        )
        data, code = run_state_capture(make_state_args())
        assert data["success"] is True
        assert code == 0
        assert data["app_name"] == ""
        assert data["window_x"] == 0
        assert data["screen_w"] == 1440

    @patch("desktop_actions.commands.state.pyautogui")
    @patch("desktop_actions.commands.state.subprocess")
    def test_state_partial_output(self, mock_sub, mock_pag):
        """If osascript returns fewer than 7 lines, should handle gracefully."""
        mock_pag.size.return_value = (1440, 900)
        mock_sub.run.return_value = subprocess.CompletedProcess(
            args=[], returncode=0,
            stdout="Safari\ncom.apple.Safari",
            stderr=""
        )
        data, code = run_state_capture(make_state_args())
        assert data["success"] is True
        assert data["app_name"] == "Safari"
        assert data["window_x"] == 0  # should be zero from padding


class TestStateErrors:

    @patch("desktop_actions.commands.state.pyautogui")
    @patch("desktop_actions.commands.state.subprocess")
    def test_state_exception(self, mock_sub, mock_pag):
        mock_sub.run.side_effect = Exception("osascript not found")
        from desktop_actions.cli import main
        captured = StringIO()
        with patch("sys.stdout", captured), \
             patch("sys.argv", ["da", "state"]), \
             pytest.raises(SystemExit):
            main()
        data = json.loads(captured.getvalue())
        assert data["success"] is False

    @patch("desktop_actions.commands.state.pyautogui")
    @patch("desktop_actions.commands.state.subprocess")
    def test_state_result_is_valid_json(self, mock_sub, mock_pag):
        mock_pag.size.return_value = (1440, 900)
        mock_sub.run.return_value = subprocess.CompletedProcess(
            args=[], returncode=0,
            stdout="Finder\ncom.apple.finder\nDesktop\n0\n25\n1440\n875",
            stderr=""
        )
        data, _ = run_state_capture(make_state_args())
        json_str = json.dumps(data)
        json.loads(json_str)


class TestStateSafeInt:
    """Test the safe_int parsing within run_state."""

    @patch("desktop_actions.commands.state.pyautogui")
    @patch("desktop_actions.commands.state.subprocess")
    def test_non_numeric_values_become_zero(self, mock_sub, mock_pag):
        mock_pag.size.return_value = (1440, 900)
        mock_sub.run.return_value = subprocess.CompletedProcess(
            args=[], returncode=0,
            stdout="Finder\ncom.apple.finder\nDesktop\nabc\ndef\nghi\njkl",
            stderr=""
        )
        data, _ = run_state_capture(make_state_args())
        assert data["window_x"] == 0
        assert data["window_y"] == 0
        assert data["window_w"] == 0
        assert data["window_h"] == 0
