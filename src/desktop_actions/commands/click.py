"""Click at screen coordinates."""

from __future__ import annotations

import argparse

import pyautogui

from desktop_actions import output


def run_click(args: argparse.Namespace) -> None:
    x = int(args.x * args.scale)
    y = int(args.y * args.scale)

    screen_w, screen_h = pyautogui.size()
    if x < 0 or x >= screen_w or y < 0 or y >= screen_h:
        output.print_result(
            output.error(
                f"Coordinates ({x}, {y}) out of screen bounds ({screen_w}x{screen_h})"
            )
        )
        return

    pyautogui.FAILSAFE = False

    if args.double:
        pyautogui.doubleClick(x, y)
    elif args.right:
        pyautogui.rightClick(x, y)
    else:
        pyautogui.click(x, y)

    output.print_result(output.success(x=x, y=y))
