"""Capture a screenshot."""

from __future__ import annotations

import argparse
import base64
import os
import subprocess
import tempfile

from PIL import Image

from desktop_actions import output


def run_screenshot(args: argparse.Namespace) -> None:
    output_path: str | None = args.output_path
    as_base64: bool = args.base64
    region: str | None = args.region
    scale: float | None = args.scale

    if not output_path and not as_base64:
        output_path = "/tmp/screenshot.png"

    # Build a temp path if we need base64 output
    cleanup_temp = False
    if as_base64 and not output_path:
        tmp = tempfile.NamedTemporaryFile(suffix=".png", delete=False)
        capture_path = tmp.name
        tmp.close()
        cleanup_temp = True
    else:
        capture_path = output_path or "/tmp/screenshot.png"

    try:
        # Build screencapture command
        cmd = ["screencapture", "-x"]
        if region:
            cmd.extend(["-R", region])
        cmd.append(capture_path)

        result = subprocess.run(cmd, capture_output=True, text=True, timeout=args.timeout)
        if result.returncode != 0:
            output.print_result(
                output.error(f"screencapture failed: {result.stderr.strip()}")
            )
            return

        # Apply scale if requested
        if scale is not None:
            img = Image.open(capture_path)
            new_w = int(img.width * scale)
            new_h = int(img.height * scale)
            img = img.resize((new_w, new_h), Image.LANCZOS)
            img.save(capture_path)

        # Read dimensions
        img = Image.open(capture_path)
        width, height = img.size

        if as_base64:
            with open(capture_path, "rb") as f:
                b64 = base64.b64encode(f.read()).decode("ascii")
            output.print_result(output.success(base64=b64, width=width, height=height))
        else:
            output.print_result(output.success(path=capture_path, width=width, height=height))
    finally:
        if cleanup_temp:
            try:
                os.unlink(capture_path)
            except OSError:
                pass
