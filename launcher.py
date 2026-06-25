import os
import subprocess
import sys
import time
import webbrowser
from pathlib import Path
from typing import Optional

import browser_support
import config


ROOT = Path(__file__).resolve().parent
STREAMLIT_URL = "http://127.0.0.1:8501"


def project_python() -> Optional[Path]:
    candidates = [
        ROOT / "venv" / "bin" / "python",
        ROOT / "venv" / "Scripts" / "python.exe",
    ]
    for candidate in candidates:
        if candidate.exists():
            return candidate
    return None


def ensure_project_interpreter() -> None:
    venv_python = project_python()
    if not venv_python:
        return

    current = Path(sys.executable)
    target = venv_python
    if current == target:
        return

    os.execv(str(target), [str(target), str(ROOT / "launcher.py"), *sys.argv[1:]])


def ensure_runtime_dirs() -> None:
    (ROOT / "data").mkdir(exist_ok=True)
    (ROOT / "assets" / "moves").mkdir(parents=True, exist_ok=True)


def detect_runtime_browser() -> dict:
    browser = browser_support.detect_browser(config.settings.browser_path)
    if not browser:
        raise RuntimeError("No supported browser found. Install Google Chrome or Brave Browser.")
    return browser


def ensure_stockfish() -> None:
    stockfish_path = config.resolve_stockfish_path()
    if not stockfish_path or not Path(stockfish_path).exists():
        raise RuntimeError(
            "Stockfish was not found. Install it with `brew install stockfish` or set "
            "`CHESSFLOW_STOCKFISH_PATH` to the full binary path."
        )


def start_streamlit(extra_env: dict) -> subprocess.Popen:
    env = os.environ.copy()
    env.update(extra_env)
    return subprocess.Popen(
        [
            sys.executable,
            "-m",
            "streamlit",
            "run",
            "app.py",
            "--server.address",
            "127.0.0.1",
            "--server.port",
            "8501",
        ],
        cwd=str(ROOT),
        env=env,
    )


def start_automation(extra_env: dict) -> subprocess.Popen:
    env = os.environ.copy()
    env.update(extra_env)
    env["CHESSFLOW_SKIP_STREAMLIT"] = "1"
    return subprocess.Popen([sys.executable, "mouse.py"], cwd=str(ROOT), env=env)


def open_dashboard() -> None:
    webbrowser.open(STREAMLIT_URL)


def main() -> None:
    ensure_project_interpreter()
    ensure_runtime_dirs()
    browser = detect_runtime_browser()
    browser_env = browser_support.browser_env(browser)
    ensure_stockfish()

    streamlit_process = start_streamlit(browser_env)
    time.sleep(3)
    open_dashboard()

    if not config.settings.disable_automation:
        start_automation(browser_env)

    if streamlit_process.poll() is not None:
        raise RuntimeError("Streamlit failed to start.")

    print(f"Launcher started with browser: {browser['name']}")
    print(f"Dashboard URL: {STREAMLIT_URL}")


if __name__ == "__main__":
    main()
