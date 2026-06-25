import json
import os
import shutil
import time
from datetime import datetime, timezone
from pathlib import Path

import chess
from selenium import webdriver
from selenium.webdriver.common.by import By
from stockfish import Stockfish

import config
import database as db


DATA_DIR = Path("data")
HISTORY_DIR = DATA_DIR / "history"
MOVES_DIR = Path("assets/moves")
LATEST_SCREEN_FILE = DATA_DIR / "latest_screen.json"
OUTPUT_FILE = DATA_DIR / "chess_analysis.json"
READY_FILE = DATA_DIR / "ready.flag"
OCR_URL = "https://helpman.komtera.lt/chessocr/"
ACTIVE_USERNAME_ENV = "CHESSFLOW_ACTIVE_USERNAME"


def write_error(message: str) -> None:
    OUTPUT_FILE.write_text(json.dumps({"error": message}, indent=4))
    READY_FILE.write_text("ready")


def get_latest_screen_number() -> int:
    if not LATEST_SCREEN_FILE.exists():
        raise FileNotFoundError("latest_screen.json not found. Capture a screenshot first.")

    data = json.loads(LATEST_SCREEN_FILE.read_text() or "{}")
    screen_number = data.get("screen_c")
    if screen_number is None:
        raise ValueError("latest_screen.json does not contain screen_c.")
    return screen_number


def extract_fen(image_path: Path) -> str:
    options = webdriver.ChromeOptions()
    if config.settings.browser_path and Path(config.settings.browser_path).exists():
        options.binary_location = config.settings.browser_path
    options.add_argument("--headless=new")

    driver = webdriver.Chrome(options=options)
    try:
        driver.get(OCR_URL)
        upload = driver.find_element(By.CSS_SELECTOR, "input[type=file]")
        upload.send_keys(str(image_path.resolve()))
        time.sleep(3)
        fen_box = driver.find_element(By.CSS_SELECTOR, "input[type=text]")
        fen = fen_box.get_attribute("value")
    finally:
        driver.quit()

    if not fen:
        raise ValueError("OCR did not return a FEN string.")
    return fen


def get_top_moves(stockfish: Stockfish, fen: str) -> list:
    chess.Board(fen)
    stockfish.set_fen_position(fen)
    top_moves = stockfish.get_top_moves(3)

    results = []
    for move in top_moves:
        cp = move.get("Centipawn")
        mate = move.get("Mate")
        if mate is not None:
            score = f"Mate in {mate}"
        else:
            score = f"Eval: {cp / 100:.2f}" if cp is not None else "?"
        results.append({"move": move["Move"], "score": score})
    return results


def predict_future_moves(stockfish: Stockfish, fen: str, depth: int = 10) -> list:
    stockfish.set_fen_position(fen)
    moves_sequence = []
    for _ in range(depth):
        best_move = stockfish.get_best_move()
        if not best_move:
            break
        moves_sequence.append(best_move)
        stockfish.make_moves_from_current_position([best_move])
    return moves_sequence


def get_active_username() -> str | None:
    value = os.getenv(ACTIVE_USERNAME_ENV)
    if not value:
        return None
    stripped = value.strip()
    return stripped or None


def build_summary(best_moves: list) -> str:
    if not best_moves:
        return "No best move available"
    best_move = best_moves[0]
    return f"Best move {best_move['move']} ({best_move['score']})"


def persist_history(username: str, image_path: Path, results: dict) -> None:
    user_dir = HISTORY_DIR / username
    user_dir.mkdir(parents=True, exist_ok=True)

    timestamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    target_image = user_dir / f"{timestamp}_{image_path.name}"
    shutil.copy2(image_path, target_image)

    current = results["Current_FEN"]
    flipped = results["Flipped_FEN"]
    db.create_history_entry(
        username=username,
        created_at=datetime.now(timezone.utc).isoformat(),
        screenshot_path=str(target_image),
        current_fen=current["fen"],
        flipped_fen=flipped["fen"],
        current_best_moves=current["best_moves"],
        current_future_moves=current["future_moves"],
        flipped_best_moves=flipped["best_moves"],
        flipped_future_moves=flipped["future_moves"],
        summary=build_summary(current["best_moves"]),
    )


def main() -> None:
    try:
        screen_number = get_latest_screen_number()
        image_path = MOVES_DIR / f"{screen_number}.png"
        if not image_path.exists():
            raise FileNotFoundError(f"Screenshot not found: {image_path}")

        stockfish_path = config.resolve_stockfish_path()
        if not stockfish_path or not Path(stockfish_path).exists():
            raise FileNotFoundError(
                f"Stockfish binary not found at {config.settings.stockfish_path}."
            )

        fen = extract_fen(image_path)
        fen_full = f"{fen} w - - 0 1"
        flipped_fen_full = f"{fen} b - - 0 1"

        stockfish = Stockfish(path=stockfish_path)
        stockfish.update_engine_parameters(
            {"Threads": 4, "Hash": 512, "UCI_LimitStrength": False}
        )

        results = {
            "Current_FEN": {
                "fen": fen_full,
                "best_moves": get_top_moves(stockfish, fen_full),
                "future_moves": predict_future_moves(stockfish, fen_full, depth=10),
            },
            "Flipped_FEN": {
                "fen": flipped_fen_full,
                "best_moves": get_top_moves(stockfish, flipped_fen_full),
                "future_moves": predict_future_moves(stockfish, flipped_fen_full, depth=10),
            },
        }

        history_error = None
        username = get_active_username()
        if username:
            try:
                persist_history(username, image_path, results)
            except Exception as exc:
                history_error = f"History save failed: {exc}"

        if history_error:
            results["warning"] = history_error

        OUTPUT_FILE.write_text(json.dumps(results, indent=4))
        READY_FILE.write_text("ready")
        print(f"✅ Results saved to {OUTPUT_FILE}")
    except Exception as exc:
        write_error(str(exc))
        print(f"❌ Analysis failed: {exc}")


if __name__ == "__main__":
    main()
