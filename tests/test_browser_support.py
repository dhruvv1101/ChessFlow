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
