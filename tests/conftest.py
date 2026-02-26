"""Shared fixtures and configuration for all tests."""

from __future__ import annotations

import json
import subprocess
import sys
from typing import Any
from unittest.mock import MagicMock, patch

import pytest

# ---------------------------------------------------------------------------
# Pytest configuration
# ---------------------------------------------------------------------------

def pytest_configure(config: pytest.Config) -> None:
    """Register custom markers."""
    config.addinivalue_line("markers", "unit: Unit tests with all external calls mocked")
    config.addinivalue_line("markers", "e2e: End-to-end tests that interact with the real desktop")


# ---------------------------------------------------------------------------
# Shared helpers
# ---------------------------------------------------------------------------

def run_cli(*args: str, timeout: float = 10.0) -> subprocess.CompletedProcess[str]:
    """Run the `da` CLI as a subprocess and return the result.

    This is the canonical way to invoke the CLI in e2e tests.
    """
    cmd = [sys.executable, "-m", "desktop_actions.cli", *args]
    return subprocess.run(
        cmd,
        capture_output=True,
        text=True,
        timeout=timeout,
    )


def run_da(*args: str, timeout: float = 10.0) -> subprocess.CompletedProcess[str]:
    """Run `uv run da ...` as a subprocess.

    Preferred for e2e tests because it exercises the installed entry point.
    """
    cmd = ["uv", "run", "da", *args]
    return subprocess.run(
        cmd,
        capture_output=True,
        text=True,
        timeout=timeout,
    )


def parse_json_output(result: subprocess.CompletedProcess[str]) -> dict[str, Any]:
    """Parse the stdout of a CLI invocation as JSON.

    Raises AssertionError with helpful diagnostics on failure.
    """
    stdout = result.stdout.strip()
    assert stdout, (
        f"Expected JSON on stdout but got empty output.\n"
        f"  stderr: {result.stderr!r}\n"
        f"  returncode: {result.returncode}"
    )
    try:
        data = json.loads(stdout)
    except json.JSONDecodeError as e:
        raise AssertionError(
            f"stdout is not valid JSON:\n"
            f"  stdout: {stdout!r}\n"
            f"  stderr: {result.stderr!r}\n"
            f"  error: {e}"
        ) from e
    assert isinstance(data, dict), f"Expected a JSON object, got {type(data).__name__}"
    return data


# ---------------------------------------------------------------------------
# Unit test fixtures — mock everything external
# ---------------------------------------------------------------------------

@pytest.fixture
def mock_pyautogui():
    """Provide a fully mocked pyautogui module."""
    with patch("pyautogui.click") as click, \
         patch("pyautogui.write") as write, \
         patch("pyautogui.hotkey") as hotkey, \
         patch("pyautogui.press") as press, \
         patch("pyautogui.size", return_value=(1440, 900)) as size, \
         patch("pyautogui.screenshot") as screenshot, \
         patch("pyautogui.FAILSAFE", True):
        mock = MagicMock()
        mock.click = click
        mock.write = write
        mock.hotkey = hotkey
        mock.press = press
        mock.size = size
        mock.screenshot = screenshot
        yield mock


@pytest.fixture
def mock_subprocess_run():
    """Mock subprocess.run for commands that shell out (activate, quit, state, etc.)."""
    with patch("subprocess.run") as mock_run:
        mock_run.return_value = subprocess.CompletedProcess(
            args=[], returncode=0, stdout="", stderr=""
        )
        yield mock_run


@pytest.fixture
def mock_pyperclip():
    """Mock pyperclip for Unicode text input tests."""
    with patch("pyperclip.copy") as copy:
        yield copy


# ---------------------------------------------------------------------------
# E2E fixtures
# ---------------------------------------------------------------------------

@pytest.fixture
def calculator_app():
    """Launch Calculator for testing and quit it after.

    Yields the app name for use in tests.
    """
    app_name = "Calculator"
    # Launch via subprocess to avoid depending on the tool under test for setup
    subprocess.run(["open", "-a", app_name], check=True)
    import time
    time.sleep(1)  # Give it a moment to become frontmost
    yield app_name
    # Teardown: quit gracefully, then force if needed
    subprocess.run(
        ["osascript", "-e", f'tell application "{app_name}" to quit'],
        capture_output=True,
    )
    time.sleep(0.5)
    subprocess.run(["killall", app_name], capture_output=True)


@pytest.fixture
def textedit_app():
    """Launch TextEdit for testing and quit it after.

    Yields the app name for use in tests.
    """
    app_name = "TextEdit"
    subprocess.run(["open", "-a", app_name], check=True)
    import time
    time.sleep(1)
    yield app_name
    # Close without saving — press Cmd+Q then "Don't Save"
    subprocess.run(
        ["osascript", "-e", f'tell application "{app_name}" to quit'],
        capture_output=True,
    )
    time.sleep(0.5)
    # Force kill in case a save dialog appeared
    subprocess.run(["killall", app_name], capture_output=True)


@pytest.fixture
def tmp_screenshot_path(tmp_path):
    """Provide a temporary path for screenshot output."""
    return str(tmp_path / "test_screenshot.png")
