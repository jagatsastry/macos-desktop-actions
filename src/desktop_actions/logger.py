"""Activity logger for desktop-actions CLI.

Provides human-readable activity logging to stderr, controlled by --verbose.
All output uses the [da] prefix for easy filtering.
"""

from __future__ import annotations

import sys
import time
from typing import Any

# Global flag — disabled by default, enabled by --verbose
_enabled: bool = False

_PREFIX = "[da]"


def enable() -> None:
    """Enable activity logging (called when --verbose is set)."""
    global _enabled
    _enabled = True


def disable() -> None:
    """Disable activity logging."""
    global _enabled
    _enabled = False


def is_enabled() -> bool:
    """Return whether activity logging is enabled."""
    return _enabled


def _write(message: str) -> None:
    """Write a message to stderr if logging is enabled."""
    if not _enabled:
        return
    print(message, file=sys.stderr, flush=True)


def log_command(name: str, *args: Any) -> None:
    """Log the command being invoked.

    Example: [da] activate Calculator
    """
    parts = [str(a) for a in args if a is not None]
    suffix = " " + " ".join(parts) if parts else ""
    _write(f"{_PREFIX} {name}{suffix}")


def log_action(message: str) -> None:
    """Log an action being taken (arrow prefix).

    Example: [da]   -> running: open -a "Calculator"
    """
    _write(f"{_PREFIX}   \u2192 {message}")


def log_success(message: str) -> None:
    """Log a successful outcome (checkmark prefix).

    Example: [da]   checkmark activated Calculator in 1.2s
    """
    _write(f"{_PREFIX}   \u2713 {message}")


def log_error(message: str) -> None:
    """Log an error (x-mark prefix).

    Example: [da]   x-mark failed to activate Calculator
    """
    _write(f"{_PREFIX}   \u2717 {message}")


class Timer:
    """Context manager for timing operations.

    Usage:
        with Timer() as t:
            do_something()
        log_success(f"done in {t.elapsed:.1f}s")
    """

    def __init__(self) -> None:
        self._start: float = 0.0
        self._end: float = 0.0

    def __enter__(self) -> Timer:
        self._start = time.monotonic()
        return self

    def __exit__(self, *args: Any) -> None:
        self._end = time.monotonic()

    @property
    def elapsed(self) -> float:
        """Return elapsed time in seconds."""
        if self._end > 0:
            return self._end - self._start
        return time.monotonic() - self._start
