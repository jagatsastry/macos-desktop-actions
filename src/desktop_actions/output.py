"""JSON output contract helpers for desktop-actions CLI."""

from __future__ import annotations

import json
import sys
from typing import Any


def success(**kwargs: Any) -> dict[str, Any]:
    """Build a success result dict."""
    return {"success": True, **kwargs}


def error(message: str) -> dict[str, Any]:
    """Build an error result dict."""
    return {"success": False, "error": message}


def print_result(result: dict[str, Any]) -> None:
    """Print result as JSON to stdout and exit with appropriate code."""
    json.dump(result, sys.stdout)
    sys.stdout.write("\n")
    sys.stdout.flush()
    sys.exit(0 if result.get("success") else 1)
