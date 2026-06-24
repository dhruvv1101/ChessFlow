# ChessFlow Packaging Design

## Goal

Package ChessFlow as a local launcher-style desktop app for:

- macOS via `.app` first, then `.dmg`
- Windows via `.exe` first

without rewriting the Streamlit UI into a native desktop framework.

## Product Direction

The packaged app is a launcher, not a native rewritten GUI.

On startup it should:

1. run the local ChessFlow backend
2. open the ChessFlow dashboard for the user
3. launch or attach to a supported Chromium browser for `chess.com`
4. keep existing camera/automation behavior for local use

This is intentionally lower-complexity than embedding Streamlit in a native shell.

## Browser Scope

Supported browsers for packaged builds:

- Google Chrome
- Brave

Not in scope for this pass:

- Safari
- Firefox
- Edge

## Current Problems

- packaging scripts are only starter stubs
- browser handling is inconsistent across launch, focus, and locator steps
- Selenium may launch Chrome while config/focus logic still points to Brave
- there is no single launcher entrypoint for packaged execution

## Proposed Architecture

### New `launcher.py`

Create a packaged entrypoint that becomes the main executable target.

Responsibilities:

- perform first-run checks
- detect an available supported browser
- write or expose the chosen browser metadata
- start the Streamlit app
- optionally launch `runner.py` or the local automation flow

### New browser selection layer

Unify browser choice so the same browser is used for:

- Selenium board locator
- browser launch
- browser focus
- packaging/runtime diagnostics

The detection order should be:

1. explicit env/config override
2. Google Chrome if installed
3. Brave if installed
4. fail with actionable message

### Config evolution

`config.py` should keep a manual browser-path override, but runtime detection should become authoritative when packaging mode is used.

### Packaging scripts

macOS:

- build `ChessFlow.app` via PyInstaller
- later wrap into `.dmg`

Windows:

- build `ChessFlow.exe` via PyInstaller
- installer creation can come later

## Runtime Flow

Packaged startup flow:

1. user opens packaged app
2. launcher checks for supported browser
3. launcher checks for Stockfish and browser-driver assumptions
4. launcher starts Streamlit backend
5. launcher opens the dashboard
6. launcher launches the supported browser to `chess.com`
7. existing board detection and automation continue

## First-Run Checks

The launcher should surface clear errors for:

- no supported browser found
- Stockfish missing
- Selenium driver unavailable
- automation disabled

The goal is not perfect automated remediation, only clear diagnosis.

## Deliverables

### macOS

- working `launcher.py`
- working PyInstaller target for `.app`
- packaging script that builds from the local repo
- documentation for how the app behaves and what permissions are still needed

### Windows

- working `launcher.py`
- working PyInstaller script/spec preparation for `.exe`
- browser detection logic that supports Windows install paths
- documentation of remaining Windows-specific runtime assumptions

## Testing Strategy

Automated tests:

- browser detection helper tests
- config override precedence tests
- launcher helper behavior where practical

Manual verification on macOS:

- build packaged artifact
- run launcher locally
- confirm browser selection
- confirm Streamlit dashboard starts

Windows verification cannot be fully executed on this machine, but scripts and paths should be prepared.

## Success Criteria

- ChessFlow has one packaged launcher entrypoint
- Chrome/Brave detection is explicit and consistent
- macOS build path produces a runnable `.app`
- Windows build path is prepared for `.exe`
- runtime failures are clear instead of silent
