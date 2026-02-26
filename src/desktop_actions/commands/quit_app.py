"""Quit an application."""

from __future__ import annotations

import argparse
import subprocess

from desktop_actions import output


def _escape_applescript(s: str) -> str:
    """Escape a string for use inside AppleScript double quotes."""
    return s.replace("\\", "\\\\").replace('"', '\\"')


def _is_running(app_name: str) -> bool:
    """Check if an application is currently running."""
    safe_name = _escape_applescript(app_name)
    script = (
        f'tell application "System Events" to '
        f'(name of processes) contains "{safe_name}"'
    )
    result = subprocess.run(
        ["osascript", "-e", script], capture_output=True, text=True, timeout=5
    )
    return result.stdout.strip() == "true"


def run_quit(args: argparse.Namespace) -> None:
    app_name: str = args.app
    force: bool = args.force

    was_running = _is_running(app_name)

    if not was_running:
        output.print_result(output.success(app=app_name, was_running=False))
        return

    if force:
        result = subprocess.run(
            ["killall", app_name], capture_output=True, text=True, timeout=5
        )
        if result.returncode != 0 and "No matching processes" not in result.stderr:
            output.print_result(
                output.error(f"Failed to force quit '{app_name}': {result.stderr.strip()}")
            )
            return
    else:
        safe_name = _escape_applescript(app_name)
        script = f'tell application "{safe_name}" to quit'
        result = subprocess.run(
            ["osascript", "-e", script], capture_output=True, text=True, timeout=args.timeout
        )
        if result.returncode != 0:
            output.print_result(
                output.error(f"Failed to quit '{app_name}': {result.stderr.strip()}")
            )
            return

    output.print_result(output.success(app=app_name, was_running=True))
