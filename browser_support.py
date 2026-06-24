import os
from pathlib import Path
from typing import Iterable, List, Optional


MAC_BROWSER_CANDIDATES = [
    {
        "name": "Google Chrome",
        "app_name": "Google Chrome",
        "path": "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
    },
    {
        "name": "Brave Browser",
        "app_name": "Brave Browser",
        "path": "/Applications/Brave Browser.app/Contents/MacOS/Brave Browser",
    },
]

WINDOWS_BROWSER_CANDIDATES = [
    {
        "name": "Google Chrome",
        "app_name": "Google Chrome",
        "path": r"C:\Program Files\Google\Chrome\Application\chrome.exe",
    },
    {
        "name": "Brave Browser",
        "app_name": "Brave Browser",
        "path": r"C:\Program Files\BraveSoftware\Brave-Browser\Application\brave.exe",
    },
]


def candidate_browsers() -> List[dict]:
    if os.name == "nt":
        return WINDOWS_BROWSER_CANDIDATES
    return MAC_BROWSER_CANDIDATES


def pick_browser(
    override_path: Optional[str],
    existing_paths: Optional[Iterable[str]] = None,
) -> Optional[dict]:
    if override_path:
        override = Path(override_path)
        return {
            "name": override.stem or override.name,
            "app_name": override.stem or override.name,
            "path": str(override),
        }

    available = set(existing_paths) if existing_paths is not None else None
    for browser in candidate_browsers():
        browser_path = browser["path"]
        if available is not None:
            if browser_path in available:
                return browser
        elif Path(browser_path).exists():
            return browser

    return None


def detect_browser(override_path: Optional[str] = None) -> Optional[dict]:
    return pick_browser(override_path=override_path, existing_paths=None)


def browser_env(browser: Optional[dict]) -> dict:
    if not browser:
        return {}

    return {
        "CHESSFLOW_BROWSER_PATH": browser["path"],
        "CHESSFLOW_BROWSER_NAME": browser["name"],
        "CHESSFLOW_BROWSER_APP_NAME": browser["app_name"],
    }
