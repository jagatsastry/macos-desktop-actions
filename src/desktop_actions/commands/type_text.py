"""Type text at the current cursor position."""

from __future__ import annotations

import argparse

import pyautogui
import pyperclip

from desktop_actions import logger, output


def _is_ascii(text: str) -> bool:
    try:
        text.encode("ascii")
        return True
    except UnicodeEncodeError:
        return False


def run_type(args: argparse.Namespace) -> None:
    text: str = args.text
    interval: float = args.interval

    logger.log_command("type", f'"{text}"')

    if _is_ascii(text):
        logger.log_action(
            f'typing {len(text)} chars (ASCII mode): "{text}"'
        )
        logger.log_action(f"pyautogui.write('{text}', interval={interval})")
        pyautogui.write(text, interval=interval)
    else:
        logger.log_action(
            f'typing {len(text)} chars (Unicode mode, using clipboard paste)'
        )
        logger.log_action(f"pyperclip.copy('{text}') + cmd+v")
        pyperclip.copy(text)
        pyautogui.hotkey("command", "v")

    logger.log_success(f'typed "{text}"')

    output.print_result(output.success(text=text, length=len(text)))
