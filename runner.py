import time

import board_locator
import browser_support
import config


def main():
    if config.settings.disable_automation:
        print("Automation is disabled. Skipping browser launch.")
        return

    browser = browser_support.detect_browser(config.settings.browser_path)
    if not browser:
        raise RuntimeError("No supported browser found. Install Google Chrome or Brave Browser.")

    driver = board_locator.build_driver(detach=True)
    try:
        driver.get(board_locator.DEFAULT_CHESS_URL)
        time.sleep(3)
        payload = board_locator.detect_and_cache_board_region(
            cache_file=board_locator.DEFAULT_BOARD_REGION_FILE,
            driver=driver,
            detach=True,
        )
        print(f"Board region cached: {payload['region']}")
    finally:
        driver.quit()


if __name__ == "__main__":
    main()
