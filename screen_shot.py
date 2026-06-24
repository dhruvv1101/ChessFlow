from pathlib import Path

import board_locator
import config


def main():
    import pyautogui

    save_dir = Path("assets/moves")
    save_dir.mkdir(parents=True, exist_ok=True)

    existing = [
        int(file_path.stem) for file_path in save_dir.iterdir() if file_path.stem.isdigit()
    ]
    next_num = max(existing) + 1 if existing else 1
    save_path = save_dir / f"{next_num}.png"

    pyautogui.sleep(1)
    region = board_locator.resolve_capture_region(
        fallback_region=config.settings.screenshot_region_override
    )
    if region is None:
        board_locator.detect_and_cache_board_region()
        region = board_locator.resolve_capture_region(
            fallback_region=config.settings.screenshot_region_override
        )

    if region is None:
        raise RuntimeError(
            "Unable to determine board region. Launch chess.com first or provide CHESSFLOW_SCREENSHOT_REGION."
        )

    board_locator.focus_browser_window()
    pyautogui.sleep(0.75)
    full_image = pyautogui.screenshot()
    left, top, width, height = region
    board_image = full_image.crop((left, top, left + width, top + height))
    board_image.save(save_path)

    print(f"Screenshot saved at: {save_path}")


if __name__ == "__main__":
    main()
