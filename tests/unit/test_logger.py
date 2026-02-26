"""Unit tests for the activity logger module."""

from __future__ import annotations

import time
from io import StringIO
from unittest.mock import patch

import pytest

from desktop_actions import logger

pytestmark = pytest.mark.unit


@pytest.fixture(autouse=True)
def _reset_logger():
    """Ensure logger is disabled before and after each test."""
    logger.disable()
    yield
    logger.disable()


class TestEnableDisable:
    """Test the global enable/disable flag."""

    def test_disabled_by_default(self):
        assert logger.is_enabled() is False

    def test_enable_sets_flag(self):
        logger.enable()
        assert logger.is_enabled() is True

    def test_disable_clears_flag(self):
        logger.enable()
        logger.disable()
        assert logger.is_enabled() is False


class TestLogCommandOutput:
    """Test log_command writes to stderr with correct format."""

    def test_log_command_with_args(self):
        logger.enable()
        captured = StringIO()
        with patch("sys.stderr", captured):
            logger.log_command("activate", "Calculator")
        output = captured.getvalue()
        assert "[da] activate Calculator" in output

    def test_log_command_no_args(self):
        logger.enable()
        captured = StringIO()
        with patch("sys.stderr", captured):
            logger.log_command("state")
        output = captured.getvalue()
        assert "[da] state" in output
        # Should not have trailing whitespace before newline
        assert "[da] state\n" in output

    def test_log_command_multiple_args(self):
        logger.enable()
        captured = StringIO()
        with patch("sys.stderr", captured):
            logger.log_command("click", "500", "300")
        output = captured.getvalue()
        assert "[da] click 500 300" in output

    def test_log_command_skips_none_args(self):
        logger.enable()
        captured = StringIO()
        with patch("sys.stderr", captured):
            logger.log_command("quit", "Safari", None)
        output = captured.getvalue()
        assert "[da] quit Safari" in output
        assert "None" not in output


class TestLogAction:
    """Test log_action writes to stderr with arrow prefix."""

    def test_log_action_format(self):
        logger.enable()
        captured = StringIO()
        with patch("sys.stderr", captured):
            logger.log_action("running: open -a Calculator")
        output = captured.getvalue()
        assert "[da]   \u2192 running: open -a Calculator" in output

    def test_log_action_with_quotes(self):
        logger.enable()
        captured = StringIO()
        with patch("sys.stderr", captured):
            logger.log_action('running: open -a "Google Chrome"')
        output = captured.getvalue()
        assert 'running: open -a "Google Chrome"' in output


class TestLogSuccess:
    """Test log_success writes to stderr with checkmark prefix."""

    def test_log_success_format(self):
        logger.enable()
        captured = StringIO()
        with patch("sys.stderr", captured):
            logger.log_success("activated Calculator in 1.2s")
        output = captured.getvalue()
        assert "[da]   \u2713 activated Calculator in 1.2s" in output


class TestLogError:
    """Test log_error writes to stderr with x-mark prefix."""

    def test_log_error_format(self):
        logger.enable()
        captured = StringIO()
        with patch("sys.stderr", captured):
            logger.log_error("failed to activate Calculator")
        output = captured.getvalue()
        assert "[da]   \u2717 failed to activate Calculator" in output


class TestSilentWhenDisabled:
    """Test that all log functions produce no output when disabled."""

    def test_log_command_silent(self):
        captured = StringIO()
        with patch("sys.stderr", captured):
            logger.log_command("activate", "Calculator")
        assert captured.getvalue() == ""

    def test_log_action_silent(self):
        captured = StringIO()
        with patch("sys.stderr", captured):
            logger.log_action("doing something")
        assert captured.getvalue() == ""

    def test_log_success_silent(self):
        captured = StringIO()
        with patch("sys.stderr", captured):
            logger.log_success("done")
        assert captured.getvalue() == ""

    def test_log_error_silent(self):
        captured = StringIO()
        with patch("sys.stderr", captured):
            logger.log_error("failed")
        assert captured.getvalue() == ""


class TestNoStdoutOutput:
    """Test that logger never writes to stdout."""

    def test_log_command_no_stdout(self):
        logger.enable()
        captured_out = StringIO()
        captured_err = StringIO()
        with patch("sys.stdout", captured_out), patch("sys.stderr", captured_err):
            logger.log_command("state")
        assert captured_out.getvalue() == ""
        assert captured_err.getvalue() != ""

    def test_log_action_no_stdout(self):
        logger.enable()
        captured_out = StringIO()
        captured_err = StringIO()
        with patch("sys.stdout", captured_out), patch("sys.stderr", captured_err):
            logger.log_action("doing work")
        assert captured_out.getvalue() == ""

    def test_log_success_no_stdout(self):
        logger.enable()
        captured_out = StringIO()
        captured_err = StringIO()
        with patch("sys.stdout", captured_out), patch("sys.stderr", captured_err):
            logger.log_success("done")
        assert captured_out.getvalue() == ""

    def test_log_error_no_stdout(self):
        logger.enable()
        captured_out = StringIO()
        captured_err = StringIO()
        with patch("sys.stdout", captured_out), patch("sys.stderr", captured_err):
            logger.log_error("failed")
        assert captured_out.getvalue() == ""


class TestTimer:
    """Test the Timer context manager."""

    def test_timer_measures_elapsed(self):
        with logger.Timer() as t:
            time.sleep(0.05)
        assert t.elapsed >= 0.04  # Allow some tolerance
        assert t.elapsed < 1.0

    def test_timer_elapsed_during_context(self):
        with logger.Timer() as t:
            time.sleep(0.05)
            mid = t.elapsed
            assert mid >= 0.04

    def test_timer_elapsed_after_context(self):
        with logger.Timer() as t:
            time.sleep(0.05)
        first = t.elapsed
        time.sleep(0.05)
        second = t.elapsed
        # After context exit, elapsed should be frozen
        assert abs(first - second) < 0.01


class TestPrefixConsistency:
    """Test that all log functions use the [da] prefix."""

    def test_all_functions_use_prefix(self):
        logger.enable()
        functions = [
            lambda: logger.log_command("test"),
            lambda: logger.log_action("test"),
            lambda: logger.log_success("test"),
            lambda: logger.log_error("test"),
        ]
        for fn in functions:
            captured = StringIO()
            with patch("sys.stderr", captured):
                fn()
            assert captured.getvalue().startswith("[da]"), (
                f"Output does not start with [da]: {captured.getvalue()!r}"
            )
