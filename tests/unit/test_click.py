"""Unit tests for the click command."""

from __future__ import annotations

import argparse
import json
from io import StringIO
from unittest.mock import patch

import pytest

pytestmark = pytest.mark.unit


def make_click_args(x: int = 500, y: int = 300, double: bool = False,
                    right: bool = False, scale: float = 1.0,
                    timeout: float = 10.0) -> argparse.Namespace:
    return argparse.Namespace(
        x=x, y=y, double=double, right=right, scale=scale, timeout=timeout
    )


def run_click_capture(args: argparse.Namespace) -> dict:
    """Run click and capture the JSON output."""
    from desktop_actions.commands.click import run_click
    captured = StringIO()
    with patch("sys.stdout", captured), pytest.raises(SystemExit) as exc_info:
        run_click(args)
    return json.loads(captured.getvalue()), exc_info.value.code


class TestClickHappyPath:
    """Test normal click operations."""

    @patch("desktop_actions.commands.click.pyautogui")
    def test_click_at_valid_coordinates(self, mock_pag):
        mock_pag.size.return_value = (1440, 900)
        data, code = run_click_capture(make_click_args(500, 300))
        assert data["success"] is True
        assert data["x"] == 500
        assert data["y"] == 300
        assert code == 0
        mock_pag.click.assert_called_once_with(500, 300)

    @patch("desktop_actions.commands.click.pyautogui")
    def test_click_at_origin(self, mock_pag):
        mock_pag.size.return_value = (1440, 900)
        data, code = run_click_capture(make_click_args(0, 0))
        assert data["success"] is True
        assert data["x"] == 0
        assert data["y"] == 0
        assert code == 0

    @patch("desktop_actions.commands.click.pyautogui")
    def test_click_at_max_valid_coord(self, mock_pag):
        mock_pag.size.return_value = (1440, 900)
        data, code = run_click_capture(make_click_args(1439, 899))
        assert data["success"] is True
        assert code == 0

    @patch("desktop_actions.commands.click.pyautogui")
    def test_double_click(self, mock_pag):
        mock_pag.size.return_value = (1440, 900)
        data, code = run_click_capture(make_click_args(500, 300, double=True))
        assert data["success"] is True
        mock_pag.doubleClick.assert_called_once_with(500, 300)

    @patch("desktop_actions.commands.click.pyautogui")
    def test_right_click(self, mock_pag):
        mock_pag.size.return_value = (1440, 900)
        data, code = run_click_capture(make_click_args(500, 300, right=True))
        assert data["success"] is True
        mock_pag.rightClick.assert_called_once_with(500, 300)

    @patch("desktop_actions.commands.click.pyautogui")
    def test_click_with_scale_factor(self, mock_pag):
        mock_pag.size.return_value = (1440, 900)
        data, code = run_click_capture(make_click_args(500, 300, scale=2.0))
        assert data["success"] is True
        # 500*2 = 1000, 300*2 = 600 — still in bounds
        assert data["x"] == 1000
        assert data["y"] == 600


class TestClickBoundaryValues:
    """Test boundary and edge cases for coordinates."""

    @patch("desktop_actions.commands.click.pyautogui")
    def test_click_negative_x(self, mock_pag):
        mock_pag.size.return_value = (1440, 900)
        data, code = run_click_capture(make_click_args(-1, 300))
        assert data["success"] is False
        assert code == 1

    @patch("desktop_actions.commands.click.pyautogui")
    def test_click_negative_y(self, mock_pag):
        mock_pag.size.return_value = (1440, 900)
        data, code = run_click_capture(make_click_args(500, -1))
        assert data["success"] is False
        assert code == 1

    @patch("desktop_actions.commands.click.pyautogui")
    def test_click_x_at_screen_width(self, mock_pag):
        """x == screen_w should be out of bounds (0-indexed)."""
        mock_pag.size.return_value = (1440, 900)
        data, code = run_click_capture(make_click_args(1440, 300))
        assert data["success"] is False
        assert "1440" in data["error"]

    @patch("desktop_actions.commands.click.pyautogui")
    def test_click_y_at_screen_height(self, mock_pag):
        mock_pag.size.return_value = (1440, 900)
        data, code = run_click_capture(make_click_args(500, 900))
        assert data["success"] is False

    @patch("desktop_actions.commands.click.pyautogui")
    def test_click_huge_coordinates(self, mock_pag):
        mock_pag.size.return_value = (1440, 900)
        data, code = run_click_capture(make_click_args(99999, 99999))
        assert data["success"] is False

    @patch("desktop_actions.commands.click.pyautogui")
    def test_click_scale_puts_coords_out_of_bounds(self, mock_pag):
        """Scale factor can push coordinates beyond screen bounds."""
        mock_pag.size.return_value = (1440, 900)
        data, code = run_click_capture(make_click_args(800, 500, scale=2.0))
        # 800*2=1600 > 1440 — should fail
        assert data["success"] is False


class TestClickErrors:
    """Test error handling in click command."""

    @patch("desktop_actions.commands.click.pyautogui")
    def test_click_pyautogui_exception(self, mock_pag):
        mock_pag.size.return_value = (1440, 900)
        mock_pag.click.side_effect = Exception("Accessibility denied")
        # The exception will propagate up since click.py doesn't catch it
        # But cli.py catches it — so test at the CLI level that it becomes an error
        from desktop_actions.cli import main
        captured = StringIO()
        with patch("sys.stdout", captured), \
             patch("sys.argv", ["da", "click", "500", "300"]), \
             pytest.raises(SystemExit):
            main()
        data = json.loads(captured.getvalue())
        assert data["success"] is False

    @patch("desktop_actions.commands.click.pyautogui")
    def test_click_output_is_valid_json(self, mock_pag):
        mock_pag.size.return_value = (1440, 900)
        data, _ = run_click_capture(make_click_args(500, 300))
        json_str = json.dumps(data)
        roundtripped = json.loads(json_str)
        assert roundtripped == data

    @patch("desktop_actions.commands.click.pyautogui")
    def test_click_error_includes_screen_dimensions(self, mock_pag):
        """Error message should include screen dimensions per spec."""
        mock_pag.size.return_value = (2560, 1440)
        data, _ = run_click_capture(make_click_args(3000, 300))
        assert "2560" in data["error"]
        assert "1440" in data["error"]
