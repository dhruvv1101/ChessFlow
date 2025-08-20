import pyautogui as pag
import os
os.environ['TF_CPP_MIN_LOG_LEVEL'] = '2'  # only errors

import chess
import pyperclip
from stockfish import Stockfish
import mouse 
# pag.FAILSAFE = False
# pag.sleep(4)
# print(pag.position())
# pag.moveTo(0, 0)
# pag.sleep(3)
# pag.hotkey('command','space')
# pag.sleep(4)
# pag.write('brave')
# pag.sleep(4)
# pag.press('enter') 
# pag.sleep(4)
# pag.hotkey('command','t')
# pag.sleep(4)

# pag.write('https://helpman.komtera.lt/chessocr/')
# pag.press('enter')
# pag.sleep(4)
# pag.moveTo(456,415)
# pag.click()
# pag.sleep(4)
# pag.moveTo(946,279)
# pag.click()
# pag.sleep(4)
# c=mouse.screen_c
# pag.write(f"{c}.png")
# pag.sleep(6)
# pag.moveTo(554,389)
# pag.click()
# pag.sleep(4)
# pag.moveTo(1026,645)
# pag.click()
# pag.sleep(2)
# pag.moveTo(974,563)
# pag.sleep(6)
# pag.click()
# fen = "R2KQBNR/PPP2PPP/2NPB3/4P3/8/2npbp2/ppp1p1pp/r2kqbnr"
# flipped_fen = fen
# fen+= " w - - 0 1"
# print("Using FEN from clipboard:", fen)
# pag.sleep(5)
# flipped_fen+= " b - - 0 1"
# print("Original FEN:", fen)
# print("Flipped FEN:", flipped_fen)


# # --- Initialize board ---
# board = chess.Board(fen)
# print("\nBoard:")
# print(board)

# # --- Stockfish ---
# stockfish = Stockfish(path="/opt/homebrew/bin/stockfish")
# stockfish.update_engine_parameters({
#     "Threads": 4,
#     "Hash": 512,
#     "UCI_LimitStrength": False
# })

# # --- Best moves for side to move (Black in your case) ---
# stockfish.set_fen_position(fen)
# top_moves = stockfish.get_top_moves(3)

# print(f"\nTop 3 moves for {'White' if board.turn else 'Black'}:")
# for i, move in enumerate(top_moves, 1):
#     cp = move.get("Centipawn")
#     mate = move.get("Mate")
#     if mate is not None:
#         score = f"Mate in {mate}"
#     else:
#         score = f"Eval: {cp/100:.2f}"  # convert centipawn to pawn units
#     print(f"{i}. {move['Move']} → {score}")

# # --- Init board from flipped FEN ---
# board = chess.Board(flipped_fen)
# print("\nFlipped Board:")
# print(board)

# # --- Stockfish ---

# stockfish.set_fen_position(flipped_fen)
# top_moves = stockfish.get_top_moves(3)

# print(f"\nTop 3 moves for {'White' if board.turn else 'Black'} (after flip):")
# for i, move in enumerate(top_moves, 1):
#     cp = move.get("Centipawn")
#     mate = move.get("Mate")
#     if mate is not None:
#         score = f"Mate in {mate}"
#     else:
#         score = f"Eval: {cp/100:.2f}"
#     print(f"{i}. {move['Move']} → {score}")
print(mouse.screen_c)