# Design Document: macos-desktop-actions

## Architecture

### Core Principle

Stateless CLI — each invocation does one thing, prints JSON to stdout, and exits. No daemon, no server, no persistent state. The calling agent or script composes atomic actions into workflows.

### System Diagram

```
┌──────────────────────────────────────────────────────────┐
│                    Calling Agent / Script                  │
│  (automation-agent, Claude Code, shell script, Python)    │
└──────────┬───────────────────────────────────────────────┘
           │  subprocess.run(["da", "click", "500", "300"])
           │  or: import desktop_actions
           ▼
┌──────────────────────────────────────────────────────────┐
│                       cli.py                              │
│  argparse → dispatch → command module → JSON stdout       │
│                                                           │
│  Global: --timeout, --verbose, --quiet, --json            │
│  Exception handler: catches all, returns JSON error       │
└──────────┬───────────────────────────────────────────────┘
           │
     ┌─────┴──────┐
     ▼            ▼
┌─────────┐  ┌──────────┐
│output.py│  │logger.py │
│         │  │          │
│success()│  │log_cmd() │
│error()  │  │log_act() │  ← stderr only, [da] prefix
│print()  │  │log_ok()  │
│→ stdout │  │log_err() │
│→ exit   │  │Timer()   │
└─────────┘  └──────────┘
           │
     ┌─────┴──────────────────────────────┐
     ▼     ▼     ▼     ▼     ▼     ▼     ▼     ▼     ▼     ▼
  click  type   key  activate quit state  ss  open-url scroll drag
     │     │     │     │       │     │     │     │      │      │
     ▼     ▼     ▼     ▼       ▼     ▼     ▼     ▼      ▼      ▼
  pyauto pyauto pyauto  open  osascr osascr scrcap open  pyauto pyauto
  gui    gui+   gui    -a     ipt+   ipt    ture   URL   gui    gui
         clip                 killall pyauto
                                     gui
```

### Module Map

```
src/desktop_actions/
├── __init__.py          # Package, __version__
├── cli.py               # Entry point, argparse, dispatch, top-level exception handler
├── output.py            # JSON output contract: success(), error(), print_result()
├── logger.py            # Activity logging to stderr, controlled by --verbose
└── commands/
    ├── __init__.py
    ├── click.py         # pyautogui.click() with bounds validation
    ├── type_text.py     # pyautogui.write() / pyperclip+paste for Unicode
    ├── key.py           # pyautogui.hotkey()/press() with modifier alias resolution
    ├── activate.py      # open -a + frontmost polling via osascript
    ├── quit_app.py      # osascript quit / killall --force, with AppleScript escaping
    ├── state.py         # osascript for app/window state + pyautogui for screen size
    ├── screenshot.py    # screencapture -x + Pillow for scale/region
    ├── open_url.py      # open URL / open -a browser URL
    ├── scroll.py        # pyautogui.scroll() / hscroll() with bounds validation
    └── drag.py          # pyautogui mouseDown/moveTo/mouseUp with bounds validation
```

## Design Decisions

### 1. Stateless CLI over Library-First

**Decision:** CLI with JSON output as the primary interface.

**Why:** The automation agent calls actions via subprocess. A CLI with JSON output is the simplest, most debuggable interface. No import conflicts, no shared state, no process lifecycle management. Each call is independently testable.

**Trade-off:** Subprocess overhead (~50ms per call). Acceptable for desktop automation where human-perceivable delays between actions are expected.

**Library use:** Commands can also be imported directly as Python functions (`from desktop_actions.commands.click import run_click`), but the CLI is the canonical interface.

### 2. PyAutoGUI + osascript + screencapture over Hammerspoon

**Decision:** Use PyAutoGUI for input simulation, osascript for AppleScript queries, and screencapture for screenshots. No Hammerspoon.

**Why:**
- Eliminates a complex dependency (Hammerspoon requires its own install, config, HTTP bridge)
- PyAutoGUI is pip-installable, works immediately
- osascript is a macOS built-in, no install needed
- screencapture is a macOS built-in, produces clean PNGs silently with `-x`
- Terminal apps already have accessibility permissions; Hammerspoon required separate setup

**Trade-off:** PyAutoGUI can't query UI element trees (Hammerspoon's `hs.axuielement` could). But this tool explicitly does not do element finding — that's the vision AI's job.

### 3. ASCII vs Unicode Text Input

**Decision:** Auto-detect ASCII and use two different paths.

**Why:** `pyautogui.write()` only handles ASCII characters. Unicode (emoji, accented characters, CJK) must go through the clipboard.

**Implementation:**
- ASCII text → `pyautogui.write(text, interval=interval)` — direct keystroke simulation
- Non-ASCII text → `pyperclip.copy(text)` + `pyautogui.hotkey('command', 'v')` — clipboard paste

**Trade-off:** Clipboard paste overwrites the user's clipboard contents. Acceptable because automation agents don't rely on clipboard state between actions.

### 4. Modifier Alias Resolution

**Decision:** Accept all common modifier name variants and normalize them.

**Why:** LLMs and users inconsistently use `cmd` vs `command`, `ctrl` vs `control`, `alt` vs `option`. Normalizing prevents errors.

**Mapping:**
```
cmd/command  → command
ctrl/control → ctrl
alt/option   → option
enter        → return
shift        → shift
fn           → fn
```

**Key classification:** Keys are split into modifiers and non-modifiers. If both are present, `pyautogui.hotkey()` is used for the combination. If only non-modifiers, each is pressed sequentially with `pyautogui.press()`.

### 5. Activate Polling

**Decision:** After `open -a`, poll until the app is frontmost (up to 5s).

**Why:** `open -a` returns immediately, but the app may take time to launch and become the active window. Subsequent click/type/key commands would go to the wrong app without waiting.

**Implementation:** Poll `_get_frontmost_app()` via osascript every 200ms for up to 5 seconds. Returns success even if polling times out (since `open -a` succeeded).

### 6. Activity Logging

**Decision:** Human-readable activity log to stderr, controlled by `--verbose` flag.

**Why:** When composing actions into workflows, debugging failures requires knowing exactly what happened — which subprocess ran, what arguments were used, what the result was.

**Design:**
- All log output goes to stderr (stdout is reserved for JSON)
- Every action follows: intent → execution → result
- `[da]` prefix on every line for filtering in pipelines
- Symbols: `→` action in progress, `✓` success, `✗` failure
- `Timer` context manager for timing slow operations (activate polling)
- Disabled by default, zero overhead when off

### 7. AppleScript Injection Prevention

**Decision:** Escape app names before embedding in AppleScript strings.

**Why:** The `quit` and `state` commands embed user-provided app names into AppleScript executed via `osascript`. Without escaping, an app name containing `"` could break out of the string context.

**Implementation:** `_escape_applescript()` escapes backslashes and double quotes before embedding in AppleScript double-quoted strings.

### 8. Screenshot Temp File Cleanup

**Decision:** Auto-cleanup temp files in base64 mode.

**Why:** When `--base64` is used without `--output`, a temp file is created for `screencapture`, read, encoded, and should be deleted. A `try/finally` block ensures cleanup even on errors.

## Output Contract

Every command produces exactly one JSON object on stdout and exits.

| Condition | stdout | exit code |
|-----------|--------|-----------|
| Success | `{"success": true, ...}` | 0 |
| Expected error | `{"success": false, "error": "..."}` | 1 |
| Unexpected exception | `{"success": false, "error": "..."}` | 1 |

**Guarantees:**
- stdout is always valid JSON (no tracebacks, no print statements)
- stderr is only written when `--verbose` is active
- Exit code always matches `success` field

The top-level exception handler in `cli.py` catches all exceptions (except `SystemExit`) and converts them to JSON error responses.

## Dependency Stack

```
da CLI
├── pyautogui        # Input simulation (click, type, key)
│   └── Pillow       # Image handling (transitive)
├── pyperclip        # Clipboard (Unicode text input)
├── Pillow           # Image handling (screenshot scaling)
└── macOS built-ins
    ├── osascript    # AppleScript execution (state, activate, quit)
    ├── open         # Launch apps, open URLs
    ├── screencapture # Screenshot capture
    └── killall      # Force quit
```

No network dependencies. No daemon processes. Everything runs locally.

## Testing Architecture

```
tests/
├── conftest.py          # Shared fixtures, mock helpers
├── unit/                # all external calls mocked
│   ├── test_output.py   # JSON contract, exit codes, edge cases
│   ├── test_cli.py      # Parsing, dispatch, exception handling
│   ├── test_click.py    # Bounds, double/right, scale, errors
│   ├── test_type_text.py # ASCII/Unicode detection, interval, edge cases
│   ├── test_key.py      # Aliases, special keys, combos, repeated keys
│   ├── test_activate.py # Launch, polling, timeout, errors
│   ├── test_quit_app.py # Graceful/force, not running, errors
│   ├── test_state.py    # Full state, no windows, osascript failures
│   ├── test_screenshot.py # File/base64, region, scale, errors
│   ├── test_open_url.py # Default/specific browser, errors
│   ├── test_logger.py   # Enable/disable, output format, Timer
│   ├── test_scroll.py   # Up/down, horizontal, coordinates, bounds, errors
│   └── test_drag.py     # Start/end coords, duration, button, bounds, errors
└── e2e/                 # real desktop interaction
    └── test_e2e.py      # Launches apps, clicks, types, scrolls, drags, captures screenshots
```

**Unit tests:** All pyautogui, subprocess, and osascript calls are mocked. Tests verify argument parsing, logic branching, error handling, and JSON output format. Run in ~0.3s.

**E2E tests:** Actually interact with the desktop. Use Calculator and TextEdit as safe test apps. Clean up after themselves (quit apps, delete temp files). Marked with `@pytest.mark.e2e`.

## Security Considerations

- **AppleScript injection:** App names are escaped before embedding in AppleScript (quit_app.py)
- **No shell=True:** All subprocess calls use argument lists, never shell strings
- **No network:** Tool operates entirely locally, no outbound connections
- **File paths:** Screenshot paths are passed directly to screencapture, no shell expansion
- **Failsafe disabled:** `pyautogui.FAILSAFE = False` in click command to prevent automation interruption when mouse hits corner

## Known Limitations

1. **PID reporting:** The `activate` command sometimes reports `pid: 0` when the polling doesn't capture the PID in time
2. **Focus stealing:** Running `da` from a terminal causes the terminal to briefly regain focus between commands (each `da` invocation is a new process)
3. **Clipboard clobbering:** Unicode `type` command overwrites clipboard contents
4. **No multi-monitor:** Coordinate space assumes single display
