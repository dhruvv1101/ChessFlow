from pathlib import Path

import board_locator


def test_save_and_load_board_region(tmp_path):
    cache_file = tmp_path / "board_region.json"
    region = (10, 20, 300, 300)

    board_locator.save_board_region(region, cache_file, "https://www.chess.com/play/online")

    payload = board_locator.load_board_region(cache_file)

    assert payload is not None
    assert payload["region"] == region


def test_load_invalid_board_region_returns_none(tmp_path):
    cache_file = tmp_path / "board_region.json"
    cache_file.write_text('{"region": [1, 2, 3]}')

    assert board_locator.load_board_region(cache_file) is None


def test_validate_region_rejects_non_positive_values():
    assert board_locator.validate_region((0, 10, 200, 200)) is False
    assert board_locator.validate_region((10, -1, 200, 200)) is False
    assert board_locator.validate_region((10, 10, 0, 200)) is False


def test_normalize_region_converts_float_rect():
    rect = {"left": 12.4, "top": 14.6, "width": 401.2, "height": 399.8}

    assert board_locator.normalize_region(rect) == (12, 15, 401, 400)


def test_resolve_capture_region_prefers_cached_region(tmp_path):
    cache_file = tmp_path / "board_region.json"
    board_locator.save_board_region(
        (10, 20, 300, 300), cache_file, "https://www.chess.com/play/online"
    )

    region = board_locator.resolve_capture_region(cache_file, fallback_region=(1, 2, 3, 4))

    assert region == (10, 20, 300, 300)


def test_compute_screen_region_adds_browser_chrome_offset():
    element_rect = {"left": 100, "top": 200, "width": 300, "height": 300}
    window_metrics = {
        "screenX": 10,
        "screenY": 20,
        "outerHeight": 900,
        "innerHeight": 800,
        "devicePixelRatio": 1,
    }

    region = board_locator.compute_screen_region(element_rect, window_metrics)

    assert region == (110, 320, 300, 300)


def test_compute_screen_region_scales_for_device_pixel_ratio():
    element_rect = {"left": 100, "top": 200, "width": 300, "height": 300}
    window_metrics = {
        "screenX": 10,
        "screenY": 20,
        "outerHeight": 900,
        "innerHeight": 800,
        "devicePixelRatio": 2,
    }

    region = board_locator.compute_screen_region(element_rect, window_metrics)

    assert region == (220, 640, 600, 600)
