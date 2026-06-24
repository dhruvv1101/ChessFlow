import importlib
import os


def load_config(monkeypatch, **env):
    for key in [
        "CHESSFLOW_DISABLE_AUTOMATION",
        "CHESSFLOW_SCREENSHOT_REGION",
        "CHESSFLOW_STOCKFISH_PATH",
        "CHESSFLOW_BROWSER_PATH",
        "CHESSFLOW_STREAMLIT_REFRESH_MS",
    ]:
        monkeypatch.delenv(key, raising=False)

    for key, value in env.items():
        monkeypatch.setenv(key, value)

    import config

    return importlib.reload(config)


def test_disable_automation_env_flag(monkeypatch):
    config = load_config(monkeypatch, CHESSFLOW_DISABLE_AUTOMATION="true")

    assert config.settings.disable_automation is True


def test_region_parses_from_env(monkeypatch):
    config = load_config(monkeypatch, CHESSFLOW_SCREENSHOT_REGION="10,20,30,40")

    assert config.settings.screenshot_region == (10, 20, 30, 40)


def test_invalid_region_falls_back_to_default(monkeypatch):
    config = load_config(monkeypatch, CHESSFLOW_SCREENSHOT_REGION="bad-value")

    assert config.settings.screenshot_region == config.DEFAULT_SCREENSHOT_REGION
