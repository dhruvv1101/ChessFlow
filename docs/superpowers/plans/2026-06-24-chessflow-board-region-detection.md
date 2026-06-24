# ChessFlow Board Region Detection Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Automatically detect and cache the `chess.com` board region so screenshots no longer depend on a fixed hardcoded capture box.

**Architecture:** Add a `board_locator.py` module that computes the board region from Selenium DOM data, saves it to `data/board_region.json`, and lets `screen_shot.py` reuse the cached region. Trigger discovery from `runner.py` so the expensive lookup happens before gameplay capture.

**Tech Stack:** Python, Selenium, PyAutoGUI, Streamlit, JSON, pytest

---

## File Map

- Create: `board_locator.py`
- Create: `tests/test_board_locator.py`
- Modify: `runner.py`
- Modify: `screen_shot.py`
- Modify: `config.py`
- Modify: `readme.md`

## Task 1: Add Region Cache Tests

**Files:**
- Create: `tests/test_board_locator.py`
- Modify: `tests/conftest.py` only if import setup changes are needed

- [ ] **Step 1: Write the failing tests**

```python
from pathlib import Path

import board_locator


def test_save_and_load_board_region(tmp_path):
    cache_file = tmp_path / "board_region.json"
    region = (10, 20, 300, 300)

    board_locator.save_board_region(region, cache_file, "https://www.chess.com/play/online")

    payload = board_locator.load_board_region(cache_file)

    assert payload["region"] == region


def test_load_invalid_board_region_returns_none(tmp_path):
    cache_file = tmp_path / "board_region.json"
    cache_file.write_text('{"region": [1, 2, 3]}')

    assert board_locator.load_board_region(cache_file) is None


def test_validate_region_rejects_non_positive_values():
    assert board_locator.validate_region((0, 10, 200, 200)) is False
```

- [ ] **Step 2: Run test to verify it fails**

Run:

```bash
./venv/bin/pytest tests/test_board_locator.py -q
```

Expected:

- FAIL with `ModuleNotFoundError: No module named 'board_locator'`

- [ ] **Step 3: Write minimal implementation**

Create the module with:

```python
def validate_region(region):
    left, top, width, height = region
    return left >= 0 and top >= 0 and width > 0 and height > 0
```

plus save/load helpers.

- [ ] **Step 4: Run test to verify it passes**

Run:

```bash
./venv/bin/pytest tests/test_board_locator.py -q
```

Expected:

- PASS

## Task 2: Implement Selenium DOM Region Discovery

**Files:**
- Create: `board_locator.py`
- Test: `tests/test_board_locator.py`

- [ ] **Step 1: Add a failing selector/normalization test**

```python
def test_normalize_region_converts_float_rect():
    rect = {"left": 12.4, "top": 14.6, "width": 401.2, "height": 399.8}

    assert board_locator.normalize_region(rect) == (12, 15, 401, 400)
```

- [ ] **Step 2: Run test to verify it fails**

Run:

```bash
./venv/bin/pytest tests/test_board_locator.py::test_normalize_region_converts_float_rect -q
```

Expected:

- FAIL with `AttributeError` for missing `normalize_region`

- [ ] **Step 3: Implement locator helpers**

Add functions for:

- selector list
- DOM rect normalization
- JSON cache save/load
- absolute region validation

- [ ] **Step 4: Run tests**

Run:

```bash
./venv/bin/pytest tests/test_board_locator.py -q
```

Expected:

- PASS

## Task 3: Integrate Runner With Upfront Detection

**Files:**
- Modify: `runner.py`

- [ ] **Step 1: Add a failing unit test for cache refresh behavior if practical**

If direct unit coverage is too awkward due to browser launch side effects, document manual verification and keep automated coverage in the locator module only.

- [ ] **Step 2: Implement browser launch + locator call**

`runner.py` should:

- open `chess.com`
- wait briefly for page readiness
- call `board_locator.detect_and_cache_board_region()`
- print a clear success or failure message

- [ ] **Step 3: Verify imports and syntax**

Run:

```bash
./venv/bin/python -m compileall runner.py board_locator.py
```

Expected:

- PASS

## Task 4: Make Screenshot Capture Use Cached Region

**Files:**
- Modify: `screen_shot.py`
- Modify: `config.py`

- [ ] **Step 1: Add a failing test for cached-region preference**

```python
def test_resolve_capture_region_prefers_cached_region(tmp_path, monkeypatch):
    cache_file = tmp_path / "board_region.json"
    board_locator.save_board_region((10, 20, 300, 300), cache_file, "https://www.chess.com/play/online")

    region = board_locator.resolve_capture_region(cache_file, fallback_region=(1, 2, 3, 4))

    assert region == (10, 20, 300, 300)
```

- [ ] **Step 2: Run test to verify it fails**

Run:

```bash
./venv/bin/pytest tests/test_board_locator.py::test_resolve_capture_region_prefers_cached_region -q
```

Expected:

- FAIL for missing function

- [ ] **Step 3: Implement region resolution and update screenshot flow**

`screen_shot.py` should:

- load cached region from `data/board_region.json`
- if missing, call `detect_and_cache_board_region()`
- if still missing, optionally use explicit env fallback region
- fail loudly otherwise

- [ ] **Step 4: Run tests**

Run:

```bash
./venv/bin/pytest tests/test_board_locator.py -q
```

Expected:

- PASS

## Task 5: Documentation and Manual Verification

**Files:**
- Modify: `readme.md`

- [ ] **Step 1: Update docs**

Document:

- DOM-based `chess.com` board detection
- cache file at `data/board_region.json`
- fallback behavior
- limitation that browser moves/resizes may require refresh

- [ ] **Step 2: Run full automated checks**

Run:

```bash
./venv/bin/pytest tests/test_config.py tests/test_database.py tests/test_board_locator.py -q
./venv/bin/python -m compileall app.py mouse.py fen_gen.py database.py util.py screen_shot.py runner.py config.py board_locator.py
```

Expected:

- all tests pass
- compileall passes

- [ ] **Step 3: Run manual local verification**

Run:

```bash
./venv/bin/python runner.py
./venv/bin/python screen_shot.py
```

Expected:

- `data/board_region.json` created
- screenshot image contains the chessboard only

