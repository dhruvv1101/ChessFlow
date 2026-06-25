import os
import shutil
from dataclasses import dataclass
from typing import Optional, Tuple


DEFAULT_SCREENSHOT_REGION = (319, 147, 560, 560)
DEFAULT_BROWSER_PATH = "/Applications/Brave Browser.app/Contents/MacOS/Brave Browser"
DEFAULT_STOCKFISH_PATH = "/opt/homebrew/bin/stockfish"
DEFAULT_REFRESH_MS = 5000


def _parse_optional_str(value: Optional[str]) -> Optional[str]:
    if value is None:
        return None
    stripped = value.strip()
    return stripped or None


def _parse_bool(value: Optional[str], default: bool = False) -> bool:
    if value is None:
        return default
    return value.strip().lower() in {"1", "true", "yes", "on"}


def _parse_int(value: Optional[str], default: int) -> int:
    if value is None:
        return default
    try:
        return int(value)
    except ValueError:
        return default


def _parse_region(value: Optional[str]) -> Tuple[int, int, int, int]:
    if not value:
        return DEFAULT_SCREENSHOT_REGION

    parts = [part.strip() for part in value.split(",")]
    if len(parts) != 4:
        return DEFAULT_SCREENSHOT_REGION

    try:
        return tuple(int(part) for part in parts)
    except ValueError:
        return DEFAULT_SCREENSHOT_REGION


@dataclass(frozen=True)
class Settings:
    disable_automation: bool
    screenshot_region: Tuple[int, int, int, int]
    screenshot_region_override: Optional[Tuple[int, int, int, int]]
    stockfish_path: str
    browser_path: str
    preferred_browser: Optional[str]
    streamlit_refresh_ms: int


settings = Settings(
    disable_automation=_parse_bool(os.getenv("CHESSFLOW_DISABLE_AUTOMATION")),
    screenshot_region=_parse_region(os.getenv("CHESSFLOW_SCREENSHOT_REGION")),
    screenshot_region_override=(
        _parse_region(os.getenv("CHESSFLOW_SCREENSHOT_REGION"))
        if os.getenv("CHESSFLOW_SCREENSHOT_REGION")
        else None
    ),
    stockfish_path=_parse_optional_str(os.getenv("CHESSFLOW_STOCKFISH_PATH")) or DEFAULT_STOCKFISH_PATH,
    browser_path=os.getenv("CHESSFLOW_BROWSER_PATH", DEFAULT_BROWSER_PATH),
    preferred_browser=os.getenv("CHESSFLOW_BROWSER_NAME"),
    streamlit_refresh_ms=_parse_int(
        os.getenv("CHESSFLOW_STREAMLIT_REFRESH_MS"), DEFAULT_REFRESH_MS
    ),
)


def resolve_stockfish_path() -> Optional[str]:
    configured = _parse_optional_str(settings.stockfish_path)
    if configured and os.path.exists(configured):
        return configured

    discovered = shutil.which("stockfish")
    if discovered:
        return discovered

    return None
