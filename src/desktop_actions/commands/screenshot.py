"""Capture a screenshot."""

from __future__ import annotations

import argparse
import base64
import os
import subprocess
import tempfile

from PIL import Image

from desktop_actions import logger, output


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

    # Log the command
    cmd_desc_parts = ["screenshot"]
    if output_path:
        cmd_desc_parts.append(f"--output {output_path}")
    if as_base64:
        cmd_desc_parts.append("--base64")
    if scale is not None:
        cmd_desc_parts.append(f"--scale {scale}")
    if region:
        cmd_desc_parts.append(f"--region {region}")
    logger.log_command(*cmd_desc_parts)

    logger.log_action(f"capturing screenshot to {capture_path}")

    try:
        # Build screencapture command
        cmd = ["screencapture", "-x"]
        if region:
            cmd.extend(["-R", region])
        cmd.append(capture_path)

        logger.log_action(f"running: {' '.join(cmd)}")

        result = subprocess.run(cmd, capture_output=True, text=True, timeout=args.timeout)
        if result.returncode != 0:
            logger.log_error(f"screencapture failed: {result.stderr.strip()}")
            output.print_result(
                output.error(f"screencapture failed: {result.stderr.strip()}")
            )
            return

        # Apply scale if requested
        if scale is not None:
            img = Image.open(capture_path)
            orig_w, orig_h = img.size
            new_w = int(img.width * scale)
            new_h = int(img.height * scale)
            pct = int(scale * 100)
            logger.log_action(
                f"scaling to {pct}% with Pillow ({orig_w}x{orig_h} "
                f"\u2192 {new_w}x{new_h})"
            )
            img = img.resize((new_w, new_h), Image.LANCZOS)
            img.save(capture_path)

        # Read dimensions
        img = Image.open(capture_path)
        width, height = img.size

        if as_base64:
            with open(capture_path, "rb") as f:
                b64 = base64.b64encode(f.read()).decode("ascii")
            logger.log_success(f"screenshot captured as base64 ({width}x{height})")
            output.print_result(output.success(base64=b64, width=width, height=height))
        else:
            logger.log_success(f"screenshot saved: {capture_path} ({width}x{height})")
            output.print_result(output.success(path=capture_path, width=width, height=height))
    finally:
        if cleanup_temp:
            try:
                os.unlink(capture_path)
            except OSError:
                pass
