"""Unit tests for output.py — JSON output contract enforcement."""

from __future__ import annotations

import json
from io import StringIO
from unittest.mock import patch

import pytest

pytestmark = pytest.mark.unit


class TestSuccess:
    """Test the success() helper."""

    def test_success_returns_dict_with_success_true(self):
        from desktop_actions.output import success
        result = success(x=100, y=200)
        assert result["success"] is True
        assert result["x"] == 100
        assert result["y"] == 200

    def test_success_with_no_extra_fields(self):
        from desktop_actions.output import success
        result = success()
        assert result == {"success": True}

    def test_success_with_unicode_values(self):
        from desktop_actions.output import success
        result = success(text="hello \U0001f600 world")
        assert result["text"] == "hello \U0001f600 world"
        serialized = json.dumps(result)
        roundtripped = json.loads(serialized)
        assert roundtripped["text"] == "hello \U0001f600 world"

    def test_success_with_none_value(self):
        from desktop_actions.output import success
        result = success(app=None)
        assert result["success"] is True
        assert result["app"] is None

    def test_success_preserves_key_order(self):
        from desktop_actions.output import success
        result = success(a=1, b=2, c=3)
        keys = list(result.keys())
        assert keys[0] == "success"

    def test_success_with_nested_dict(self):
        from desktop_actions.output import success
        result = success(data={"nested": True})
        assert result["data"]["nested"] is True

    def test_success_with_list_value(self):
        from desktop_actions.output import success
        result = success(keys=["cmd", "c"])
        assert result["keys"] == ["cmd", "c"]


class TestError:
    """Test the error() helper."""

    def test_error_returns_dict_with_success_false(self):
        from desktop_actions.output import error
        result = error("something went wrong")
        assert result["success"] is False
        assert result["error"] == "something went wrong"

    def test_error_only_has_success_and_error_keys(self):
        from desktop_actions.output import error
        result = error("bad input")
        assert set(result.keys()) == {"success", "error"}

    def test_error_with_empty_message(self):
        from desktop_actions.output import error
        result = error("")
        assert result["success"] is False
        assert result["error"] == ""

    def test_error_with_unicode_message(self):
        from desktop_actions.output import error
        result = error("failed: \u00e9\u00e8\u00ea")
        json_str = json.dumps(result)
        roundtripped = json.loads(json_str)
        assert roundtripped["error"] == "failed: \u00e9\u00e8\u00ea"

    def test_error_with_very_long_message(self):
        from desktop_actions.output import error
        msg = "x" * 10_000
        result = error(msg)
        assert len(result["error"]) == 10_000


class TestPrintResult:
    """Test print_result() — JSON to stdout + sys.exit."""

    def test_print_result_success_exits_zero(self):
        from desktop_actions.output import print_result
        with patch("sys.stdout", StringIO()), \
             pytest.raises(SystemExit) as exc_info:
            print_result({"success": True, "x": 1})
        assert exc_info.value.code == 0

    def test_print_result_failure_exits_one(self):
        from desktop_actions.output import print_result
        with patch("sys.stdout", StringIO()), \
             pytest.raises(SystemExit) as exc_info:
            print_result({"success": False, "error": "bad"})
        assert exc_info.value.code == 1

    def test_print_result_outputs_valid_json_to_stdout(self):
        from desktop_actions.output import print_result
        captured = StringIO()
        with patch("sys.stdout", captured), \
             pytest.raises(SystemExit):
            print_result({"success": True, "x": 1})
        output = captured.getvalue().strip()
        data = json.loads(output)
        assert data == {"success": True, "x": 1}

    def test_print_result_does_not_write_to_stderr(self):
        from desktop_actions.output import print_result
        captured_err = StringIO()
        with patch("sys.stdout", StringIO()), \
             patch("sys.stderr", captured_err), \
             pytest.raises(SystemExit):
            print_result({"success": True})
        assert captured_err.getvalue() == ""

    def test_print_result_with_special_chars(self):
        from desktop_actions.output import print_result
        captured = StringIO()
        with patch("sys.stdout", captured), \
             pytest.raises(SystemExit):
            print_result({"success": True, "text": 'line1\nline2\ttab"quote'})
        data = json.loads(captured.getvalue())
        assert data["text"] == 'line1\nline2\ttab"quote'

    def test_print_result_with_large_base64(self):
        from desktop_actions.output import print_result
        big_data = "A" * 100_000
        captured = StringIO()
        with patch("sys.stdout", captured), \
             pytest.raises(SystemExit):
            print_result({"success": True, "base64": big_data})
        data = json.loads(captured.getvalue())
        assert len(data["base64"]) == 100_000

    def test_print_result_adds_newline(self):
        from desktop_actions.output import print_result
        captured = StringIO()
        with patch("sys.stdout", captured), \
             pytest.raises(SystemExit):
            print_result({"success": True})
        assert captured.getvalue().endswith("\n")

    def test_print_result_missing_success_key_exits_one(self):
        """If 'success' is not in the dict, should exit with code 1."""
        from desktop_actions.output import print_result
        with patch("sys.stdout", StringIO()), \
             pytest.raises(SystemExit) as exc_info:
            print_result({"data": "no success key"})
        # result.get("success") returns None which is falsy -> exit 1
        assert exc_info.value.code == 1
