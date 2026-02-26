"""Unit tests for the key command."""

from __future__ import annotations

import argparse
import json
from io import StringIO
from unittest.mock import patch

import pytest

pytestmark = pytest.mark.unit


def make_key_args(keys: list[str], timeout: float = 10.0) -> argparse.Namespace:
    return argparse.Namespace(keys=keys, timeout=timeout)


def run_key_capture(args: argparse.Namespace) -> tuple[dict, int]:
    """Run key and capture the JSON output."""
    from desktop_actions.commands.key import run_key
    captured = StringIO()
    with patch("sys.stdout", captured), pytest.raises(SystemExit) as exc_info:
        run_key(args)
    return json.loads(captured.getvalue()), exc_info.value.code


class TestKeyHappyPath:
    """Test normal key operations."""

    @patch("desktop_actions.commands.key.pyautogui")
    def test_single_key_press(self, mock_pag):
        data, code = run_key_capture(make_key_args(["return"]))
        assert data["success"] is True
        assert data["keys"] == ["return"]
        assert code == 0
        mock_pag.press.assert_called_once_with("return")

    @patch("desktop_actions.commands.key.pyautogui")
    def test_modifier_plus_key(self, mock_pag):
        data, code = run_key_capture(make_key_args(["cmd", "c"]))
        assert data["success"] is True
        assert data["keys"] == ["cmd", "c"]
        mock_pag.hotkey.assert_called_once_with("command", "c")

    @patch("desktop_actions.commands.key.pyautogui")
    def test_multiple_modifiers(self, mock_pag):
        data, code = run_key_capture(make_key_args(["cmd", "shift", "s"]))
        assert data["success"] is True
        mock_pag.hotkey.assert_called_once_with("command", "shift", "s")

    @patch("desktop_actions.commands.key.pyautogui")
    def test_escape_key(self, mock_pag):
        data, code = run_key_capture(make_key_args(["escape"]))
        assert data["success"] is True
        mock_pag.press.assert_called_once_with("escape")

    @patch("desktop_actions.commands.key.pyautogui")
    def test_tab_key(self, mock_pag):
        data, code = run_key_capture(make_key_args(["tab"]))
        assert data["success"] is True

    @patch("desktop_actions.commands.key.pyautogui")
    def test_space_key(self, mock_pag):
        data, code = run_key_capture(make_key_args(["space"]))
        assert data["success"] is True

    @patch("desktop_actions.commands.key.pyautogui")
    def test_arrow_keys(self, mock_pag):
        for arrow in ["up", "down", "left", "right"]:
            data, code = run_key_capture(make_key_args([arrow]))
            assert data["success"] is True, f"Failed for key: {arrow}"

    @patch("desktop_actions.commands.key.pyautogui")
    def test_function_keys(self, mock_pag):
        for i in range(1, 13):
            data, code = run_key_capture(make_key_args([f"f{i}"]))
            assert data["success"] is True, f"Failed for key: f{i}"

    @patch("desktop_actions.commands.key.pyautogui")
    def test_repeated_non_modifier_keys(self, mock_pag):
        """Pressing same key multiple times (e.g., 'up up up')."""
        data, code = run_key_capture(make_key_args(["up", "up", "up"]))
        assert data["success"] is True
        # Should call press 3 times
        assert mock_pag.press.call_count == 3


class TestKeyModifierAliases:
    """Test that all modifier aliases are accepted."""

    @patch("desktop_actions.commands.key.pyautogui")
    def test_cmd_maps_to_command(self, mock_pag):
        data, _ = run_key_capture(make_key_args(["cmd", "c"]))
        assert data["success"] is True
        mock_pag.hotkey.assert_called_with("command", "c")

    @patch("desktop_actions.commands.key.pyautogui")
    def test_command_maps_to_command(self, mock_pag):
        data, _ = run_key_capture(make_key_args(["command", "c"]))
        assert data["success"] is True
        mock_pag.hotkey.assert_called_with("command", "c")

    @patch("desktop_actions.commands.key.pyautogui")
    def test_ctrl_maps_to_ctrl(self, mock_pag):
        data, _ = run_key_capture(make_key_args(["ctrl", "c"]))
        assert data["success"] is True
        mock_pag.hotkey.assert_called_with("ctrl", "c")

    @patch("desktop_actions.commands.key.pyautogui")
    def test_control_maps_to_ctrl(self, mock_pag):
        data, _ = run_key_capture(make_key_args(["control", "c"]))
        assert data["success"] is True
        mock_pag.hotkey.assert_called_with("ctrl", "c")

    @patch("desktop_actions.commands.key.pyautogui")
    def test_alt_maps_to_option(self, mock_pag):
        data, _ = run_key_capture(make_key_args(["alt", "tab"]))
        assert data["success"] is True
        mock_pag.hotkey.assert_called_with("option", "tab")

    @patch("desktop_actions.commands.key.pyautogui")
    def test_option_maps_to_option(self, mock_pag):
        data, _ = run_key_capture(make_key_args(["option", "tab"]))
        assert data["success"] is True
        mock_pag.hotkey.assert_called_with("option", "tab")

    @patch("desktop_actions.commands.key.pyautogui")
    def test_enter_maps_to_return(self, mock_pag):
        data, _ = run_key_capture(make_key_args(["enter"]))
        assert data["success"] is True
        mock_pag.press.assert_called_with("return")

    @patch("desktop_actions.commands.key.pyautogui")
    def test_case_insensitive(self, mock_pag):
        """Key names should be case-insensitive."""
        data, _ = run_key_capture(make_key_args(["CMD", "C"]))
        assert data["success"] is True


class TestKeySpecialKeys:
    """Test special key names from the spec."""

    @patch("desktop_actions.commands.key.pyautogui")
    def test_delete_key(self, mock_pag):
        data, _ = run_key_capture(make_key_args(["delete"]))
        assert data["success"] is True

    @patch("desktop_actions.commands.key.pyautogui")
    def test_backspace_key(self, mock_pag):
        data, _ = run_key_capture(make_key_args(["backspace"]))
        assert data["success"] is True

    @patch("desktop_actions.commands.key.pyautogui")
    def test_home_key(self, mock_pag):
        data, _ = run_key_capture(make_key_args(["home"]))
        assert data["success"] is True

    @patch("desktop_actions.commands.key.pyautogui")
    def test_end_key(self, mock_pag):
        data, _ = run_key_capture(make_key_args(["end"]))
        assert data["success"] is True

    @patch("desktop_actions.commands.key.pyautogui")
    def test_pageup_key(self, mock_pag):
        data, _ = run_key_capture(make_key_args(["pageup"]))
        assert data["success"] is True

    @patch("desktop_actions.commands.key.pyautogui")
    def test_pagedown_key(self, mock_pag):
        data, _ = run_key_capture(make_key_args(["pagedown"]))
        assert data["success"] is True


class TestKeyEdgeCases:
    """Test edge cases for key command."""

    @patch("desktop_actions.commands.key.pyautogui")
    def test_only_modifiers_no_key(self, mock_pag):
        """Pressing only modifiers (unusual but should not crash)."""
        data, code = run_key_capture(make_key_args(["cmd"]))
        assert data["success"] is True
        mock_pag.hotkey.assert_called_with("command")

    @patch("desktop_actions.commands.key.pyautogui")
    def test_keys_output_preserves_original_names(self, mock_pag):
        """The 'keys' field in output should contain the original input, not normalized names."""
        data, _ = run_key_capture(make_key_args(["cmd", "c"]))
        assert data["keys"] == ["cmd", "c"]


class TestKeyErrors:
    """Test error handling in key command."""

    @patch("desktop_actions.commands.key.pyautogui")
    def test_key_pyautogui_hotkey_fails(self, mock_pag):
        mock_pag.hotkey.side_effect = Exception("hotkey failed")
        from desktop_actions.cli import main
        captured = StringIO()
        with patch("sys.stdout", captured), \
             patch("sys.argv", ["da", "key", "cmd", "c"]), \
             pytest.raises(SystemExit):
            main()
        data = json.loads(captured.getvalue())
        assert data["success"] is False

    @patch("desktop_actions.commands.key.pyautogui")
    def test_key_pyautogui_press_fails(self, mock_pag):
        mock_pag.press.side_effect = Exception("press failed")
        from desktop_actions.cli import main
        captured = StringIO()
        with patch("sys.stdout", captured), \
             patch("sys.argv", ["da", "key", "escape"]), \
             pytest.raises(SystemExit):
            main()
        data = json.loads(captured.getvalue())
        assert data["success"] is False

    @patch("desktop_actions.commands.key.pyautogui")
    def test_key_output_is_valid_json(self, mock_pag):
        data, _ = run_key_capture(make_key_args(["cmd", "c"]))
        json_str = json.dumps(data)
        json.loads(json_str)
