"""Get current desktop state."""

from __future__ import annotations

import argparse
import subprocess

import pyautogui

from desktop_actions import output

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

return appName & "\\n" & appBundle & "\\n" & winTitle & "\\n" & ¬
    (item 1 of winPos) & "\\n" & (item 2 of winPos) & "\\n" & ¬
    (item 1 of winSize) & "\\n" & (item 2 of winSize)\
"""


def run_state(args: argparse.Namespace) -> None:
    result = subprocess.run(
        ["osascript", "-e", _STATE_SCRIPT],
        capture_output=True,
        text=True,
        timeout=args.timeout,
    )

    screen_w, screen_h = pyautogui.size()

    if result.returncode != 0:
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

    output.print_result(
        output.success(
            app_name=lines[0],
            app_bundle=lines[1],
            window_title=lines[2],
            window_x=safe_int(lines[3]),
            window_y=safe_int(lines[4]),
            window_w=safe_int(lines[5]),
            window_h=safe_int(lines[6]),
            screen_w=screen_w,
            screen_h=screen_h,
        )
    )
