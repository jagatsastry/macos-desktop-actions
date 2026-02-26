"""Unit tests for the open-url command."""

from __future__ import annotations

import argparse
import json
import subprocess
from io import StringIO
from unittest.mock import patch

import pytest

pytestmark = pytest.mark.unit


def make_open_url_args(url: str = "https://example.com",
                       browser: str | None = None,
                       timeout: float = 10.0) -> argparse.Namespace:
    return argparse.Namespace(url=url, browser=browser, timeout=timeout)


def run_open_url_capture(args: argparse.Namespace) -> tuple[dict, int]:
    from desktop_actions.commands.open_url import run_open_url
    captured = StringIO()
    with patch("sys.stdout", captured), pytest.raises(SystemExit) as exc_info:
        run_open_url(args)
    return json.loads(captured.getvalue()), exc_info.value.code


class TestOpenUrlHappyPath:

    @patch("desktop_actions.commands.open_url.subprocess")
    def test_open_url_simple(self, mock_sub):
        mock_sub.run.return_value = subprocess.CompletedProcess(
            args=[], returncode=0, stdout="", stderr=""
        )
        data, code = run_open_url_capture(make_open_url_args("https://www.example.com"))
        assert data["success"] is True
        assert data["url"] == "https://www.example.com"
        assert code == 0

    @patch("desktop_actions.commands.open_url.subprocess")
    def test_open_url_with_browser(self, mock_sub):
        mock_sub.run.return_value = subprocess.CompletedProcess(
            args=[], returncode=0, stdout="", stderr=""
        )
        data, code = run_open_url_capture(
            make_open_url_args("https://google.com", browser="Safari")
        )
        assert data["success"] is True
        # Verify -a Safari was passed
        call_args = mock_sub.run.call_args[0][0]
        assert "-a" in call_args
        assert "Safari" in call_args

    @patch("desktop_actions.commands.open_url.subprocess")
    def test_open_url_http(self, mock_sub):
        mock_sub.run.return_value = subprocess.CompletedProcess(
            args=[], returncode=0, stdout="", stderr=""
        )
        data, _ = run_open_url_capture(make_open_url_args("http://example.com"))
        assert data["success"] is True

    @patch("desktop_actions.commands.open_url.subprocess")
    def test_open_url_with_query_params(self, mock_sub):
        mock_sub.run.return_value = subprocess.CompletedProcess(
            args=[], returncode=0, stdout="", stderr=""
        )
        url = "https://example.com/path?q=test&lang=en"
        data, _ = run_open_url_capture(make_open_url_args(url))
        assert data["success"] is True
        assert data["url"] == url

    @patch("desktop_actions.commands.open_url.subprocess")
    def test_open_url_with_fragment(self, mock_sub):
        mock_sub.run.return_value = subprocess.CompletedProcess(
            args=[], returncode=0, stdout="", stderr=""
        )
        data, _ = run_open_url_capture(
            make_open_url_args("https://example.com/page#section")
        )
        assert data["success"] is True

    @patch("desktop_actions.commands.open_url.subprocess")
    def test_open_url_localhost(self, mock_sub):
        mock_sub.run.return_value = subprocess.CompletedProcess(
            args=[], returncode=0, stdout="", stderr=""
        )
        data, _ = run_open_url_capture(make_open_url_args("http://localhost:8080"))
        assert data["success"] is True


class TestOpenUrlErrors:

    @patch("desktop_actions.commands.open_url.subprocess")
    def test_open_url_subprocess_fails(self, mock_sub):
        mock_sub.run.return_value = subprocess.CompletedProcess(
            args=[], returncode=1, stdout="", stderr="failed to open URL"
        )
        data, code = run_open_url_capture(make_open_url_args("https://example.com"))
        assert data["success"] is False
        assert code == 1

    @patch("desktop_actions.commands.open_url.subprocess")
    def test_open_url_exception(self, mock_sub):
        mock_sub.run.side_effect = Exception("open command failed")
        from desktop_actions.cli import main
        captured = StringIO()
        with patch("sys.stdout", captured), \
             patch("sys.argv", ["da", "open-url", "https://example.com"]), \
             pytest.raises(SystemExit):
            main()
        data = json.loads(captured.getvalue())
        assert data["success"] is False

    @patch("desktop_actions.commands.open_url.subprocess")
    def test_open_url_result_is_valid_json(self, mock_sub):
        mock_sub.run.return_value = subprocess.CompletedProcess(
            args=[], returncode=0, stdout="", stderr=""
        )
        data, _ = run_open_url_capture(make_open_url_args("https://example.com"))
        json_str = json.dumps(data)
        json.loads(json_str)
