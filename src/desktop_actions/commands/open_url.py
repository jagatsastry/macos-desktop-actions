"""Open a URL in the default browser."""

from __future__ import annotations

import argparse
import subprocess

from desktop_actions import logger, output


def run_open_url(args: argparse.Namespace) -> None:
    url: str = args.url
    browser: str | None = args.browser

    if browser:
        logger.log_command("open-url", f'"{url}" --browser {browser}')
        logger.log_action(f"opening {url} in {browser}")
    else:
        logger.log_command("open-url", f'"{url}"')
        logger.log_action(f"opening {url} in default browser")

    cmd = ["open"]
    if browser:
        cmd.extend(["-a", browser])
    cmd.append(url)

    logger.log_action(f"running: {' '.join(cmd)}")

    result = subprocess.run(
        cmd, capture_output=True, text=True, timeout=args.timeout
    )
    if result.returncode != 0:
        logger.log_error(f"failed to open URL: {result.stderr.strip()}")
        output.print_result(
            output.error(f"Failed to open URL: {result.stderr.strip()}")
        )
        return

    logger.log_success(f"opened {url}")

    output.print_result(output.success(url=url))
