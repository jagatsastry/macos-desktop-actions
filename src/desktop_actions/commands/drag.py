"""Drag from one screen coordinate to another."""

from __future__ import annotations

import argparse

import pyautogui

from desktop_actions import logger, output


def run_drag(args: argparse.Namespace) -> None:
    x1: int = args.x1
    y1: int = args.y1
    x2: int = args.x2
    y2: int = args.y2
    duration: float = args.duration
    button: str = args.button

    logger.log_command("drag", f"{x1} {y1} {x2} {y2}")
    logger.log_action(
        f"dragging from ({x1}, {y1}) to ({x2}, {y2}) "
        f"[button={button}, duration={duration}s]"
    )

    # Validate both start and end coordinates against screen bounds
    screen_w, screen_h = pyautogui.size()

    if x1 < 0 or x1 >= screen_w or y1 < 0 or y1 >= screen_h:
        logger.log_error(
            f"start coordinates ({x1}, {y1}) out of screen bounds ({screen_w}x{screen_h})"
        )
        output.print_result(
            output.error(
                f"Start coordinates ({x1}, {y1}) out of screen bounds "
                f"({screen_w}x{screen_h})"
            )
        )
        return

    if x2 < 0 or x2 >= screen_w or y2 < 0 or y2 >= screen_h:
        logger.log_error(
            f"end coordinates ({x2}, {y2}) out of screen bounds ({screen_w}x{screen_h})"
        )
        output.print_result(
            output.error(
                f"End coordinates ({x2}, {y2}) out of screen bounds "
                f"({screen_w}x{screen_h})"
            )
        )
        return

    logger.log_action(f"screen bounds: {screen_w}x{screen_h}, coordinates valid")

    pyautogui.FAILSAFE = False

    # Use mouseDown/moveTo/mouseUp for more reliable dragging
    logger.log_action(f"pyautogui.moveTo({x1}, {y1})")
    pyautogui.moveTo(x1, y1)

    logger.log_action(f"pyautogui.mouseDown(button={button!r})")
    pyautogui.mouseDown(button=button)

    logger.log_action(f"pyautogui.moveTo({x2}, {y2}, duration={duration})")
    pyautogui.moveTo(x2, y2, duration=duration)

    logger.log_action(f"pyautogui.mouseUp(button={button!r})")
    pyautogui.mouseUp(button=button)

    logger.log_success(f"dragged from ({x1}, {y1}) to ({x2}, {y2})")

    output.print_result(
        output.success(
            from_x=x1, from_y=y1, to_x=x2, to_y=y2,
            duration=duration, button=button,
        )
    )
