# ChessFlow Board Region Detection Design

## Goal

Remove the hardcoded screenshot capture region for `chess.com` and replace it with a faster, more reliable board-region discovery flow that:

- finds the chessboard through Selenium DOM inspection
- computes absolute screen coordinates once up front
- caches the computed region for later screenshot capture
- avoids repeated board lookup during gesture-triggered screenshots

## Scope

This design is intentionally limited to `chess.com`.

It does not attempt to solve:

- multi-site support
- OpenCV fallback board detection
- full user-facing calibration UI

Those can be added later if needed.

## Current Problem

`screen_shot.py` currently captures a hardcoded region from `config.settings.screenshot_region`. That makes the project brittle because the board position depends on:

- screen size
- browser window size
- browser chrome height
- page layout changes
- zoom level

The result is that the app only works reliably on a single machine layout.

## Proposed Architecture

Introduce a new `board_locator.py` module that is responsible for finding and caching the `chess.com` board region.

### New Flow

1. `runner.py` opens `chess.com`.
2. `runner.py` calls the locator immediately after launch.
3. `board_locator.py` attaches to the page with Selenium, locates the board element, and reads its DOM bounding box.
4. The locator converts browser-relative rectangle data into absolute screen coordinates.
5. The locator validates the region and saves it into `data/board_region.json`.
6. `screen_shot.py` reads that cached region and captures the board directly with `pyautogui`.
7. If the cached region is missing or invalid, `screen_shot.py` re-runs the locator once before failing.

## Module Responsibilities

### `board_locator.py`

Owns all board detection and caching logic.

Responsibilities:

- launch or attach to Selenium WebDriver
- wait for the `chess.com` board element
- collect DOM rect and browser window position
- convert to screen-space region
- validate width, height, and on-screen boundaries
- save and load `data/board_region.json`

### `runner.py`

Responsibilities:

- open `chess.com`
- invoke the locator after browser launch
- surface clear messages if board discovery fails

### `screen_shot.py`

Responsibilities:

- read cached board region
- fall back to locator refresh if cache is missing
- perform screenshot capture using the cached region

### `config.py`

Responsibilities:

- continue supporting `CHESSFLOW_SCREENSHOT_REGION` as a manual override or emergency fallback
- expose any optional region-cache behavior flags if needed later

## Data Contract

New file:

- `data/board_region.json`

Shape:

```json
{
  "source": "selenium_dom",
  "url": "https://www.chess.com/play/online",
  "region": [left, top, width, height],
  "timestamp": 1761270000
}
```

## Selector Strategy

The locator should search for a stable `chess.com` board element using a short ordered selector list rather than a single brittle selector.

Example strategy:

1. preferred board selectors
2. first visible matching node
3. validate square-like geometry

The implementation should keep selectors centralized in one place so maintenance is easy if `chess.com` changes markup.

## Coordinate Conversion

The tricky part is converting the DOM rectangle into a screen capture region.

The locator should combine:

- element rect from JavaScript or Selenium
- browser window position from WebDriver
- viewport offsets such as `window.screenX`, `window.screenY`, `window.outerHeight`, `window.innerHeight`

The implementation should explicitly calculate:

- page/viewport rect
- browser chrome top offset
- final absolute screen region

This is the highest-risk part of the feature and needs manual verification on a real machine.

## Failure Handling

If detection fails, the system should fail clearly and early.

Error cases:

- browser could not be launched
- page did not load `chess.com`
- board element not found
- computed region is invalid
- cached region file is malformed

Behavior:

- write an actionable runtime error into `data/chess_analysis.json`
- do not silently capture the wrong part of the screen
- only use manual configured region if an explicit override is present

## Testing Strategy

Automated tests:

- region cache read/write
- selector/rect normalization helpers
- invalid region rejection
- cached-region fallback behavior

Manual verification:

- launch `runner.py`
- confirm `data/board_region.json` is created
- capture a screenshot and verify the image contains only the board
- resize browser window and confirm re-detection or clear failure behavior

## Tradeoffs

### Why DOM-first

Pros:

- most reliable for `chess.com`
- low latency after initial discovery
- avoids image heuristics

Cons:

- depends on site DOM structure
- requires browser geometry conversion

### Why cache the region

Pros:

- no repeated Selenium lookup during gameplay
- lower latency on screenshot trigger
- simpler screenshot path

Cons:

- cached coordinates can become stale after a window move or resize

This is acceptable for the first implementation because stale-cache recovery can be handled by refresh-on-miss and future invalidation hooks.

## Success Criteria

- no default hardcoded board region is needed for normal `chess.com` use
- board region is discovered automatically after browser launch
- screenshot capture uses cached detected coordinates
- failures are explicit instead of silent
- existing hosted/demo mode remains intact
