"""Quit an application."""

from __future__ import annotations

import argparse
import subprocess

from desktop_actions import logger, output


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

    if force:
        logger.log_command("quit", app_name, "--force")
    else:
        logger.log_command("quit", app_name)

    was_running = _is_running(app_name)

    if not was_running:
        logger.log_action(f"{app_name} is not running")
        logger.log_success(f"{app_name} was not running")
        output.print_result(output.success(app=app_name, was_running=False))
        return

    if force:
        logger.log_action(f"force quitting {app_name}")
        logger.log_action(f"running: killall {app_name}")
        result = subprocess.run(
            ["killall", app_name], capture_output=True, text=True, timeout=5
        )
        if result.returncode != 0 and "No matching processes" not in result.stderr:
            logger.log_error(f"failed to force quit '{app_name}': {result.stderr.strip()}")
            output.print_result(
                output.error(f"Failed to force quit '{app_name}': {result.stderr.strip()}")
            )
            return
        logger.log_success(f"force quit {app_name} (was running)")
    else:
        safe_name = _escape_applescript(app_name)
        script = f'tell application "{safe_name}" to quit'
        logger.log_action(f"quitting {app_name} gracefully")
        logger.log_action(f'running: osascript -e \'tell application "{safe_name}" to quit\'')
        result = subprocess.run(
            ["osascript", "-e", script], capture_output=True, text=True, timeout=args.timeout
        )
        if result.returncode != 0:
            logger.log_error(f"failed to quit '{app_name}': {result.stderr.strip()}")
            output.print_result(
                output.error(f"Failed to quit '{app_name}': {result.stderr.strip()}")
            )
            return
        logger.log_success(f"quit {app_name} (was running)")

    output.print_result(output.success(app=app_name, was_running=True))
