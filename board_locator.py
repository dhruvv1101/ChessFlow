import json
import os
import subprocess
import time
from pathlib import Path
from typing import Optional, Tuple

import browser_support
from selenium import webdriver
from selenium.common.exceptions import TimeoutException, WebDriverException
from selenium.webdriver.support.ui import WebDriverWait

import config


DEFAULT_BOARD_REGION_FILE = Path("data/board_region.json")
DEFAULT_CHESS_URL = "https://www.chess.com/play/online"
BOARD_SELECTORS = (
    '[data-cy="board"]',
    ".board",
    ".wc-chess-board",
    "chess-board",
)


def normalize_region(rect: dict) -> Tuple[int, int, int, int]:
    return (
        round(rect["left"]),
        round(rect["top"]),
        round(rect["width"]),
        round(rect["height"]),
    )


def validate_region(region: Tuple[int, int, int, int]) -> bool:
    left, top, width, height = region
    return left > 0 and top >= 0 and width > 0 and height > 0


def save_board_region(
    region: Tuple[int, int, int, int],
    cache_file: Path = DEFAULT_BOARD_REGION_FILE,
    url: str = "https://www.chess.com/play/online",
    browser_app_name: Optional[str] = None,
) -> dict:
    cache_file.parent.mkdir(parents=True, exist_ok=True)
    payload = {
        "source": "selenium_dom",
        "url": url,
        "region": list(region),
        "timestamp": int(time.time()),
    }
    if browser_app_name:
        payload["browser_app_name"] = browser_app_name
    cache_file.write_text(json.dumps(payload, indent=2))
    return payload


def load_board_region(
    cache_file: Path = DEFAULT_BOARD_REGION_FILE,
) -> Optional[dict]:
    if not cache_file.exists():
        return None

    try:
        payload = json.loads(cache_file.read_text())
    except json.JSONDecodeError:
        return None

    region = payload.get("region")
    if not isinstance(region, list) or len(region) != 4:
        return None

    normalized_region = tuple(region)
    if not validate_region(normalized_region):
        return None

    payload["region"] = normalized_region
    return payload


def resolve_capture_region(
    cache_file: Path = DEFAULT_BOARD_REGION_FILE,
    fallback_region: Optional[Tuple[int, int, int, int]] = None,
) -> Optional[Tuple[int, int, int, int]]:
    cached = load_board_region(cache_file)
    if cached:
        return cached["region"]

    if fallback_region and validate_region(fallback_region):
        return fallback_region

    return None


def build_driver(detach: bool = False) -> webdriver.Chrome:
    options = webdriver.ChromeOptions()
    browser = browser_support.detect_browser(config.settings.browser_path)
    if browser and Path(browser["path"]).exists():
        options.binary_location = browser["path"]
    if detach:
        options.add_experimental_option("detach", True)
    return webdriver.Chrome(options=options)


def get_browser_app_name(browser_name: Optional[str] = None) -> Optional[str]:
    browser_path = Path(config.settings.browser_path)
    if browser_path.exists():
        for part in browser_path.parts:
            if part.endswith(".app"):
                return part[:-4]
    if browser_name and "chrome" in browser_name.lower():
        return "Google Chrome"
    return "Google Chrome"


def focus_browser_window(cache_file: Path = DEFAULT_BOARD_REGION_FILE) -> None:
    cached = load_board_region(cache_file)
    app_name = None
    if cached:
        app_name = cached.get("browser_app_name")
    app_name = app_name or get_browser_app_name()
    if not app_name:
        return

    subprocess.run(
        ["osascript", "-e", f'tell application "{app_name}" to activate'],
        check=False,
        capture_output=True,
        text=True,
    )


def compute_screen_region(element_rect: dict, window_metrics: dict) -> Tuple[int, int, int, int]:
    chrome_top = window_metrics["outerHeight"] - window_metrics["innerHeight"]
    device_pixel_ratio = window_metrics.get("devicePixelRatio", 1) or 1
    return normalize_region(
        {
            "left": (window_metrics["screenX"] + element_rect["left"]) * device_pixel_ratio,
            "top": (window_metrics["screenY"] + chrome_top + element_rect["top"])
            * device_pixel_ratio,
            "width": element_rect["width"] * device_pixel_ratio,
            "height": element_rect["height"] * device_pixel_ratio,
        }
    )


def detect_board_region(driver: webdriver.Chrome) -> Tuple[Tuple[int, int, int, int], str]:
    selector_list = list(BOARD_SELECTORS)

    def board_payload(current_driver: webdriver.Chrome):
        script = """
        const selectors = arguments[0];
        for (const selector of selectors) {
          const node = document.querySelector(selector);
          if (!node) continue;
          const rect = node.getBoundingClientRect();
          if (rect.width > 100 && rect.height > 100) {
            return {
              selector,
              rect: {
                left: rect.left,
                top: rect.top,
                width: rect.width,
                height: rect.height
              },
              metrics: {
                screenX: window.screenX,
                screenY: window.screenY,
                outerHeight: window.outerHeight,
                innerHeight: window.innerHeight,
                devicePixelRatio: window.devicePixelRatio || 1
              },
              url: window.location.href
            };
          }
        }
        return null;
        """
        return current_driver.execute_script(script, selector_list)

    try:
        payload = WebDriverWait(driver, 20).until(board_payload)
    except TimeoutException as exc:
        raise RuntimeError("Could not find the chess.com board element in the page.") from exc

    if "chess.com" not in payload["url"]:
        raise RuntimeError(f"Unexpected page URL for board detection: {payload['url']}")

    region = compute_screen_region(payload["rect"], payload["metrics"])
    if not validate_region(region):
        raise RuntimeError(f"Computed invalid board region: {region}")

    return region, payload["url"]


def detect_and_cache_board_region(
    cache_file: Path = DEFAULT_BOARD_REGION_FILE,
    driver: Optional[webdriver.Chrome] = None,
    launch_url: str = DEFAULT_CHESS_URL,
    detach: bool = False,
) -> dict:
    owned_driver = driver is None
    current_driver = driver or build_driver(detach=detach)
    try:
        if owned_driver:
            current_driver.get(launch_url)
            time.sleep(2)

        region, url = detect_board_region(current_driver)
        browser_name = current_driver.capabilities.get("browserName", "")
        browser_app_name = get_browser_app_name(browser_name)
        return save_board_region(
            region, cache_file=cache_file, url=url, browser_app_name=browser_app_name
        )
    except WebDriverException as exc:
        raise RuntimeError(
            "Selenium could not open or control the browser. Check ChromeDriver and browser installation."
        ) from exc
    finally:
        if owned_driver:
            current_driver.quit()
