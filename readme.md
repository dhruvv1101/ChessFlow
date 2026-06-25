# ChessFlow

ChessFlow is a Streamlit-based chess assistant that combines gesture control, desktop automation, screenshot capture, OCR-based FEN extraction, and Stockfish analysis.

## Current status

ChessFlow now supports two practical modes:

- Local automation mode: designed for use on your own laptop or desktop with webcam, browser, screen capture, and desktop-control permissions.
- Hosted/demo mode: designed for Docker or public Streamlit deployment, where UI access works but desktop automation is disabled.
- Packaged launcher mode: designed for local `.app` / `.exe` style startup using one launcher entrypoint.

## Features

- Streamlit dashboard for login and analysis review
- Launcher entrypoint for packaged startup
- Explicit Chrome-first, Brave-second browser selection
- Gesture-controlled mouse actions using OpenCV and MediaPipe
- DOM-based `chess.com` board discovery with cached screenshot region
- Screenshot capture of the detected board area
- OCR-based FEN extraction through an external chess OCR site
- Stockfish best-move and future-move analysis
- Password hashing for local user accounts
- Per-user saved analysis history with screenshot retention and delete controls

## Supported platforms

- Supported browsers for local automation and packaged builds:
  - Google Chrome
  - Brave Browser

- Best supported: macOS local use
- Possible with extra setup: Windows local use
- Limited in cloud/Docker: hosted UI only, no live desktop automation

## Local setup

### 1. Clone the repository

```bash
git clone https://github.com/dhruvv1101/ChessFlow.git
cd ChessFlow
```

### 2. Create a virtual environment

```bash
python3.11 -m venv venv
source venv/bin/activate
```

Windows:

```bat
python -m venv venv
venv\Scripts\activate
```

### 3. Install Python dependencies

```bash
pip install -r requirements.txt
```

### 4. Install system dependencies

Required:

- Stockfish binary
- ChromeDriver or another Selenium-compatible Chrome driver on your `PATH`
- webcam access
- screen capture permission
- desktop accessibility / automation permission

macOS example:

```bash
brew install stockfish chromedriver
```

### 5. Configure the app

Copy `.env.example` values into your shell environment or export only the values you need to override:

```bash
export CHESSFLOW_STOCKFISH_PATH=/opt/homebrew/bin/stockfish
export CHESSFLOW_BROWSER_PATH="/Applications/Brave Browser.app/Contents/MacOS/Brave Browser"
export CHESSFLOW_SCREENSHOT_REGION=319,147,560,560
```

### 6. Run the app

Hosted/demo UI only:

```bash
export CHESSFLOW_DISABLE_AUTOMATION=true
python -m streamlit run app.py
```

Full local automation flow:

```bash
python mouse.py
```

Packaged-style launcher flow:

```bash
python launcher.py
```

### Saved history behavior

- Successful analyses are saved for the logged-in user.
- Each saved entry keeps:
  - the captured board screenshot
  - current and flipped FENs
  - best moves
  - future move lines
- Saved screenshots are stored under `data/history/<username>/`.
- Users can delete single entries or all of their saved history from the Streamlit dashboard.

### How board detection works

- `runner.py` opens `chess.com` and detects the board region through Selenium DOM inspection
- the computed screen coordinates are cached in `data/board_region.json`
- `screen_shot.py` reuses the cached region for fast board-only screenshots
- if the cache is missing, `screen_shot.py` attempts detection again

If automatic detection fails, you can still provide a manual override:

```bash
export CHESSFLOW_SCREENSHOT_REGION=319,147,560,560
```

## Docker

Docker is supported for reproducible development and hosted/demo mode.

Build:

```bash
docker build -t chessflow .
```

Run:

```bash
docker run --rm -p 8501:8501 chessflow
```

Important:

- Docker runs with `CHESSFLOW_DISABLE_AUTOMATION=true` by default.
- The container is intended for UI/demo use, not full webcam/mouse/screen automation.

## Packaging

Packaging prep scripts are included:

- macOS: `packaging/build-macos.sh`
- macOS DMG: `packaging/build-dmg-macos.sh`
- Windows: `packaging/build-windows.bat`

These use PyInstaller to build a local launcher bundle from `launcher.py`. You still need to test on the target OS because camera, accessibility, and screen-recording permissions remain OS-managed.

### What is committed vs. what is downloaded

This repository contains the source code and the packaging scripts.

It does **not** commit built binaries like:

- `ChessFlow.app`
- `ChessFlow.dmg`
- `ChessFlow.exe`

Those artifacts should be built locally or uploaded separately in a GitHub Release.

### Build a macOS app locally

```bash
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
bash packaging/build-macos.sh
open dist/ChessFlow.app
```

### Build a macOS DMG locally

```bash
bash packaging/build-macos.sh
bash packaging/build-dmg-macos.sh
open dist/ChessFlow.dmg
```

### Build a Windows EXE locally

```bat
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
packaging\build-windows.bat
```

The expected output is:

- macOS app: `dist/ChessFlow.app`
- macOS DMG: `dist/ChessFlow.dmg`
- Windows EXE bundle: `dist\ChessFlow\` or `dist\ChessFlow.exe` depending on PyInstaller mode

### How end users should install it

Normal users should **not** clone the repo just to run the app.

Recommended distribution flow:

1. build the release artifact
2. upload it to GitHub Releases
3. let users download the artifact directly

For macOS users:

1. download `ChessFlow.dmg`
2. open it
3. drag `ChessFlow.app` into `Applications`
4. launch the app

For Windows users:

1. download the packaged `.exe` or installer
2. run it directly

If users clone the repo instead, they still need to build the packaging artifact locally using the scripts above.

## Known limitations

- OCR currently depends on a remote website, so internet access is required.
- DOM-based detection currently targets `chess.com` only.
- Browser moves or resizes after detection can make the cached region stale.
- Full public cloud hosting is not realistic for the live automation workflow because remote containers cannot control a visitor's desktop session.
