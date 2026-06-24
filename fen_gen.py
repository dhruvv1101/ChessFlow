import json
import os
import time
from pathlib import Path

import chess
from selenium import webdriver
from selenium.webdriver.common.by import By
from stockfish import Stockfish

import config


DATA_DIR = Path("data")
MOVES_DIR = Path("assets/moves")
LATEST_SCREEN_FILE = DATA_DIR / "latest_screen.json"
OUTPUT_FILE = DATA_DIR / "chess_analysis.json"
READY_FILE = DATA_DIR / "ready.flag"
OCR_URL = "https://helpman.komtera.lt/chessocr/"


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
        OUTPUT_FILE.write_text(json.dumps(results, indent=4))
        READY_FILE.write_text("ready")
        print(f"✅ Results saved to {OUTPUT_FILE}")
    except Exception as exc:
        write_error(str(exc))
        print(f"❌ Analysis failed: {exc}")


if __name__ == "__main__":
    main()
