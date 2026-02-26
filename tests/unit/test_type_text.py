"""Unit tests for the type command."""

from __future__ import annotations

import argparse
import json
from io import StringIO
from unittest.mock import patch

import pytest

pytestmark = pytest.mark.unit


def make_type_args(text: str = "hello", interval: float = 0.0,
                   timeout: float = 10.0) -> argparse.Namespace:
    return argparse.Namespace(text=text, interval=interval, timeout=timeout)


def run_type_capture(args: argparse.Namespace) -> tuple[dict, int]:
    """Run type and capture the JSON output."""
    from desktop_actions.commands.type_text import run_type
    captured = StringIO()
    with patch("sys.stdout", captured), pytest.raises(SystemExit) as exc_info:
        run_type(args)
    return json.loads(captured.getvalue()), exc_info.value.code


class TestTypeHappyPath:
    """Test normal type operations."""

    @patch("desktop_actions.commands.type_text.pyperclip")
    @patch("desktop_actions.commands.type_text.pyautogui")
    def test_type_ascii_text(self, mock_pag, mock_clip):
        data, code = run_type_capture(make_type_args("hello world"))
        assert data["success"] is True
        assert data["text"] == "hello world"
        assert data["length"] == 11
        assert code == 0
        mock_pag.write.assert_called_once_with("hello world", interval=0.0)

    @patch("desktop_actions.commands.type_text.pyperclip")
    @patch("desktop_actions.commands.type_text.pyautogui")
    def test_type_single_character(self, mock_pag, mock_clip):
        data, code = run_type_capture(make_type_args("a"))
        assert data["success"] is True
        assert data["length"] == 1

    @patch("desktop_actions.commands.type_text.pyperclip")
    @patch("desktop_actions.commands.type_text.pyautogui")
    def test_type_with_interval(self, mock_pag, mock_clip):
        data, code = run_type_capture(make_type_args("abc", interval=0.05))
        assert data["success"] is True
        mock_pag.write.assert_called_once_with("abc", interval=0.05)

    @patch("desktop_actions.commands.type_text.pyperclip")
    @patch("desktop_actions.commands.type_text.pyautogui")
    def test_type_digits_and_symbols(self, mock_pag, mock_clip):
        data, code = run_type_capture(make_type_args("123!@#"))
        assert data["success"] is True
        assert data["length"] == 6
        # All ASCII, should use pyautogui.write
        mock_pag.write.assert_called_once()


class TestTypeUnicode:
    """Test Unicode handling — must use clipboard fallback."""

    @patch("desktop_actions.commands.type_text.pyperclip")
    @patch("desktop_actions.commands.type_text.pyautogui")
    def test_type_emoji_uses_clipboard(self, mock_pag, mock_clip):
        data, code = run_type_capture(make_type_args("\U0001f600"))
        assert data["success"] is True
        assert data["text"] == "\U0001f600"
        mock_clip.copy.assert_called_once_with("\U0001f600")
        mock_pag.hotkey.assert_called_once_with("command", "v")

    @patch("desktop_actions.commands.type_text.pyperclip")
    @patch("desktop_actions.commands.type_text.pyautogui")
    def test_type_accented_chars_uses_clipboard(self, mock_pag, mock_clip):
        data, code = run_type_capture(make_type_args("caf\u00e9"))
        assert data["success"] is True
        mock_clip.copy.assert_called_once_with("caf\u00e9")

    @patch("desktop_actions.commands.type_text.pyperclip")
    @patch("desktop_actions.commands.type_text.pyautogui")
    def test_type_cjk_characters(self, mock_pag, mock_clip):
        data, code = run_type_capture(make_type_args("\u4f60\u597d\u4e16\u754c"))
        assert data["success"] is True
        assert data["length"] == 4
        mock_clip.copy.assert_called()

    @patch("desktop_actions.commands.type_text.pyperclip")
    @patch("desktop_actions.commands.type_text.pyautogui")
    def test_type_rtl_text(self, mock_pag, mock_clip):
        data, code = run_type_capture(make_type_args("\u0645\u0631\u062d\u0628\u0627"))
        assert data["success"] is True

    @patch("desktop_actions.commands.type_text.pyperclip")
    @patch("desktop_actions.commands.type_text.pyautogui")
    def test_type_zero_width_chars(self, mock_pag, mock_clip):
        text = "a\u200bb\u200cc"
        data, code = run_type_capture(make_type_args(text))
        assert data["success"] is True
        assert data["length"] == 5

    @patch("desktop_actions.commands.type_text.pyperclip")
    @patch("desktop_actions.commands.type_text.pyautogui")
    def test_type_combining_characters(self, mock_pag, mock_clip):
        text = "e\u0301"
        data, code = run_type_capture(make_type_args(text))
        assert data["success"] is True
        assert data["length"] == 2

    @patch("desktop_actions.commands.type_text.pyperclip")
    @patch("desktop_actions.commands.type_text.pyautogui")
    def test_type_mixed_ascii_and_unicode(self, mock_pag, mock_clip):
        """Mixed ASCII+Unicode should use clipboard since it's not pure ASCII."""
        text = "hello \U0001f600 world"
        data, code = run_type_capture(make_type_args(text))
        assert data["success"] is True
        mock_clip.copy.assert_called_once_with(text)


class TestTypeEdgeCases:
    """Test edge cases for type command."""

    @patch("desktop_actions.commands.type_text.pyperclip")
    @patch("desktop_actions.commands.type_text.pyautogui")
    def test_type_empty_string(self, mock_pag, mock_clip):
        data, code = run_type_capture(make_type_args(""))
        assert data["success"] is True
        assert data["length"] == 0

    @patch("desktop_actions.commands.type_text.pyperclip")
    @patch("desktop_actions.commands.type_text.pyautogui")
    def test_type_whitespace_only(self, mock_pag, mock_clip):
        data, code = run_type_capture(make_type_args("   "))
        assert data["success"] is True
        assert data["length"] == 3

    @patch("desktop_actions.commands.type_text.pyperclip")
    @patch("desktop_actions.commands.type_text.pyautogui")
    def test_type_newlines(self, mock_pag, mock_clip):
        data, code = run_type_capture(make_type_args("line1\nline2"))
        assert data["success"] is True
        assert data["length"] == 11

    @patch("desktop_actions.commands.type_text.pyperclip")
    @patch("desktop_actions.commands.type_text.pyautogui")
    def test_type_tabs(self, mock_pag, mock_clip):
        data, code = run_type_capture(make_type_args("col1\tcol2"))
        assert data["success"] is True

    @patch("desktop_actions.commands.type_text.pyperclip")
    @patch("desktop_actions.commands.type_text.pyautogui")
    def test_type_very_long_string(self, mock_pag, mock_clip):
        long_text = "a" * 10_000
        data, code = run_type_capture(make_type_args(long_text))
        assert data["success"] is True
        assert data["length"] == 10_000


class TestTypeErrors:
    """Test error handling in type command."""

    @patch("desktop_actions.commands.type_text.pyperclip")
    @patch("desktop_actions.commands.type_text.pyautogui")
    def test_type_pyautogui_write_fails(self, mock_pag, mock_clip):
        """If pyautogui.write raises, the CLI catches it."""
        mock_pag.write.side_effect = Exception("write failed")
        from desktop_actions.cli import main
        captured = StringIO()
        with patch("sys.stdout", captured), \
             patch("sys.argv", ["da", "type", "test"]), \
             pytest.raises(SystemExit):
            main()
        data = json.loads(captured.getvalue())
        assert data["success"] is False

    @patch("desktop_actions.commands.type_text.pyperclip")
    @patch("desktop_actions.commands.type_text.pyautogui")
    def test_type_output_is_valid_json(self, mock_pag, mock_clip):
        data, _ = run_type_capture(make_type_args("test"))
        json_str = json.dumps(data)
        json.loads(json_str)


class TestIsAscii:
    """Test the _is_ascii helper function."""

    def test_pure_ascii(self):
        from desktop_actions.commands.type_text import _is_ascii
        assert _is_ascii("hello world 123!@#") is True

    def test_empty_string_is_ascii(self):
        from desktop_actions.commands.type_text import _is_ascii
        assert _is_ascii("") is True

    def test_unicode_is_not_ascii(self):
        from desktop_actions.commands.type_text import _is_ascii
        assert _is_ascii("\u00e9") is False

    def test_emoji_is_not_ascii(self):
        from desktop_actions.commands.type_text import _is_ascii
        assert _is_ascii("\U0001f600") is False

    def test_mixed_is_not_ascii(self):
        from desktop_actions.commands.type_text import _is_ascii
        assert _is_ascii("hello \u00e9") is False
