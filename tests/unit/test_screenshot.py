"""Unit tests for the screenshot command."""

from __future__ import annotations

import argparse
import base64
import json
import struct
import subprocess
import zlib
from io import StringIO
from pathlib import Path
from unittest.mock import patch

import pytest

pytestmark = pytest.mark.unit


def _create_minimal_png(width: int = 100, height: int = 50) -> bytes:
    """Create a minimal valid PNG file in memory."""

    def make_chunk(chunk_type: bytes, data: bytes) -> bytes:
        raw = chunk_type + data
        return struct.pack(">I", len(data)) + raw + struct.pack(">I", zlib.crc32(raw) & 0xFFFFFFFF)

    signature = b"\x89PNG\r\n\x1a\n"
    ihdr_data = struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0)
    ihdr = make_chunk(b"IHDR", ihdr_data)
    raw_data = b""
    for _ in range(height):
        raw_data += b"\x00" + b"\x00" * width * 3
    compressed = zlib.compress(raw_data)
    idat = make_chunk(b"IDAT", compressed)
    iend = make_chunk(b"IEND", b"")
    return signature + ihdr + idat + iend


def make_screenshot_args(
    output_path: str | None = None,
    base64_output: bool = False,
    region: str | None = None,
    scale: float | None = None,
    timeout: float = 10.0,
) -> argparse.Namespace:
    return argparse.Namespace(
        output_path=output_path,
        base64=base64_output,
        region=region,
        scale=scale,
        timeout=timeout,
    )


def run_screenshot_capture(args: argparse.Namespace) -> tuple[dict, int]:
    from desktop_actions.commands.screenshot import run_screenshot
    captured = StringIO()
    with patch("sys.stdout", captured), pytest.raises(SystemExit) as exc_info:
        run_screenshot(args)
    return json.loads(captured.getvalue()), exc_info.value.code


class TestScreenshotHappyPath:

    @patch("desktop_actions.commands.screenshot.subprocess")
    def test_screenshot_to_file(self, mock_sub, tmp_path):
        png_bytes = _create_minimal_png(200, 100)
        out_path = str(tmp_path / "out.png")

        def fake_run(cmd, **kwargs):
            Path(cmd[-1]).write_bytes(png_bytes)
            return subprocess.CompletedProcess(args=cmd, returncode=0, stdout="", stderr="")

        mock_sub.run.side_effect = fake_run
        data, code = run_screenshot_capture(make_screenshot_args(output_path=out_path))
        assert data["success"] is True
        assert data["path"] == out_path
        assert data["width"] == 200
        assert data["height"] == 100
        assert code == 0

    @patch("desktop_actions.commands.screenshot.subprocess")
    def test_screenshot_default_path(self, mock_sub, tmp_path):
        """If no --output and no --base64, should default to /tmp/screenshot.png."""
        png_bytes = _create_minimal_png()

        def fake_run(cmd, **kwargs):
            Path(cmd[-1]).write_bytes(png_bytes)
            return subprocess.CompletedProcess(args=cmd, returncode=0, stdout="", stderr="")

        mock_sub.run.side_effect = fake_run
        data, code = run_screenshot_capture(make_screenshot_args())
        assert data["success"] is True
        assert data["path"] == "/tmp/screenshot.png"

    @patch("desktop_actions.commands.screenshot.subprocess")
    def test_screenshot_base64_mode(self, mock_sub, tmp_path):
        png_bytes = _create_minimal_png(50, 30)
        out_path = str(tmp_path / "b64.png")

        def fake_run(cmd, **kwargs):
            Path(cmd[-1]).write_bytes(png_bytes)
            return subprocess.CompletedProcess(args=cmd, returncode=0, stdout="", stderr="")

        mock_sub.run.side_effect = fake_run
        data, code = run_screenshot_capture(
            make_screenshot_args(output_path=out_path, base64_output=True)
        )
        assert data["success"] is True
        assert "base64" in data
        decoded = base64.b64decode(data["base64"])
        assert decoded[:4] == b"\x89PNG"

    @patch("desktop_actions.commands.screenshot.subprocess")
    def test_screenshot_with_region(self, mock_sub, tmp_path):
        png_bytes = _create_minimal_png(500, 400)
        out_path = str(tmp_path / "region.png")

        def fake_run(cmd, **kwargs):
            # Verify -R flag is passed
            assert "-R" in cmd
            assert "100,200,500,400" in cmd
            Path(cmd[-1]).write_bytes(png_bytes)
            return subprocess.CompletedProcess(args=cmd, returncode=0, stdout="", stderr="")

        mock_sub.run.side_effect = fake_run
        data, code = run_screenshot_capture(
            make_screenshot_args(output_path=out_path, region="100,200,500,400")
        )
        assert data["success"] is True

    @patch("desktop_actions.commands.screenshot.subprocess")
    def test_screenshot_with_scale(self, mock_sub, tmp_path):
        png_bytes = _create_minimal_png(200, 100)
        out_path = str(tmp_path / "scaled.png")

        def fake_run(cmd, **kwargs):
            Path(cmd[-1]).write_bytes(png_bytes)
            return subprocess.CompletedProcess(args=cmd, returncode=0, stdout="", stderr="")

        mock_sub.run.side_effect = fake_run
        data, code = run_screenshot_capture(
            make_screenshot_args(output_path=out_path, scale=0.5)
        )
        assert data["success"] is True
        # After 0.5 scale: 200*0.5=100, 100*0.5=50
        assert data["width"] == 100
        assert data["height"] == 50


class TestScreenshotErrors:

    @patch("desktop_actions.commands.screenshot.subprocess")
    def test_screenshot_screencapture_fails(self, mock_sub, tmp_path):
        out_path = str(tmp_path / "fail.png")
        mock_sub.run.return_value = subprocess.CompletedProcess(
            args=[], returncode=1, stdout="", stderr="screencapture: permission denied"
        )
        data, code = run_screenshot_capture(make_screenshot_args(output_path=out_path))
        assert data["success"] is False
        assert code == 1

    @patch("desktop_actions.commands.screenshot.subprocess")
    def test_screenshot_exception_propagates(self, mock_sub):
        mock_sub.run.side_effect = Exception("screencapture not found")
        from desktop_actions.cli import main
        captured = StringIO()
        with patch("sys.stdout", captured), \
             patch("sys.argv", ["da", "screenshot", "--output", "/tmp/test.png"]), \
             pytest.raises(SystemExit):
            main()
        data = json.loads(captured.getvalue())
        assert data["success"] is False

    @patch("desktop_actions.commands.screenshot.subprocess")
    def test_screenshot_result_is_valid_json(self, mock_sub, tmp_path):
        png_bytes = _create_minimal_png()
        out_path = str(tmp_path / "json.png")

        def fake_run(cmd, **kwargs):
            Path(cmd[-1]).write_bytes(png_bytes)
            return subprocess.CompletedProcess(args=cmd, returncode=0, stdout="", stderr="")

        mock_sub.run.side_effect = fake_run
        data, _ = run_screenshot_capture(make_screenshot_args(output_path=out_path))
        json_str = json.dumps(data)
        json.loads(json_str)
