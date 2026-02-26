"""Press key combinations."""

from __future__ import annotations

import argparse

import pyautogui

from desktop_actions import logger, output

MODIFIER_ALIASES: dict[str, str] = {
    "cmd": "command",
    "command": "command",
    "ctrl": "ctrl",
    "control": "ctrl",
    "alt": "option",
    "option": "option",
    "shift": "shift",
    "fn": "fn",
}

MODIFIERS = set(MODIFIER_ALIASES.keys())


def _normalize_key(key: str) -> str:
    lower = key.lower()
    if lower in MODIFIER_ALIASES:
        return MODIFIER_ALIASES[lower]
    if lower == "enter":
        return "return"
    return lower


def run_key(args: argparse.Namespace) -> None:
    raw_keys: list[str] = args.keys
    normalized = [_normalize_key(k) for k in raw_keys]

    logger.log_command("key", " ".join(raw_keys))
    logger.log_action(f"pressing key: {' '.join(raw_keys)}")

    mods = [k for k in normalized if k in {"command", "ctrl", "option", "shift", "fn"}]
    non_mods = [k for k in normalized if k not in {"command", "ctrl", "option", "shift", "fn"}]

    if mods and non_mods:
        # Modifier combo: e.g. cmd+c
        for key in non_mods:
            combo = mods + [key]
            logger.log_action(f"pyautogui.hotkey({', '.join(repr(k) for k in combo)})")
            pyautogui.hotkey(*mods, key)
    elif mods and not non_mods:
        # Only modifiers (unusual but handle it)
        logger.log_action(f"pyautogui.hotkey({', '.join(repr(k) for k in mods)})")
        pyautogui.hotkey(*mods)
    else:
        # No modifiers — press each key in sequence
        for key in non_mods:
            logger.log_action(f"pyautogui.press({key!r})")
            pyautogui.press(key)

    logger.log_success(f"key pressed: {raw_keys}")

    output.print_result(output.success(keys=raw_keys))
