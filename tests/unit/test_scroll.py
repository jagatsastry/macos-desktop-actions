"""Unit tests for the scroll command."""

from __future__ import annotations

import argparse
import json
from io import StringIO
from unittest.mock import patch

import pytest

pytestmark = pytest.mark.unit


def make_scroll_args(
    clicks: int = 5,
    x: int | None = None,
    y: int | None = None,
    horizontal: bool = False,
    timeout: float = 10.0,
) -> argparse.Namespace:
    return argparse.Namespace(
        clicks=clicks, x=x, y=y, horizontal=horizontal, timeout=timeout
    )


def run_scroll_capture(args: argparse.Namespace) -> tuple[dict, int]:
    """Run scroll and capture the JSON output."""
    from desktop_actions.commands.scroll import run_scroll

    captured = StringIO()
    with patch("sys.stdout", captured), pytest.raises(SystemExit) as exc_info:
        run_scroll(args)
    return json.loads(captured.getvalue()), exc_info.value.code


class TestScrollHappyPath:
    """Test normal scroll operations."""

    @patch("desktop_actions.commands.scroll.pyautogui")
    def test_scroll_up(self, mock_pag):
        mock_pag.size.return_value = (1440, 900)
        data, code = run_scroll_capture(make_scroll_args(clicks=5))
        assert data["success"] is True
        assert data["clicks"] == 5
        assert data["direction"] == "up"
        assert data["x"] is None
        assert data["y"] is None
        assert code == 0
        mock_pag.scroll.assert_called_once_with(5, x=None, y=None)

    @patch("desktop_actions.commands.scroll.pyautogui")
    def test_scroll_down(self, mock_pag):
        mock_pag.size.return_value = (1440, 900)
        data, code = run_scroll_capture(make_scroll_args(clicks=-5))
        assert data["success"] is True
        assert data["clicks"] == -5
        assert data["direction"] == "down"
        assert code == 0
        mock_pag.scroll.assert_called_once_with(-5, x=None, y=None)

    @patch("desktop_actions.commands.scroll.pyautogui")
    def test_scroll_zero_clicks(self, mock_pag):
        mock_pag.size.return_value = (1440, 900)
        data, code = run_scroll_capture(make_scroll_args(clicks=0))
        assert data["success"] is True
        assert data["clicks"] == 0
        assert data["direction"] == "none"
        assert code == 0


class TestScrollHorizontal:
    """Test horizontal scroll operations."""

    @patch("desktop_actions.commands.scroll.pyautogui")
    def test_horizontal_scroll_right(self, mock_pag):
        mock_pag.size.return_value = (1440, 900)
        data, code = run_scroll_capture(make_scroll_args(clicks=3, horizontal=True))
        assert data["success"] is True
        assert data["clicks"] == 3
        assert data["direction"] == "right"
        assert code == 0
        mock_pag.hscroll.assert_called_once_with(3, x=None, y=None)

    @patch("desktop_actions.commands.scroll.pyautogui")
    def test_horizontal_scroll_left(self, mock_pag):
        mock_pag.size.return_value = (1440, 900)
        data, code = run_scroll_capture(make_scroll_args(clicks=-10, horizontal=True))
        assert data["success"] is True
        assert data["clicks"] == -10
        assert data["direction"] == "left"
        assert code == 0
        mock_pag.hscroll.assert_called_once_with(-10, x=None, y=None)

    @patch("desktop_actions.commands.scroll.pyautogui")
    def test_horizontal_scroll_zero(self, mock_pag):
        mock_pag.size.return_value = (1440, 900)
        data, code = run_scroll_capture(make_scroll_args(clicks=0, horizontal=True))
        assert data["success"] is True
        assert data["direction"] == "none"
        assert code == 0


class TestScrollWithCoordinates:
    """Test scroll at specific coordinates."""

    @patch("desktop_actions.commands.scroll.pyautogui")
    def test_scroll_with_valid_coordinates(self, mock_pag):
        mock_pag.size.return_value = (1440, 900)
        data, code = run_scroll_capture(make_scroll_args(clicks=5, x=500, y=300))
        assert data["success"] is True
        assert data["x"] == 500
        assert data["y"] == 300
        assert code == 0
        mock_pag.scroll.assert_called_once_with(5, x=500, y=300)

    @patch("desktop_actions.commands.scroll.pyautogui")
    def test_scroll_at_origin(self, mock_pag):
        mock_pag.size.return_value = (1440, 900)
        data, code = run_scroll_capture(make_scroll_args(clicks=3, x=0, y=0))
        assert data["success"] is True
        assert data["x"] == 0
        assert data["y"] == 0
        assert code == 0

    @patch("desktop_actions.commands.scroll.pyautogui")
    def test_scroll_at_max_valid_coord(self, mock_pag):
        mock_pag.size.return_value = (1440, 900)
        data, code = run_scroll_capture(make_scroll_args(clicks=1, x=1439, y=899))
        assert data["success"] is True
        assert code == 0

    @patch("desktop_actions.commands.scroll.pyautogui")
    def test_horizontal_scroll_with_coordinates(self, mock_pag):
        mock_pag.size.return_value = (1440, 900)
        data, code = run_scroll_capture(
            make_scroll_args(clicks=-5, x=500, y=300, horizontal=True)
        )
        assert data["success"] is True
        assert data["x"] == 500
        assert data["y"] == 300
        assert code == 0
        mock_pag.hscroll.assert_called_once_with(-5, x=500, y=300)


class TestScrollBoundaryValidation:
    """Test coordinate boundary validation."""

    @patch("desktop_actions.commands.scroll.pyautogui")
    def test_scroll_x_out_of_bounds(self, mock_pag):
        mock_pag.size.return_value = (1440, 900)
        data, code = run_scroll_capture(make_scroll_args(clicks=5, x=1440, y=300))
        assert data["success"] is False
        assert code == 1

    @patch("desktop_actions.commands.scroll.pyautogui")
    def test_scroll_y_out_of_bounds(self, mock_pag):
        mock_pag.size.return_value = (1440, 900)
        data, code = run_scroll_capture(make_scroll_args(clicks=5, x=500, y=900))
        assert data["success"] is False
        assert code == 1

    @patch("desktop_actions.commands.scroll.pyautogui")
    def test_scroll_negative_x(self, mock_pag):
        mock_pag.size.return_value = (1440, 900)
        data, code = run_scroll_capture(make_scroll_args(clicks=5, x=-1, y=300))
        assert data["success"] is False
        assert code == 1

    @patch("desktop_actions.commands.scroll.pyautogui")
    def test_scroll_negative_y(self, mock_pag):
        mock_pag.size.return_value = (1440, 900)
        data, code = run_scroll_capture(make_scroll_args(clicks=5, x=500, y=-1))
        assert data["success"] is False
        assert code == 1

    @patch("desktop_actions.commands.scroll.pyautogui")
    def test_scroll_huge_coordinates(self, mock_pag):
        mock_pag.size.return_value = (1440, 900)
        data, code = run_scroll_capture(make_scroll_args(clicks=5, x=99999, y=99999))
        assert data["success"] is False
        assert code == 1

    @patch("desktop_actions.commands.scroll.pyautogui")
    def test_scroll_no_validation_without_coords(self, mock_pag):
        """When x/y are not provided, no bounds checking occurs."""
        mock_pag.size.return_value = (1440, 900)
        data, code = run_scroll_capture(make_scroll_args(clicks=5))
        assert data["success"] is True
        assert code == 0
        # size() should NOT have been called since no coords provided
        mock_pag.size.assert_not_called()


class TestScrollErrors:
    """Test error handling in scroll command."""

    @patch("desktop_actions.commands.scroll.pyautogui")
    def test_scroll_pyautogui_exception(self, mock_pag):
        mock_pag.size.return_value = (1440, 900)
        mock_pag.scroll.side_effect = Exception("Accessibility denied")
        from desktop_actions.cli import main

        captured = StringIO()
        with (
            patch("sys.stdout", captured),
            patch("sys.argv", ["da", "scroll", "5"]),
            pytest.raises(SystemExit),
        ):
            main()
        data = json.loads(captured.getvalue())
        assert data["success"] is False

    @patch("desktop_actions.commands.scroll.pyautogui")
    def test_scroll_error_includes_screen_dimensions(self, mock_pag):
        """Error message should include screen dimensions."""
        mock_pag.size.return_value = (2560, 1440)
        data, _ = run_scroll_capture(make_scroll_args(clicks=5, x=3000, y=300))
        assert "2560" in data["error"]
        assert "1440" in data["error"]


class TestScrollJSONContract:
    """Verify the JSON output contract."""

    @patch("desktop_actions.commands.scroll.pyautogui")
    def test_scroll_output_is_valid_json(self, mock_pag):
        mock_pag.size.return_value = (1440, 900)
        data, _ = run_scroll_capture(make_scroll_args(clicks=5))
        json_str = json.dumps(data)
        roundtripped = json.loads(json_str)
        assert roundtripped == data

    @patch("desktop_actions.commands.scroll.pyautogui")
    def test_scroll_success_has_required_fields(self, mock_pag):
        mock_pag.size.return_value = (1440, 900)
        data, _ = run_scroll_capture(make_scroll_args(clicks=5))
        assert "success" in data
        assert "clicks" in data
        assert "direction" in data
        assert "x" in data
        assert "y" in data

    @patch("desktop_actions.commands.scroll.pyautogui")
    def test_scroll_error_has_required_fields(self, mock_pag):
        mock_pag.size.return_value = (1440, 900)
        data, _ = run_scroll_capture(make_scroll_args(clicks=5, x=99999, y=300))
        assert "success" in data
        assert "error" in data
        assert data["success"] is False
