import os
import re
import io
import numpy as np
import unicodedata
from PIL import Image
import pytesseract
import chess
import chess.pgn
import chess.engine
from stockfish import Stockfish

# --------- Config ---------
MOVES_DIR = "assets/moves"
TESSERACT_CONFIG = "--psm 6"  

# --------- SAN detection ---------
SAN_FULL = re.compile(
    r"""^(
        (O-O(-O)?)                               # Castling (O-O or O-O-O)
        |                                       
        ([KQRBN]?                                # Optional piece
        [a-h]?[1-8]?                             # Optional disambiguator
        x?[a-h][1-8]                             # Capture or normal square
        (=?[QRBN])?                              # Optional promotion
        [+#]?                                    # Optional check/checkmate
        )
    )$""", re.VERBOSE
)

# Matches move numbers like "1." or "23..."
MOVE_NUMBER = re.compile(r"^\d+\.+$")

def clean_word(s: str) -> str:
    if not s:
        return ""
    s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode("ascii")
    s = s.strip()
    s = s.replace("0-0-0", "O-O-O").replace("0-0", "O-O")
    s = s.replace("O-0-0", "O-O-O").replace("O-0", "O-O")
    return s.rstrip(".:,;")

def is_san(token: str) -> bool:
    if not token or MOVE_NUMBER.fullmatch(token):
        return False
    return SAN_FULL.fullmatch(token) is not None

def numeric_key(fname: str) -> int:
    m = re.search(r'(\d+)', fname)
    return int(m.group(1)) if m else 0

def process_screenshot(path: str):
    print(f'\n=== Processing {path} ===')
    img = Image.open(path)
    W, H = img.size

    data = pytesseract.image_to_data(img, output_type=pytesseract.Output.DICT, config=TESSERACT_CONFIG)
    left_words, right_words = [], []

    for i in range(len(data["text"])):
        text = data["text"][i]
        if not text.strip():
            continue
        t = clean_word(text)
        if not t or MOVE_NUMBER.fullmatch(t):
            continue

        cx = data["left"][i] + data["width"][i] / 2.0
        if cx < W / 2.0:
            left_words.append((data["top"][i], data["left"][i], t))
        else:
            right_words.append((data["top"][i], data["left"][i], t))

    left_words.sort(key=lambda k: (k[0], k[1]))
    right_words.sort(key=lambda k: (k[0], k[1]))

    white_moves = [t for (_, _, t) in left_words if is_san(t)]
    black_moves = [t for (_, _, t) in right_words if is_san(t)]

    print("White (this screenshot):", " ".join(white_moves))
    print("Black (this screenshot):", " ".join(black_moves))
    return white_moves, black_moves

def build_all_white_black(moves_dir: str = MOVES_DIR):
    white_all, black_all = [], []
    files = [f for f in os.listdir(moves_dir) if f.lower().endswith((".png", ".jpg", ".jpeg"))]
    files.sort(key=numeric_key)

    for fname in files:
        w, b = process_screenshot(os.path.join(moves_dir, fname))
        white_all.extend(w)
        black_all.extend(b)
    return white_all, black_all

def build_pgn_from_moves(white_moves, black_moves):
    """
    Merge white + black moves into PGN format without OpenAI.
    """
    pgn = []
    move_number = 1
    i = 0
    j = 0

    while i < len(white_moves) or j < len(black_moves):
        line = f"{move_number}."
        if i < len(white_moves):
            line += f" {white_moves[i]}"
            i += 1
        if j < len(black_moves):
            line += f" {black_moves[j]}"
            j += 1
        pgn.append(line)
        move_number += 1

    return " ".join(pgn)

def pgn_to_fen(pgn_str: str):
    game = chess.pgn.read_game(io.StringIO(pgn_str))
    if game is None:
        raise ValueError("PGN parsing failed.")
    board = chess.Board()
    for mv in game.mainline_moves():
        board.push(mv)
    return board.fen(), game

if __name__ == "__main__":
    white_all, black_all = build_all_white_black(MOVES_DIR)
    print("\n=== Combined White Moves ===\n", white_all)
    print("\n=== Combined Black Moves ===\n", black_all)

    pgn_str = build_pgn_from_moves(white_all, black_all)
    print("\n=== Generated PGN ===")
    print(pgn_str)

    try:
        fen, game = pgn_to_fen(pgn_str)
        print("\n=== Final FEN ===")
        print(fen)
    except Exception as e:
        print("Error parsing PGN:", e)

board = chess.Board(fen)
print("\nBoard:")
print(board)

stockfish = Stockfish(path="/opt/homebrew/bin/stockfish")

# Optional: set engine parameters (you can tune these)
stockfish.update_engine_parameters({
    "Threads": 2,
    "Hash": 1024,
    "UCI_LimitStrength": False,  # True if you want weaker play
    "UCI_Elo": 1350              # Works only if UCI_LimitStrength = True
})
stockfish.set_fen_position(fen)

# Get best move
best_move = stockfish.get_best_move()
print("Best Move:", best_move)

# Get evaluation
evaluation = stockfish.get_evaluation()
print("Evaluation:", evaluation)
