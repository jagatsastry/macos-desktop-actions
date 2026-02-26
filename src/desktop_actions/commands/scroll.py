"""Scroll at screen coordinates."""

from __future__ import annotations

import argparse

import pyautogui

from desktop_actions import logger, output


def run_scroll(args: argparse.Namespace) -> None:
    clicks: int = args.clicks
    x: int | None = args.x
    y: int | None = args.y
    horizontal: bool = args.horizontal

    scroll_type = "horizontal" if horizontal else "vertical"
    logger.log_command("scroll", str(clicks))
    logger.log_action(f"scrolling {scroll_type} {clicks} clicks")

    # Validate coordinates if provided
    if x is not None or y is not None:
        screen_w, screen_h = pyautogui.size()
        if x is not None and (x < 0 or x >= screen_w):
            logger.log_error(
                f"x coordinate ({x}) out of screen bounds ({screen_w}x{screen_h})"
            )
            output.print_result(
                output.error(
                    f"Coordinates ({x}, {y}) out of screen bounds ({screen_w}x{screen_h})"
                )
            )
            return
        if y is not None and (y < 0 or y >= screen_h):
            logger.log_error(
                f"y coordinate ({y}) out of screen bounds ({screen_w}x{screen_h})"
            )
            output.print_result(
                output.error(
                    f"Coordinates ({x}, {y}) out of screen bounds ({screen_w}x{screen_h})"
                )
            )
            return
        logger.log_action(f"screen bounds: {screen_w}x{screen_h}, coordinates valid")

    pyautogui.FAILSAFE = False

    if horizontal:
        if clicks > 0:
            direction = "right"
        elif clicks < 0:
            direction = "left"
        else:
            direction = "none"
        logger.log_action(f"pyautogui.hscroll({clicks}, x={x}, y={y})")
        pyautogui.hscroll(clicks, x=x, y=y)
    else:
        if clicks > 0:
            direction = "up"
        elif clicks < 0:
            direction = "down"
        else:
            direction = "none"
        logger.log_action(f"pyautogui.scroll({clicks}, x={x}, y={y})")
        pyautogui.scroll(clicks, x=x, y=y)

    logger.log_success(f"scrolled {direction} {abs(clicks)} clicks")

    output.print_result(
        output.success(clicks=clicks, direction=direction, x=x, y=y)
    )
