"""Open a URL in the default browser."""

from __future__ import annotations

import argparse
import subprocess

from desktop_actions import output


def run_open_url(args: argparse.Namespace) -> None:
    url: str = args.url
    browser: str | None = args.browser

    cmd = ["open"]
    if browser:
        cmd.extend(["-a", browser])
    cmd.append(url)

    result = subprocess.run(
        cmd, capture_output=True, text=True, timeout=args.timeout
    )
    if result.returncode != 0:
        output.print_result(
            output.error(f"Failed to open URL: {result.stderr.strip()}")
        )
        return

    output.print_result(output.success(url=url))
