"""Get current desktop state."""

from __future__ import annotations

import argparse
import subprocess

import pyautogui

from desktop_actions import logger, output

_STATE_SCRIPT = """\
tell application "System Events"
    set frontApp to first application process whose frontmost is true
    set appName to name of frontApp
    set appBundle to bundle identifier of frontApp
    try
        tell frontApp
            set win to first window
            set winTitle to name of win
            set winPos to position of win
            set winSize to size of win
        end tell
    on error
        set winTitle to ""
        set winPos to {0, 0}
        set winSize to {0, 0}
    end try
end tell

return appName & "\\n" & appBundle & "\\n" & winTitle & "\\n" & \u00ac
    (item 1 of winPos) & "\\n" & (item 2 of winPos) & "\\n" & \u00ac
    (item 1 of winSize) & "\\n" & (item 2 of winSize)\
"""


def run_state(args: argparse.Namespace) -> None:
    logger.log_command("state")
    logger.log_action("querying desktop state via osascript")
    logger.log_action(
        'running: osascript -e \'tell application "System Events"...\''
    )

    result = subprocess.run(
        ["osascript", "-e", _STATE_SCRIPT],
        capture_output=True,
        text=True,
        timeout=args.timeout,
    )

    screen_w, screen_h = pyautogui.size()
    logger.log_action(f"screen size via pyautogui: {screen_w}x{screen_h}")

    if result.returncode != 0:
        logger.log_error(f"osascript failed: {result.stderr.strip()}")
        # Return a minimal state rather than failing completely
        output.print_result(
            output.success(
                app_name="",
                app_bundle="",
                window_title="",
                window_x=0,
                window_y=0,
                window_w=0,
                window_h=0,
                screen_w=screen_w,
                screen_h=screen_h,
            )
        )
        return

    lines = result.stdout.strip().split("\n")
    # Pad to at least 7 fields
    while len(lines) < 7:
        lines.append("")

    def safe_int(val: str) -> int:
        try:
            return int(val)
        except (ValueError, TypeError):
            return 0

    app_name = lines[0]
    app_bundle = lines[1]
    window_title = lines[2]
    win_w = safe_int(lines[5])
    win_h = safe_int(lines[6])
    win_x = safe_int(lines[3])
    win_y = safe_int(lines[4])

    logger.log_success(
        f'state: {app_name} ({app_bundle}) "{window_title}" '
        f"{win_w}x{win_h} at ({win_x},{win_y})"
    )

    output.print_result(
        output.success(
            app_name=app_name,
            app_bundle=app_bundle,
            window_title=window_title,
            window_x=win_x,
            window_y=win_y,
            window_w=win_w,
            window_h=win_h,
            screen_w=screen_w,
            screen_h=screen_h,
        )
    )
