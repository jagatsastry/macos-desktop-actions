"""End-to-end tests -- real desktop interaction.

These tests ACTUALLY interact with the macOS desktop:
- Launch real apps (Calculator, TextEdit)
- Click real coordinates
- Type real text
- Take real screenshots

Requires accessibility permissions for the terminal app.
"""

from __future__ import annotations

import base64
import json
import subprocess
import time
from pathlib import Path

import pytest

pytestmark = pytest.mark.e2e


def run_da(*args: str, timeout: float = 15.0) -> subprocess.CompletedProcess[str]:
    """Run `uv run da ...` as a subprocess."""
    cmd = ["uv", "run", "da", *args]
    return subprocess.run(
        cmd,
        capture_output=True,
        text=True,
        timeout=timeout,
    )


def parse_output(result: subprocess.CompletedProcess[str]) -> dict:
    """Parse stdout as JSON, with helpful error on failure."""
    stdout = result.stdout.strip()
    assert stdout, (
        f"Empty stdout.\n  stderr: {result.stderr!r}\n  returncode: {result.returncode}"
    )
    try:
        data = json.loads(stdout)
    except json.JSONDecodeError as e:
        raise AssertionError(
            f"stdout not valid JSON:\n  stdout: {stdout!r}\n  stderr: {result.stderr!r}\n  {e}"
        ) from e
    assert isinstance(data, dict)
    return data


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------

@pytest.fixture
def calculator_app():
    """Launch Calculator for testing and quit it after."""
    app_name = "Calculator"
    subprocess.run(["open", "-a", app_name], check=True)
    time.sleep(1.5)
    yield app_name
    subprocess.run(
        ["osascript", "-e", f'tell application "{app_name}" to quit'],
        capture_output=True,
    )
    time.sleep(0.5)
    subprocess.run(["killall", app_name], capture_output=True)


@pytest.fixture
def textedit_app():
    """Launch TextEdit for testing and quit it after."""
    app_name = "TextEdit"
    subprocess.run(["open", "-a", app_name], check=True)
    time.sleep(1.5)
    yield app_name
    subprocess.run(
        ["osascript", "-e", f'tell application "{app_name}" to quit'],
        capture_output=True,
    )
    time.sleep(0.5)
    subprocess.run(["killall", app_name], capture_output=True)


# ---------------------------------------------------------------------------
# State
# ---------------------------------------------------------------------------

class TestE2EState:

    def test_state_returns_valid_json(self):
        result = run_da("state")
        data = parse_output(result)
        assert data["success"] is True

    def test_state_has_all_required_fields(self):
        result = run_da("state")
        data = parse_output(result)
        assert data["success"] is True
        for field in ["app_name", "app_bundle", "window_title",
                      "window_x", "window_y", "window_w", "window_h",
                      "screen_w", "screen_h"]:
            assert field in data, f"Missing field: {field}"

    def test_state_screen_dimensions_positive(self):
        result = run_da("state")
        data = parse_output(result)
        assert data["screen_w"] > 0
        assert data["screen_h"] > 0

    def test_state_exit_code_zero(self):
        result = run_da("state")
        assert result.returncode == 0


# ---------------------------------------------------------------------------
# Screenshot
# ---------------------------------------------------------------------------

class TestE2EScreenshot:

    def test_screenshot_creates_file(self, tmp_path):
        output_path = str(tmp_path / "test.png")
        result = run_da("screenshot", "--output", output_path)
        data = parse_output(result)
        assert data["success"] is True
        assert Path(output_path).exists()

    def test_screenshot_file_is_valid_png(self, tmp_path):
        output_path = str(tmp_path / "test.png")
        run_da("screenshot", "--output", output_path)
        with open(output_path, "rb") as f:
            magic = f.read(8)
        assert magic[:4] == b"\x89PNG"

    def test_screenshot_has_positive_dimensions(self, tmp_path):
        output_path = str(tmp_path / "test.png")
        result = run_da("screenshot", "--output", output_path)
        data = parse_output(result)
        assert data["width"] > 0
        assert data["height"] > 0

    def test_screenshot_base64_mode(self, tmp_path):
        output_path = str(tmp_path / "b64.png")
        result = run_da("screenshot", "--base64", "--output", output_path)
        data = parse_output(result)
        assert data["success"] is True
        assert "base64" in data
        decoded = base64.b64decode(data["base64"])
        assert decoded[:4] == b"\x89PNG"

    def test_screenshot_region(self, tmp_path):
        output_path = str(tmp_path / "region.png")
        result = run_da("screenshot", "--region", "0,0,100,100", "--output", output_path)
        data = parse_output(result)
        assert data["success"] is True
        assert Path(output_path).exists()

    def test_screenshot_scale(self, tmp_path):
        output_path = str(tmp_path / "scaled.png")
        result = run_da("screenshot", "--scale", "0.5", "--output", output_path)
        data = parse_output(result)
        assert data["success"] is True
        # Dimensions should be roughly half of a full screenshot
        full_result = run_da("screenshot", "--output", str(tmp_path / "full.png"))
        full_data = parse_output(full_result)
        # Allow some tolerance for rounding
        assert abs(data["width"] - full_data["width"] // 2) <= 1
        assert abs(data["height"] - full_data["height"] // 2) <= 1

    def test_screenshot_exit_code_zero(self, tmp_path):
        output_path = str(tmp_path / "test.png")
        result = run_da("screenshot", "--output", output_path)
        assert result.returncode == 0


# ---------------------------------------------------------------------------
# Activate and Quit
# ---------------------------------------------------------------------------

class TestE2EActivateAndQuit:

    def test_activate_calculator(self):
        result = run_da("activate", "Calculator")
        data = parse_output(result)
        assert data["success"] is True
        assert data["app"] == "Calculator"
        run_da("quit", "Calculator")
        time.sleep(0.5)

    def test_activate_returns_pid(self):
        result = run_da("activate", "Calculator")
        data = parse_output(result)
        assert data["success"] is True
        assert "pid" in data
        assert isinstance(data["pid"], int)
        run_da("quit", "Calculator")
        time.sleep(0.5)

    def test_quit_running_app(self):
        run_da("activate", "Calculator")
        time.sleep(1)
        result = run_da("quit", "Calculator")
        data = parse_output(result)
        assert data["success"] is True
        assert data["was_running"] is True

    def test_quit_app_not_running(self):
        subprocess.run(["killall", "Calculator"], capture_output=True)
        time.sleep(0.5)
        result = run_da("quit", "Calculator")
        data = parse_output(result)
        assert data["success"] is True
        assert data["was_running"] is False

    def test_activate_nonexistent_app(self):
        result = run_da("activate", "ThisAppDoesNotExist12345")
        data = parse_output(result)
        assert data["success"] is False
        assert result.returncode == 1

    def test_force_quit(self):
        run_da("activate", "Calculator")
        time.sleep(1)
        result = run_da("quit", "Calculator", "--force")
        data = parse_output(result)
        assert data["success"] is True


# ---------------------------------------------------------------------------
# Click
# ---------------------------------------------------------------------------

class TestE2EClick:

    def test_click_at_center_of_screen(self):
        state_result = run_da("state")
        state = parse_output(state_result)
        cx = state["screen_w"] // 2
        cy = state["screen_h"] // 2
        result = run_da("click", str(cx), str(cy))
        data = parse_output(result)
        assert data["success"] is True
        assert data["x"] == cx
        assert data["y"] == cy

    def test_click_out_of_bounds(self):
        result = run_da("click", "99999", "99999")
        data = parse_output(result)
        assert data["success"] is False
        assert result.returncode == 1


# ---------------------------------------------------------------------------
# Type
# ---------------------------------------------------------------------------

class TestE2EType:

    def test_type_ascii_text(self, calculator_app):
        time.sleep(0.5)
        result = run_da("type", "123")
        data = parse_output(result)
        assert data["success"] is True
        assert data["text"] == "123"
        assert data["length"] == 3

    def test_type_unicode_text(self, textedit_app):
        time.sleep(0.5)
        result = run_da("type", "caf\u00e9 \U0001f600")
        data = parse_output(result)
        assert data["success"] is True


# ---------------------------------------------------------------------------
# Key
# ---------------------------------------------------------------------------

class TestE2EKey:

    def test_key_single_press(self):
        result = run_da("key", "escape")
        data = parse_output(result)
        assert data["success"] is True

    def test_key_modifier_combo(self, calculator_app):
        time.sleep(0.5)
        result = run_da("key", "cmd", "a")
        data = parse_output(result)
        assert data["success"] is True

    def test_key_quit_app(self):
        run_da("activate", "Calculator")
        time.sleep(1)
        result = run_da("key", "cmd", "q")
        data = parse_output(result)
        assert data["success"] is True
        time.sleep(0.5)


# ---------------------------------------------------------------------------
# Open URL
# ---------------------------------------------------------------------------

class TestE2EOpenUrl:

    def test_open_url_returns_success(self):
        result = run_da("open-url", "https://example.com")
        data = parse_output(result)
        assert data["success"] is True
        assert data["url"] == "https://example.com"

    def test_open_url_exit_code_zero(self):
        result = run_da("open-url", "https://example.com")
        assert result.returncode == 0


# ---------------------------------------------------------------------------
# Scroll
# ---------------------------------------------------------------------------

class TestE2EScroll:

    def test_scroll_up(self):
        result = run_da("scroll", "3")
        data = parse_output(result)
        assert data["success"] is True
        assert data["clicks"] == 3
        assert data["direction"] == "up"

    def test_scroll_down(self):
        result = run_da("scroll", "-3")
        data = parse_output(result)
        assert data["success"] is True
        assert data["clicks"] == -3
        assert data["direction"] == "down"

    def test_scroll_horizontal(self):
        result = run_da("scroll", "3", "--horizontal")
        data = parse_output(result)
        assert data["success"] is True
        assert data["direction"] == "right"

    def test_scroll_at_coordinates(self):
        state_result = run_da("state")
        state = parse_output(state_result)
        cx = state["screen_w"] // 2
        cy = state["screen_h"] // 2
        result = run_da("scroll", "2", "--x", str(cx), "--y", str(cy))
        data = parse_output(result)
        assert data["success"] is True
        assert data["x"] == cx
        assert data["y"] == cy

    def test_scroll_in_finder_window(self):
        """Open a Finder window and scroll in it."""
        subprocess.run(["open", "-a", "Finder"], check=True)
        time.sleep(1.5)
        result = run_da("scroll", "-5")
        data = parse_output(result)
        assert data["success"] is True
        assert data["direction"] == "down"

    def test_scroll_exit_code_zero(self):
        result = run_da("scroll", "1")
        assert result.returncode == 0

    def test_scroll_verbose_mode(self):
        result = run_da("--verbose", "scroll", "3")
        data = parse_output(result)
        assert data["success"] is True
        assert "[da]" in result.stderr


# ---------------------------------------------------------------------------
# Drag
# ---------------------------------------------------------------------------

class TestE2EDrag:

    def test_drag_basic(self):
        state_result = run_da("state")
        state = parse_output(state_result)
        cx = state["screen_w"] // 2
        cy = state["screen_h"] // 2
        result = run_da("drag", str(cx), str(cy), str(cx + 50), str(cy + 50))
        data = parse_output(result)
        assert data["success"] is True
        assert data["from_x"] == cx
        assert data["from_y"] == cy
        assert data["to_x"] == cx + 50
        assert data["to_y"] == cy + 50

    def test_drag_with_duration(self):
        result = run_da("drag", "200", "200", "400", "400", "--duration", "0.3")
        data = parse_output(result)
        assert data["success"] is True
        assert data["duration"] == 0.3

    def test_drag_calculator_window(self, calculator_app):
        """Drag the Calculator window (title bar area)."""
        time.sleep(0.5)
        # Get window position from state
        state_result = run_da("state")
        state = parse_output(state_result)
        # Use title bar center (roughly 15px from top of window)
        wx = state["window_x"] + state["window_w"] // 2
        wy = state["window_y"] + 15
        result = run_da(
            "drag", str(wx), str(wy), str(wx + 50), str(wy + 50),
            "--duration", "0.5",
        )
        data = parse_output(result)
        assert data["success"] is True

    def test_drag_out_of_bounds(self):
        result = run_da("drag", "100", "100", "99999", "99999")
        data = parse_output(result)
        assert data["success"] is False
        assert result.returncode == 1

    def test_drag_exit_code_zero(self):
        result = run_da("drag", "200", "200", "300", "300")
        assert result.returncode == 0

    def test_drag_verbose_mode(self):
        result = run_da("--verbose", "drag", "200", "200", "300", "300")
        data = parse_output(result)
        assert data["success"] is True
        assert "[da]" in result.stderr


# ---------------------------------------------------------------------------
# Stdout contract -- CRITICAL
# ---------------------------------------------------------------------------

class TestE2EStdoutContract:
    """Verify that stdout contains ONLY valid JSON, nothing else."""

    def test_state_stdout_is_pure_json(self):
        result = run_da("state")
        stdout = result.stdout.strip()
        data = json.loads(stdout)
        assert isinstance(data, dict)
        assert "success" in data

    def test_screenshot_stdout_is_pure_json(self, tmp_path):
        output_path = str(tmp_path / "test.png")
        result = run_da("screenshot", "--output", output_path)
        stdout = result.stdout.strip()
        data = json.loads(stdout)
        assert isinstance(data, dict)

    def test_click_stdout_is_pure_json(self):
        result = run_da("click", "100", "100")
        stdout = result.stdout.strip()
        data = json.loads(stdout)
        assert isinstance(data, dict)
        assert "success" in data

    def test_key_stdout_is_pure_json(self):
        result = run_da("key", "escape")
        stdout = result.stdout.strip()
        data = json.loads(stdout)
        assert isinstance(data, dict)

    def test_scroll_stdout_is_pure_json(self):
        result = run_da("scroll", "3")
        stdout = result.stdout.strip()
        data = json.loads(stdout)
        assert isinstance(data, dict)
        assert "success" in data

    def test_drag_stdout_is_pure_json(self):
        result = run_da("drag", "100", "100", "200", "200")
        stdout = result.stdout.strip()
        data = json.loads(stdout)
        assert isinstance(data, dict)
        assert "success" in data

    def test_no_subcommand_still_returns_json(self):
        """Even error cases should return JSON."""
        result = run_da()
        stdout = result.stdout.strip()
        data = json.loads(stdout)
        assert data["success"] is False
