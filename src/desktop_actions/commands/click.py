"""Click at screen coordinates."""

from __future__ import annotations

import argparse

import pyautogui

from desktop_actions import logger, output


def run_click(args: argparse.Namespace) -> None:
    x = int(args.x * args.scale)
    y = int(args.y * args.scale)

    # Describe the click type
    click_type = "double click" if args.double else ("right click" if args.right else "single click")
    button = "right" if args.right else "left"
    logger.log_command("click", f"{args.x} {args.y}")
    logger.log_action(f"clicking at ({x}, {y}) [{click_type}, {button} button]")

    screen_w, screen_h = pyautogui.size()
    if x < 0 or x >= screen_w or y < 0 or y >= screen_h:
        logger.log_error(
            f"coordinates ({x}, {y}) out of screen bounds ({screen_w}x{screen_h})"
        )
        output.print_result(
            output.error(
                f"Coordinates ({x}, {y}) out of screen bounds ({screen_w}x{screen_h})"
            )
        )
        return

    logger.log_action(f"screen bounds: {screen_w}x{screen_h}, coordinates valid")

    pyautogui.FAILSAFE = False

    if args.double:
        logger.log_action(f"pyautogui.doubleClick({x}, {y})")
        pyautogui.doubleClick(x, y)
        logger.log_success(f"double-clicked at ({x}, {y})")
    elif args.right:
        logger.log_action(f"pyautogui.rightClick({x}, {y})")
        pyautogui.rightClick(x, y)
        logger.log_success(f"right-clicked at ({x}, {y})")
    else:
        logger.log_action(f"pyautogui.click({x}, {y})")
        pyautogui.click(x, y)
        logger.log_success(f"clicked at ({x}, {y})")

    output.print_result(output.success(x=x, y=y))
