# macos-desktop-actions

A macOS desktop automation CLI tool that exposes desktop primitives as simple, stateless subcommands. Each command does one thing, prints JSON to stdout, and exits.

```
da click 500 300              # click at coordinates
da type "hello world"         # type text
da key cmd c                  # press Cmd+C
da activate Safari            # bring app to foreground
da quit Calculator            # quit an app
da state                      # get frontmost app, window info, screen size
da screenshot --scale 0.5     # capture screenshot
da open-url "https://x.com"   # open URL in browser
```

## Install

Requires macOS and Python 3.11+.

```bash
# Clone
git clone https://github.com/jagatsastry/macos-desktop-actions.git
cd macos-desktop-actions

# Install with uv (recommended)
uv sync --all-extras

# Or install with pip
pip install -e ".[dev]"
```

### Accessibility Permissions

PyAutoGUI requires your terminal app (iTerm2, Terminal.app, VS Code, etc.) to have **Accessibility** permissions. macOS will prompt automatically on first use, or grant manually:

**System Settings > Privacy & Security > Accessibility > [your terminal app]**

## Commands

### click

Click at absolute screen coordinates.

```bash
da click 500 300                # single left click
da click 500 300 --double       # double click
da click 500 300 --right        # right click
da click 500 300 --scale 2.0    # scale coordinates (Retina escape hatch)
```

Output: `{"success": true, "x": 500, "y": 300}`

Validates coordinates against screen bounds. Returns error with screen dimensions if out of range.

### type

Type text at the current cursor position.

```bash
da type "hello world"                 # ASCII — uses pyautogui.write()
da type "hello world" --interval 0.05 # delay between keystrokes
da type "cafe"                       # Unicode — auto-detects, uses clipboard paste
```

Output: `{"success": true, "text": "hello world", "length": 11}`

Automatically detects ASCII vs Unicode text. ASCII uses direct keystroke simulation; Unicode copies to clipboard and pastes with Cmd+V.

### key

Press key combinations.

```bash
da key cmd c               # Cmd+C (copy)
da key cmd shift s          # Cmd+Shift+S (save as)
da key return               # Enter/Return
da key escape               # Escape
da key up up up             # press Up arrow 3 times
da key cmd l                # focus address bar in browsers
```

Output: `{"success": true, "keys": ["cmd", "c"]}`

**Modifier aliases:**

| Input | Maps to |
|-------|---------|
| `cmd`, `command` | `command` |
| `ctrl`, `control` | `ctrl` |
| `alt`, `option` | `option` |
| `shift` | `shift` |
| `fn` | `fn` |

**Special keys:** `return`, `enter`, `tab`, `escape`, `space`, `delete`, `backspace`, `up`, `down`, `left`, `right`, `f1`-`f12`, `home`, `end`, `pageup`, `pagedown`

### activate

Bring an app to the foreground. Launches it if not running.

```bash
da activate Safari
da activate "Google Chrome"
da activate Calculator
```

Output: `{"success": true, "app": "Safari", "pid": 12345}`

After launching, polls until the app is frontmost (up to 5s timeout) to ensure it's ready for input.

### quit

Quit an application.

```bash
da quit Safari              # graceful quit via AppleScript
da quit Safari --force      # force quit via killall (SIGKILL)
```

Output: `{"success": true, "app": "Safari", "was_running": true}`

Reports `"was_running": false` if the app wasn't running. App names with special characters are safely escaped for AppleScript.

### state

Get current desktop state: frontmost app, window info, screen dimensions.

```bash
da state
```

Output:
```json
{
  "success": true,
  "app_name": "Safari",
  "app_bundle": "com.apple.Safari",
  "window_title": "Google - Safari",
  "window_x": 0,
  "window_y": 25,
  "window_w": 1440,
  "window_h": 875,
  "screen_w": 1440,
  "screen_h": 900
}
```

Uses AppleScript for app/window info and pyautogui for screen dimensions (logical pixels). Gracefully handles no windows or no frontmost app.

### screenshot

Capture a screenshot.

```bash
da screenshot                               # save to /tmp/screenshot.png
da screenshot --output ~/Desktop/shot.png   # custom path
da screenshot --base64                      # output base64-encoded PNG in JSON
da screenshot --region 100,200,500,400      # crop: x,y,width,height
da screenshot --scale 0.5                   # resize to 50% (useful for vision APIs)
```

File mode output: `{"success": true, "path": "/tmp/screenshot.png", "width": 3024, "height": 1964}`

Base64 mode output: `{"success": true, "base64": "iVBORw0KGgo...", "width": 3024, "height": 1964}`

Uses macOS `screencapture -x` (silent, no shutter sound). Scaling done with Pillow. Temp files cleaned up automatically in base64 mode.

### open-url

Open a URL in the default browser or a specific one.

```bash
da open-url "https://www.amazon.com"
da open-url "https://google.com" --browser Safari
```

Output: `{"success": true, "url": "https://www.amazon.com"}`

## Global Options

```bash
da --timeout 30 state      # override timeout (default: 10s)
da --verbose state          # detailed activity logging to stderr
da --quiet state            # suppress non-essential output
```

## Output Contract

Every command prints exactly one JSON object to stdout and exits with code 0 (success) or 1 (failure).

```json
{"success": true, ...}
{"success": false, "error": "description of what went wrong"}
```

Nothing else goes to stdout. Diagnostic and debug info goes to stderr only.

## Verbose Activity Logging

Pass `--verbose` to see detailed, human-readable activity logs on stderr:

```
$ da --verbose activate Calculator
[da] activate Calculator
[da]   -> running: open -a "Calculator"
[da]   -> waiting for Calculator to become frontmost...
[da]   -> Calculator is frontmost (pid: 12345)
[da]   ✓ activated Calculator in 1.2s
{"success": true, "app": "Calculator", "pid": 12345}
```

Each action logs intent, execution details (actual commands run), and result. The `[da]` prefix makes it easy to filter in pipelines.

## Example: Automating Calculator

```bash
da activate Calculator
da key 5
da key 8
da key asterisk
da key 3
da key return
da state
da screenshot --output /tmp/calc-result.png
da quit Calculator
```

## Testing

```bash
# Run all tests
uv run pytest -v

# Unit tests only (mocked, fast — 0.3s)
uv run pytest tests/unit/ -v

# E2E tests (real desktop interaction — moves mouse, launches apps)
uv run pytest tests/e2e/ -v -m e2e

# With coverage
uv run pytest --cov=desktop_actions

# Lint
uv run ruff check src/ tests/
```

**175 tests:** 144 unit + 31 e2e, covering happy paths, boundary values, Unicode edge cases, error handling, subprocess failures, and JSON output contract enforcement.

## Dependencies

| Package | Purpose |
|---------|---------|
| `pyautogui` | Click, type, keypress simulation |
| `Pillow` | Image handling (screenshot scaling) |
| `pyperclip` | Clipboard access (Unicode text input) |

Plus macOS built-ins: `osascript`, `open`, `screencapture`.

## Integration with Automation Agents

The JSON output contract is designed to match automation agent actuator protocols:

```python
import json
import subprocess

def click(x, y):
    result = subprocess.run(["da", "click", str(x), str(y)], capture_output=True, text=True)
    return json.loads(result.stdout)
```

Or import directly as a Python library:

```python
from desktop_actions.commands.click import run_click
```

## Non-Goals

- **No daemon/server mode** — each invocation is stateless
- **No vision/AI** — this tool doesn't find elements or describe screens; use screenshots with a vision model for that
- **No workflow orchestration** — atomic actions only; an orchestrator composes them
- **No Linux/Windows** — macOS only (osascript, screencapture, open are macOS-specific)

## License

MIT
