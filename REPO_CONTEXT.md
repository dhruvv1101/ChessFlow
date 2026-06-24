# ChessFlow Repo Context

## Purpose

ChessFlow is a Python project that combines:

- a Streamlit dashboard
- local user authentication with SQLite
- webcam-based hand gesture tracking
- desktop automation with PyAutoGUI
- chessboard screenshot capture
- OCR-based FEN extraction through a remote website
- Stockfish move analysis

The project now supports two modes:

- `Local automation mode`: full webcam + desktop control workflow on a local machine
- `Hosted/demo mode`: Streamlit UI only, with automation disabled via `CHESSFLOW_DISABLE_AUTOMATION=true`

## High-Level Architecture

Main flow in local automation mode:

1. User opens the Streamlit app or launches `mouse.py`
2. `mouse.py` reads webcam frames with OpenCV + MediaPipe
3. Hand gestures drive mouse movement, clicks, screenshot capture, and window switching
4. `screen_shot.py` captures the configured board region from the desktop
5. `fen_gen.py` uploads the screenshot to a chess OCR site and gets a FEN string
6. `fen_gen.py` runs Stockfish analysis and writes JSON results to `data/chess_analysis.json`
7. `app.py` reads the analysis JSON and renders the move suggestions in Streamlit

Main flow in hosted/demo mode:

1. `app.py` starts with `CHESSFLOW_DISABLE_AUTOMATION=true`
2. The UI runs normally, but does not try to control the desktop or webcam
3. The app can still display existing analysis output from the `data/` folder

## Important Runtime Files

- `data/chess_analysis.json`
  Stores either engine analysis results or runtime error payloads.

- `data/latest_screen.json`
  Stores the latest screenshot counter as `screen_c`.

- `data/ready.flag`
  Used as a simple marker that analysis output is ready to read.

## Repo Tree

This tree excludes `.git`, `venv`, and `.pytest_cache` because they are environment artifacts rather than source context.

```text
.
├── .dockerignore
├── .env.example
├── .gitignore
├── Dockerfile
├── REPO_CONTEXT.md
├── app.py
├── assets
│   ├── moves
│   │   └── #.png
│   └── this.jpeg
├── config.py
├── data
│   ├── chess_analysis.json
│   ├── latest_screen.json
│   └── ready.flag
├── database.py
├── fen_gen.py
├── mouse.py
├── packaging
│   ├── build-macos.sh
│   └── build-windows.bat
├── readme.md
├── requirements.txt
├── runner.py
├── screen_shot.py
├── tests
│   ├── conftest.py
│   ├── test_config.py
│   └── test_database.py
└── util.py
```

## File-by-File Summary

### `app.py`

Main Streamlit application.

Responsibilities:

- creates required runtime directories
- initializes the SQLite database
- renders login/signup/logout UI
- shows runtime status in the sidebar
- launches `runner.py` when the user presses Play
- reads `data/chess_analysis.json`
- displays best moves and future moves from analysis output
- supports hosted/demo mode when automation is disabled

Key functions:

- `ensure_runtime_dirs()`
  Creates `data/` and `assets/moves/` if missing.

- `set_bg(image_path)`
  Reads the background image and injects CSS into Streamlit.

- `load_analysis()`
  Loads and parses `data/chess_analysis.json`. Returns an error payload if JSON is malformed.

- `render_runtime_status()`
  Displays current mode, refresh interval, board region, and presence of browser/Stockfish paths.

- `launch_runner()`
  Starts `runner.py` using the current Python interpreter.

### `config.py`

Centralized runtime configuration.

Responsibilities:

- reads environment variables
- converts raw env values into typed settings
- provides defaults for local development

Important constants:

- `DEFAULT_SCREENSHOT_REGION`
- `DEFAULT_BROWSER_PATH`
- `DEFAULT_STOCKFISH_PATH`
- `DEFAULT_REFRESH_MS`

Key helpers:

- `_parse_bool(value, default=False)`
  Parses booleans from env strings like `true`, `1`, `yes`.

- `_parse_int(value, default)`
  Parses an integer env var with fallback.

- `_parse_region(value)`
  Parses `x,y,width,height` into a 4-int tuple.

Data structure:

- `Settings`
  Frozen dataclass holding:
  - `disable_automation`
  - `screenshot_region`
  - `stockfish_path`
  - `browser_path`
  - `streamlit_refresh_ms`

Export:

- `settings`
  Singleton config object used by the app.

### `database.py`

SQLite-backed auth helpers.

Responsibilities:

- creates the `users` table if missing
- inserts new users
- hashes passwords
- authenticates logins
- migrates legacy plain-text passwords on successful login

Key constants:

- `PASSWORD_HASH_METHOD = "pbkdf2:sha256"`

Functions:

- `init_db(db_path="data/users.db")`
  Creates the `users` table with fields:
  - `id`
  - `username`
  - `password`
  - `profile`

- `add_user(username, password, profile="standard", db_path="data/users.db")`
  Hashes the password and inserts the user.

- `login_user(username, password, db_path="data/users.db")`
  Looks up the user by username, verifies hashed passwords, and upgrades legacy plain-text passwords to hashed form.

### `fen_gen.py`

Converts a screenshot into engine analysis.

Responsibilities:

- reads the latest screenshot number
- loads the matching image from `assets/moves/`
- uses Selenium to upload the image to a remote chess OCR site
- extracts a FEN string
- runs Stockfish analysis
- writes results to `data/chess_analysis.json`
- writes error payloads when analysis fails

Important paths:

- `LATEST_SCREEN_FILE`
- `OUTPUT_FILE`
- `READY_FILE`
- `MOVES_DIR`

Functions:

- `write_error(message)`
  Writes an error JSON payload to the analysis file and marks readiness.

- `get_latest_screen_number()`
  Reads `screen_c` from `data/latest_screen.json`.

- `extract_fen(image_path)`
  Starts a Chrome WebDriver session, opens the OCR page, uploads the image, and returns the OCR FEN string.

- `get_top_moves(stockfish, fen)`
  Returns top 3 moves with formatted evaluation strings.

- `predict_future_moves(stockfish, fen, depth=10)`
  Repeatedly asks Stockfish for the best move and advances the position to build a sequence.

- `main()`
  End-to-end analysis pipeline with error handling.

Notes:

- Uses remote OCR, so internet connectivity is required.
- Assumes the Selenium driver is installed and available.
- Requires a valid Stockfish binary path.

### `mouse.py`

Main local automation entrypoint.

Responsibilities:

- starts Streamlit
- opens the webcam
- tracks hand landmarks with MediaPipe
- maps gestures to mouse movement and clicks
- triggers screenshot + analysis pipeline
- writes runtime errors to `data/chess_analysis.json`

Global state:

- `screen_c`
- `last_left_click`
- `last_right_click`
- `last_screenshot`
- `prev_wrist_y`
- `fist_triggered`
- `pag`

Functions:

- `write_runtime_error(message)`
  Stores runtime errors in the analysis JSON and sets the ready flag.

- `reset_data_files()`
  Clears or recreates runtime JSON files at startup.

- `get_pyautogui()`
  Lazy-imports and configures `pyautogui`.

- `move_mouse(index_finger_tip)`
  Moves the cursor to the index fingertip position scaled to screen size.

- `find_finger_tip(results)`
  Returns the current index fingertip landmark from MediaPipe output.

- `is_left_click(landmark, thumb_index_distance, angle)`
  Gesture heuristic for left click.

- `is_right_click(landmark, thumb_index_distance, angle)`
  Gesture heuristic for right click.

- `palm_open_screenshot(land_mark)`
  Detects a screenshot gesture and rate-limits it.

- `is_palm_closed(land_mark)`
  Checks whether the hand is mostly closed into a fist.

- `detect_fist_move_down(land_mark)`
  Detects a downward fist motion and sends the macOS window-switch hotkey.

- `run_analysis_pipeline()`
  Executes `screen_shot.py`, updates `latest_screen.json`, and then executes `fen_gen.py`.

- `detect_gesture(land_mark, results)`
  Main gesture router for movement, clicks, screenshot capture, and fist action.

- `launch_streamlit()`
  Starts `app.py` through `python -m streamlit`.

- `main()`
  Opens the webcam loop, processes frames, and displays the camera preview window.

Notes:

- This file is macOS-oriented because of the `command + \`` hotkey.
- It is not suitable for public cloud hosting.

### `runner.py`

Small launcher for the chess website.

Responsibilities:

- opens a browser window on `https://www.chess.com/play/online`
- respects `disable_automation`
- prefers the configured browser path when it exists

Function:

- `main()`
  Launches the browser or skips work in hosted/demo mode.

### `screen_shot.py`

Captures the configured board region from the desktop.

Responsibilities:

- creates `assets/moves/` if missing
- computes the next numbered screenshot filename
- uses `pyautogui.screenshot(region=...)`
- saves the board image

Function:

- `main()`
  End-to-end screenshot capture.

Notes:

- Still depends on a preconfigured board region.
- A future improvement would be a first-run calibration flow.

### `util.py`

Small geometry helpers used by gesture recognition.

Functions:

- `get_angle(a, b, c)`
  Returns the angle at `b` for 2D points `a`, `b`, `c`.

- `get_distance(landmark_list)`
  Returns Euclidean distance between the first two points in the list.

### `requirements.txt`

Python dependencies for the project.

Includes:

- Streamlit
- Streamlit autorefresh
- PyAutoGUI
- OpenCV
- MediaPipe
- NumPy
- Pandas
- Selenium
- python-chess
- stockfish
- Werkzeug
- pinned `pyobjc` packages for macOS compatibility

### `readme.md`

Human-facing setup and usage guide.

Covers:

- project overview
- local automation mode vs hosted/demo mode
- local install steps
- Docker usage
- packaging scripts
- known limitations

### `.env.example`

Template for runtime environment variables:

- `CHESSFLOW_DISABLE_AUTOMATION`
- `CHESSFLOW_SCREENSHOT_REGION`
- `CHESSFLOW_STOCKFISH_PATH`
- `CHESSFLOW_BROWSER_PATH`
- `CHESSFLOW_STREAMLIT_REFRESH_MS`

### `Dockerfile`

Builds a Python 3.11-based container image for hosted/demo use.

Behavior:

- installs Python requirements
- copies repo source
- creates runtime directories
- exposes port `8501`
- launches `streamlit run app.py`
- defaults to `CHESSFLOW_DISABLE_AUTOMATION=true`

Important limitation:

- Docker support is for UI/demo hosting, not full local desktop automation.

### `.dockerignore`

Excludes local-only and generated files from Docker build context:

- `.git`
- `.worktrees`
- `venv`
- Python cache
- generated data
- `dist`
- `build`

### `packaging/build-macos.sh`

Very simple PyInstaller helper for macOS:

- installs `pyinstaller`
- builds a windowed bundle named `ChessFlow`

### `packaging/build-windows.bat`

Very simple PyInstaller helper for Windows:

- installs `pyinstaller`
- builds a windowed bundle named `ChessFlow`

## Tests

### `tests/conftest.py`

Adds the repo root to `sys.path` so tests can import local modules directly.

### `tests/test_config.py`

Regression tests for config parsing.

Tests:

- automation flag parsing
- screenshot region parsing
- invalid region fallback

### `tests/test_database.py`

Regression tests for auth storage behavior.

Tests:

- newly added users get hashed passwords
- hashed passwords authenticate correctly
- legacy plain-text passwords are migrated after successful login

## Data Contracts

### `data/latest_screen.json`

Expected shape:

```json
{
  "screen_c": 3
}
```

### `data/chess_analysis.json`

Success shape:

```json
{
  "Current_FEN": {
    "fen": "....",
    "best_moves": [
      {"move": "e2e4", "score": "Eval: 0.35"}
    ],
    "future_moves": ["e2e4", "e7e5"]
  },
  "Flipped_FEN": {
    "fen": "....",
    "best_moves": [
      {"move": "e7e5", "score": "Eval: 0.12"}
    ],
    "future_moves": ["e7e5", "g1f3"]
  }
}
```

Error shape:

```json
{
  "error": "Stockfish binary not found at /path/to/stockfish."
}
```

## Environment Variables

- `CHESSFLOW_DISABLE_AUTOMATION`
  If `true`, disables webcam and desktop automation behavior.

- `CHESSFLOW_SCREENSHOT_REGION`
  Comma-separated `x,y,width,height`.

- `CHESSFLOW_STOCKFISH_PATH`
  Path to the Stockfish executable.

- `CHESSFLOW_BROWSER_PATH`
  Path to the browser executable used for OCR/chess.com launching.

- `CHESSFLOW_STREAMLIT_REFRESH_MS`
  Streamlit auto-refresh interval in milliseconds.

## External Dependencies

Local/system dependencies:

- Stockfish executable
- Selenium-compatible ChromeDriver
- webcam access
- desktop accessibility permission
- screen capture permission

External service dependencies:

- remote chess OCR website at `https://helpman.komtera.lt/chessocr/`

## Known Limitations

- OCR depends on a remote third-party site.
- The board capture region is still static config, not user-calibrated.
- Full automation is local-machine only.
- `mouse.py` includes macOS-specific window switching behavior.
- Public cloud deployment is only realistic for hosted/demo mode, not live automation mode.

## Suggested Prompt To Give Another AI

You can paste the following:

```text
This repo is ChessFlow, a Python Streamlit chess assistant with two modes:
1. local automation mode using webcam + MediaPipe + PyAutoGUI + screenshot capture + Selenium OCR + Stockfish
2. hosted/demo mode using CHESSFLOW_DISABLE_AUTOMATION=true

Read REPO_CONTEXT.md first. Use it as the source of truth for architecture, file responsibilities, function summaries, runtime data contracts, and limitations. Then inspect the specific files you need before changing behavior.
```
