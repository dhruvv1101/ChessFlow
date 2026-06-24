# ChessFlow Packaging Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Add a launcher-based packaging path for macOS and Windows with unified Chrome/Brave browser handling.

**Architecture:** Introduce a `launcher.py` entrypoint plus a browser-detection module so packaging and runtime use the same browser consistently. Update packaging scripts to build the launcher instead of the raw Streamlit app.

**Tech Stack:** Python, PyInstaller, Selenium, Streamlit, pytest

---

## File Map

- Create: `browser_support.py`
- Create: `launcher.py`
- Create: `tests/test_browser_support.py`
- Modify: `board_locator.py`
- Modify: `runner.py`
- Modify: `config.py`
- Modify: `packaging/build-macos.sh`
- Modify: `packaging/build-windows.bat`
- Modify: `readme.md`

## Task 1: Add Browser Detection Tests

**Files:**
- Create: `tests/test_browser_support.py`

- [ ] **Step 1: Write the failing tests**

```python
from pathlib import Path

import browser_support


def test_pick_browser_prefers_override():
    browser = browser_support.pick_browser(
        override_path="/custom/browser",
        existing_paths=[],
    )
    assert browser["path"] == "/custom/browser"


def test_pick_browser_prefers_chrome_before_brave():
    browser = browser_support.pick_browser(
        override_path=None,
        existing_paths=[
            "/Applications/Brave Browser.app/Contents/MacOS/Brave Browser",
            "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
        ],
    )
    assert browser["name"] == "Google Chrome"
```

- [ ] **Step 2: Run test to verify it fails**

Run:

```bash
./venv/bin/pytest tests/test_browser_support.py -q
```

Expected:

- FAIL with `ModuleNotFoundError: No module named 'browser_support'`

- [ ] **Step 3: Write minimal implementation**

Create `browser_support.py` with browser candidate lists and selection helpers.

- [ ] **Step 4: Run test to verify it passes**

Run:

```bash
./venv/bin/pytest tests/test_browser_support.py -q
```

Expected:

- PASS

## Task 2: Add Launcher Entry Point

**Files:**
- Create: `launcher.py`

- [ ] **Step 1: Add a failing helper test if practical**

If the launcher is mostly process orchestration, keep unit coverage focused on pure browser-selection helpers and validate launcher behavior manually.

- [ ] **Step 2: Implement launcher**

`launcher.py` should:

- detect browser
- set up environment for chosen browser
- start Streamlit
- optionally open `chess.com`
- print actionable errors if dependencies are missing

- [ ] **Step 3: Run syntax verification**

Run:

```bash
./venv/bin/python -m compileall launcher.py browser_support.py
```

Expected:

- PASS

## Task 3: Unify Browser Handling

**Files:**
- Modify: `board_locator.py`
- Modify: `runner.py`
- Modify: `config.py`

- [ ] **Step 1: Update config/browser logic**

Make browser path resolution consistent across runtime modules.

- [ ] **Step 2: Update board locator**

Ensure locator uses the same chosen browser metadata as the launcher.

- [ ] **Step 3: Update runner**

Make `runner.py` consume browser-selection helpers rather than raw path assumptions.

- [ ] **Step 4: Run tests**

Run:

```bash
./venv/bin/pytest tests/test_browser_support.py tests/test_board_locator.py -q
```

Expected:

- PASS

## Task 4: Update Packaging Scripts

**Files:**
- Modify: `packaging/build-macos.sh`
- Modify: `packaging/build-windows.bat`

- [ ] **Step 1: Change packaging target**

Build `launcher.py` rather than `app.py`.

- [ ] **Step 2: Include required data files**

Ensure PyInstaller bundles:

- assets
- runtime data directory creation
- needed Python modules

- [ ] **Step 3: Add macOS build invocation verification**

Run:

```bash
bash packaging/build-macos.sh
```

Expected:

- produces a `.app` bundle under `dist/`

## Task 5: Update Documentation and Verify

**Files:**
- Modify: `readme.md`

- [ ] **Step 1: Document packaged behavior**

Document:

- launcher role
- Chrome/Brave support
- macOS `.app` path
- Windows `.exe` path
- remaining permission requirements

- [ ] **Step 2: Run full checks**

Run:

```bash
./venv/bin/pytest tests/test_config.py tests/test_database.py tests/test_board_locator.py tests/test_browser_support.py -q
./venv/bin/python -m compileall launcher.py browser_support.py board_locator.py runner.py config.py
```

Expected:

- all tests pass
- compile checks pass

- [ ] **Step 3: Manual macOS verification**

Run the built launcher artifact and confirm:

- dashboard starts
- browser selection works
- `chess.com` opens in supported browser
