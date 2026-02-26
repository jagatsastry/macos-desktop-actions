"""Type text at the current cursor position."""

from __future__ import annotations

import argparse

import pyautogui
import pyperclip

from desktop_actions import output


def _is_ascii(text: str) -> bool:
    try:
        text.encode("ascii")
        return True
    except UnicodeEncodeError:
        return False


def run_type(args: argparse.Namespace) -> None:
    text: str = args.text
    interval: float = args.interval

    if _is_ascii(text):
        pyautogui.write(text, interval=interval)
    else:
        pyperclip.copy(text)
        pyautogui.hotkey("command", "v")

    output.print_result(output.success(text=text, length=len(text)))
