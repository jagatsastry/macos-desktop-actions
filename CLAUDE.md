# CLAUDE.md

## Project Overview

macOS Desktop Actions (`da`) — a standalone Python CLI tool providing desktop automation primitives as subcommands. Each subcommand does one thing, prints JSON to stdout, and exits. No daemon, no server, no state between calls.

## Quick Reference

```bash
# Setup
export PATH="$HOME/.local/bin:$PATH"
uv sync --all-extras          # Install all deps including dev
uv run da --help              # Run CLI

# Tests
uv run pytest                         # All tests
uv run pytest tests/unit/ -m unit     # Unit tests only (mocked, fast)
uv run pytest tests/e2e/ -m e2e      # E2E tests (real desktop interaction!)
uv run pytest --cov=desktop_actions   # With coverage

# Lint & format
uv run ruff check src/ tests/
uv run ruff format src/ tests/
uv run mypy src/
```

## Architecture

**CLI entry:** `src/desktop_actions/cli.py` — argparse-based, dispatches to command modules.

**Commands:** `src/desktop_actions/commands/` — one module per subcommand:
| Command | Module | Description |
|---------|--------|-------------|
| `da click` | `click.py` | Click at screen coordinates |
| `da type` | `type_text.py` | Type text at cursor |
| `da key` | `key.py` | Press key combinations |
| `da activate` | `activate.py` | Bring app to foreground |
| `da quit` | `quit_app.py` | Quit an application |
| `da state` | `state.py` | Get desktop state (frontmost app, window info) |
| `da screenshot` | `screenshot.py` | Capture screenshot |
| `da open-url` | `open_url.py` | Open URL in browser |
| `da scroll` | `scroll.py` | Scroll mouse wheel (vertical/horizontal) |
| `da drag` | `drag.py` | Drag from one coordinate to another |

**Output helper:** `src/desktop_actions/output.py` — JSON output contract enforcement.

## Output Contract

Every subcommand prints a single JSON object to stdout and exits 0 (success) or 1 (failure):
```json
{"success": true, ...}
{"success": false, "error": "description"}
```
No other output to stdout. Debug/diagnostic goes to stderr only.

## Dependencies

- `pyautogui` — click, type, keypress, screenshot
- `Pillow` — image handling
- `pyperclip` — clipboard for Unicode text input
- macOS built-ins: `osascript`, `open`, `screencapture`

## Testing Strategy

- **Unit tests (`tests/unit/`)**: All pyautogui/subprocess/osascript calls mocked. Test logic, argument parsing, error handling, JSON output format.
- **E2E tests (`tests/e2e/`)**: Real desktop interaction. Marked with `@pytest.mark.e2e`. Will move mouse, type text, capture screenshots. Requires accessibility permissions.

## Code Style

- Python 3.11+
- Ruff for linting (line-length 100)
- mypy strict mode
- No unnecessary abstractions — each command is a simple function

## Key Spec Document

Full requirements: `docs/plans/2026-02-25-desktop-actions-tool-requirements.md`
