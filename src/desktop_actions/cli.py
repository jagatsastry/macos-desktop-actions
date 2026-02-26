"""Main CLI entry point for desktop-actions."""

from __future__ import annotations

import argparse
import sys

from desktop_actions import logger, output


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="da",
        description="macOS desktop automation CLI tool",
    )
    parser.add_argument("--timeout", type=float, default=10, help="Timeout in seconds (default: 10)")
    parser.add_argument("--json", action="store_true", default=True, help="Force JSON output (default)")
    parser.add_argument("--quiet", action="store_true", help="Suppress non-essential output")
    parser.add_argument("--verbose", action="store_true", help="Include debug info in output")

    sub = parser.add_subparsers(dest="command")

    # click
    p_click = sub.add_parser("click", help="Click at screen coordinates")
    p_click.add_argument("x", type=int, help="X coordinate")
    p_click.add_argument("y", type=int, help="Y coordinate")
    p_click.add_argument("--double", action="store_true", help="Double-click")
    p_click.add_argument("--right", action="store_true", help="Right-click")
    p_click.add_argument("--scale", type=float, default=1.0, help="Coordinate scale factor")

    # type
    p_type = sub.add_parser("type", help="Type text at cursor position")
    p_type.add_argument("text", help="Text to type")
    p_type.add_argument("--interval", type=float, default=0.0, help="Delay between keystrokes (seconds)")

    # key
    p_key = sub.add_parser("key", help="Press key combinations")
    p_key.add_argument("keys", nargs="+", help="Keys to press (e.g. cmd c)")

    # activate
    p_activate = sub.add_parser("activate", help="Bring app to foreground")
    p_activate.add_argument("app", help="Application name")

    # quit
    p_quit = sub.add_parser("quit", help="Quit an application")
    p_quit.add_argument("app", help="Application name")
    p_quit.add_argument("--force", action="store_true", help="Force quit (SIGKILL)")

    # state
    sub.add_parser("state", help="Get desktop state")

    # screenshot
    p_ss = sub.add_parser("screenshot", help="Capture a screenshot")
    p_ss.add_argument("--output", dest="output_path", help="Output file path")
    p_ss.add_argument("--base64", action="store_true", help="Output base64-encoded PNG")
    p_ss.add_argument("--region", help="Crop region: x,y,width,height")
    p_ss.add_argument("--scale", type=float, help="Resize scale factor (e.g. 0.5)")

    # open-url
    p_url = sub.add_parser("open-url", help="Open URL in browser")
    p_url.add_argument("url", help="URL to open")
    p_url.add_argument("--browser", help="Specific browser app name")

    # scroll
    p_scroll = sub.add_parser("scroll", help="Scroll mouse wheel")
    p_scroll.add_argument("clicks", type=int, help="Scroll clicks (positive=up, negative=down)")
    p_scroll.add_argument("--x", type=int, default=None, help="X coordinate to scroll at")
    p_scroll.add_argument("--y", type=int, default=None, help="Y coordinate to scroll at")
    p_scroll.add_argument(
        "--horizontal", action="store_true", help="Horizontal scroll (positive=right, negative=left)"
    )

    # drag
    p_drag = sub.add_parser("drag", help="Drag from one coordinate to another")
    p_drag.add_argument("x1", type=int, help="Start X coordinate")
    p_drag.add_argument("y1", type=int, help="Start Y coordinate")
    p_drag.add_argument("x2", type=int, help="End X coordinate")
    p_drag.add_argument("y2", type=int, help="End Y coordinate")
    p_drag.add_argument("--duration", type=float, default=0.5, help="Drag duration in seconds (default: 0.5)")
    p_drag.add_argument(
        "--button", default="left", choices=["left", "right", "middle"],
        help="Mouse button (default: left)",
    )

    return parser


def main(argv: list[str] | None = None) -> None:
    parser = build_parser()
    args = parser.parse_args(argv)

    if args.verbose:
        logger.enable()

    if not args.command:
        parser.print_help(sys.stderr)
        output.print_result(output.error("No command specified. Use --help for usage."))
        return

    try:
        if args.command == "click":
            from desktop_actions.commands.click import run_click

            run_click(args)
        elif args.command == "type":
            from desktop_actions.commands.type_text import run_type

            run_type(args)
        elif args.command == "key":
            from desktop_actions.commands.key import run_key

            run_key(args)
        elif args.command == "activate":
            from desktop_actions.commands.activate import run_activate

            run_activate(args)
        elif args.command == "quit":
            from desktop_actions.commands.quit_app import run_quit

            run_quit(args)
        elif args.command == "state":
            from desktop_actions.commands.state import run_state

            run_state(args)
        elif args.command == "screenshot":
            from desktop_actions.commands.screenshot import run_screenshot

            run_screenshot(args)
        elif args.command == "open-url":
            from desktop_actions.commands.open_url import run_open_url

            run_open_url(args)
        elif args.command == "scroll":
            from desktop_actions.commands.scroll import run_scroll

            run_scroll(args)
        elif args.command == "drag":
            from desktop_actions.commands.drag import run_drag

            run_drag(args)
    except SystemExit:
        raise
    except Exception as exc:
        output.print_result(output.error(str(exc)))


if __name__ == "__main__":
    main()
