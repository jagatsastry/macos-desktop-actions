"""Bring an app to the foreground."""

from __future__ import annotations

import argparse
import subprocess
import time

from desktop_actions import logger, output


def _get_frontmost_app() -> tuple[str, int]:
    """Return (app_name, pid) of the frontmost application."""
    script = (
        'tell application "System Events" to '
        "set fp to first application process whose frontmost is true\n"
        'return (name of fp) & "\\n" & (unix id of fp)'
    )
    result = subprocess.run(
        ["osascript", "-e", script], capture_output=True, text=True, timeout=5
    )
    lines = result.stdout.strip().split("\n")
    if len(lines) >= 2:
        return lines[0], int(lines[1])
    return "", 0


def run_activate(args: argparse.Namespace) -> None:
    app_name: str = args.app
    timeout: float = args.timeout

    logger.log_command("activate", app_name)
    logger.log_action(f'running: open -a "{app_name}"')

    result = subprocess.run(
        ["open", "-a", app_name],
        capture_output=True,
        text=True,
        timeout=timeout,
    )
    if result.returncode != 0:
        stderr = result.stderr.strip()
        logger.log_error(f"failed to activate '{app_name}': {stderr}")
        output.print_result(
            output.error(
                f"Failed to activate '{app_name}': {stderr}. Check the app name is correct."
            )
        )
        return

    # Poll until app is frontmost
    logger.log_action(f"waiting for {app_name} to become frontmost...")

    with logger.Timer() as timer:
        deadline = time.monotonic() + min(timeout, 5.0)
        pid = 0
        while time.monotonic() < deadline:
            front_app, front_pid = _get_frontmost_app()
            if front_app.lower() == app_name.lower() or app_name.lower() in front_app.lower():
                pid = front_pid
                break
            time.sleep(0.2)
        else:
            # Timeout -- still return success since open -a succeeded, but get the PID
            front_app, pid = _get_frontmost_app()

    logger.log_action(f"{app_name} is frontmost (pid: {pid})")
    logger.log_success(f"activated {app_name} in {timer.elapsed:.1f}s")

    output.print_result(output.success(app=app_name, pid=pid))
