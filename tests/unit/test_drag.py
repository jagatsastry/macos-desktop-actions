"""Unit tests for the drag command."""

from __future__ import annotations

import argparse
import json
from io import StringIO
from unittest.mock import patch

import pytest

pytestmark = pytest.mark.unit


def make_drag_args(
    x1: int = 100,
    y1: int = 200,
    x2: int = 500,
    y2: int = 400,
    duration: float = 0.5,
    button: str = "left",
    timeout: float = 10.0,
) -> argparse.Namespace:
    return argparse.Namespace(
        x1=x1, y1=y1, x2=x2, y2=y2, duration=duration, button=button, timeout=timeout
    )


def run_drag_capture(args: argparse.Namespace) -> tuple[dict, int]:
    """Run drag and capture the JSON output."""
    from desktop_actions.commands.drag import run_drag

    captured = StringIO()
    with patch("sys.stdout", captured), pytest.raises(SystemExit) as exc_info:
        run_drag(args)
    return json.loads(captured.getvalue()), exc_info.value.code


class TestDragHappyPath:
    """Test normal drag operations."""

    @patch("desktop_actions.commands.drag.pyautogui")
    def test_drag_basic(self, mock_pag):
        mock_pag.size.return_value = (1440, 900)
        data, code = run_drag_capture(make_drag_args(100, 200, 500, 400))
        assert data["success"] is True
        assert data["from_x"] == 100
        assert data["from_y"] == 200
        assert data["to_x"] == 500
        assert data["to_y"] == 400
        assert data["duration"] == 0.5
        assert data["button"] == "left"
        assert code == 0
        mock_pag.moveTo.assert_any_call(100, 200)
        mock_pag.mouseDown.assert_called_once_with(button="left")
        mock_pag.moveTo.assert_any_call(500, 400, duration=0.5)
        mock_pag.mouseUp.assert_called_once_with(button="left")

    @patch("desktop_actions.commands.drag.pyautogui")
    def test_drag_at_origin(self, mock_pag):
        mock_pag.size.return_value = (1440, 900)
        data, code = run_drag_capture(make_drag_args(0, 0, 100, 100))
        assert data["success"] is True
        assert data["from_x"] == 0
        assert data["from_y"] == 0
        assert code == 0

    @patch("desktop_actions.commands.drag.pyautogui")
    def test_drag_to_max_valid_coord(self, mock_pag):
        mock_pag.size.return_value = (1440, 900)
        data, code = run_drag_capture(make_drag_args(0, 0, 1439, 899))
        assert data["success"] is True
        assert code == 0

    @patch("desktop_actions.commands.drag.pyautogui")
    def test_drag_same_start_end(self, mock_pag):
        """Drag from a point to the same point — should succeed."""
        mock_pag.size.return_value = (1440, 900)
        data, code = run_drag_capture(make_drag_args(500, 300, 500, 300))
        assert data["success"] is True
        assert data["from_x"] == 500
        assert data["to_x"] == 500
        assert code == 0


class TestDragDuration:
    """Test drag duration parameter."""

    @patch("desktop_actions.commands.drag.pyautogui")
    def test_drag_custom_duration(self, mock_pag):
        mock_pag.size.return_value = (1440, 900)
        data, code = run_drag_capture(make_drag_args(100, 200, 500, 400, duration=1.0))
        assert data["success"] is True
        assert data["duration"] == 1.0
        assert code == 0
        mock_pag.moveTo.assert_any_call(500, 400, duration=1.0)

    @patch("desktop_actions.commands.drag.pyautogui")
    def test_drag_zero_duration(self, mock_pag):
        mock_pag.size.return_value = (1440, 900)
        data, code = run_drag_capture(make_drag_args(100, 200, 500, 400, duration=0.0))
        assert data["success"] is True
        assert data["duration"] == 0.0
        assert code == 0

    @patch("desktop_actions.commands.drag.pyautogui")
    def test_drag_default_duration(self, mock_pag):
        mock_pag.size.return_value = (1440, 900)
        data, _ = run_drag_capture(make_drag_args())
        assert data["duration"] == 0.5


class TestDragButton:
    """Test drag button options."""

    @patch("desktop_actions.commands.drag.pyautogui")
    def test_drag_right_button(self, mock_pag):
        mock_pag.size.return_value = (1440, 900)
        data, code = run_drag_capture(make_drag_args(100, 200, 500, 400, button="right"))
        assert data["success"] is True
        assert data["button"] == "right"
        assert code == 0
        mock_pag.mouseDown.assert_called_once_with(button="right")
        mock_pag.mouseUp.assert_called_once_with(button="right")

    @patch("desktop_actions.commands.drag.pyautogui")
    def test_drag_middle_button(self, mock_pag):
        mock_pag.size.return_value = (1440, 900)
        data, code = run_drag_capture(make_drag_args(100, 200, 500, 400, button="middle"))
        assert data["success"] is True
        assert data["button"] == "middle"
        assert code == 0
        mock_pag.mouseDown.assert_called_once_with(button="middle")
        mock_pag.mouseUp.assert_called_once_with(button="middle")

    @patch("desktop_actions.commands.drag.pyautogui")
    def test_drag_left_button_default(self, mock_pag):
        mock_pag.size.return_value = (1440, 900)
        data, _ = run_drag_capture(make_drag_args())
        assert data["button"] == "left"


class TestDragBoundaryValidation:
    """Test coordinate boundary validation."""

    @patch("desktop_actions.commands.drag.pyautogui")
    def test_drag_start_x_out_of_bounds(self, mock_pag):
        mock_pag.size.return_value = (1440, 900)
        data, code = run_drag_capture(make_drag_args(1440, 200, 500, 400))
        assert data["success"] is False
        assert "Start" in data["error"]
        assert code == 1

    @patch("desktop_actions.commands.drag.pyautogui")
    def test_drag_start_y_out_of_bounds(self, mock_pag):
        mock_pag.size.return_value = (1440, 900)
        data, code = run_drag_capture(make_drag_args(100, 900, 500, 400))
        assert data["success"] is False
        assert "Start" in data["error"]
        assert code == 1

    @patch("desktop_actions.commands.drag.pyautogui")
    def test_drag_end_x_out_of_bounds(self, mock_pag):
        mock_pag.size.return_value = (1440, 900)
        data, code = run_drag_capture(make_drag_args(100, 200, 1440, 400))
        assert data["success"] is False
        assert "End" in data["error"]
        assert code == 1

    @patch("desktop_actions.commands.drag.pyautogui")
    def test_drag_end_y_out_of_bounds(self, mock_pag):
        mock_pag.size.return_value = (1440, 900)
        data, code = run_drag_capture(make_drag_args(100, 200, 500, 900))
        assert data["success"] is False
        assert "End" in data["error"]
        assert code == 1

    @patch("desktop_actions.commands.drag.pyautogui")
    def test_drag_start_negative_x(self, mock_pag):
        mock_pag.size.return_value = (1440, 900)
        data, code = run_drag_capture(make_drag_args(-1, 200, 500, 400))
        assert data["success"] is False
        assert code == 1

    @patch("desktop_actions.commands.drag.pyautogui")
    def test_drag_end_negative_y(self, mock_pag):
        mock_pag.size.return_value = (1440, 900)
        data, code = run_drag_capture(make_drag_args(100, 200, 500, -1))
        assert data["success"] is False
        assert code == 1

    @patch("desktop_actions.commands.drag.pyautogui")
    def test_drag_both_coords_out_of_bounds(self, mock_pag):
        """When both start and end are out of bounds, start is validated first."""
        mock_pag.size.return_value = (1440, 900)
        data, code = run_drag_capture(make_drag_args(99999, 99999, 99999, 99999))
        assert data["success"] is False
        assert "Start" in data["error"]
        assert code == 1


class TestDragErrors:
    """Test error handling in drag command."""

    @patch("desktop_actions.commands.drag.pyautogui")
    def test_drag_pyautogui_exception(self, mock_pag):
        mock_pag.size.return_value = (1440, 900)
        mock_pag.moveTo.side_effect = Exception("Accessibility denied")
        from desktop_actions.cli import main

        captured = StringIO()
        with (
            patch("sys.stdout", captured),
            patch("sys.argv", ["da", "drag", "100", "200", "500", "400"]),
            pytest.raises(SystemExit),
        ):
            main()
        data = json.loads(captured.getvalue())
        assert data["success"] is False

    @patch("desktop_actions.commands.drag.pyautogui")
    def test_drag_error_includes_screen_dimensions(self, mock_pag):
        """Error message should include screen dimensions."""
        mock_pag.size.return_value = (2560, 1440)
        data, _ = run_drag_capture(make_drag_args(100, 200, 3000, 300))
        assert "2560" in data["error"]
        assert "1440" in data["error"]


class TestDragJSONContract:
    """Verify the JSON output contract."""

    @patch("desktop_actions.commands.drag.pyautogui")
    def test_drag_output_is_valid_json(self, mock_pag):
        mock_pag.size.return_value = (1440, 900)
        data, _ = run_drag_capture(make_drag_args())
        json_str = json.dumps(data)
        roundtripped = json.loads(json_str)
        assert roundtripped == data

    @patch("desktop_actions.commands.drag.pyautogui")
    def test_drag_success_has_required_fields(self, mock_pag):
        mock_pag.size.return_value = (1440, 900)
        data, _ = run_drag_capture(make_drag_args())
        for field in ["success", "from_x", "from_y", "to_x", "to_y", "duration", "button"]:
            assert field in data, f"Missing field: {field}"

    @patch("desktop_actions.commands.drag.pyautogui")
    def test_drag_error_has_required_fields(self, mock_pag):
        mock_pag.size.return_value = (1440, 900)
        data, _ = run_drag_capture(make_drag_args(99999, 99999, 500, 400))
        assert "success" in data
        assert "error" in data
        assert data["success"] is False
