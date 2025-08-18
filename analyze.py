import pyautogui as pag
import chess
import chess.engine
import pyperclip
from stockfish import Stockfish

pag.FAILSAFE = False
pag.moveTo(0, 0)
pag.sleep(3)
pag.hotkey('command','space')
pag.sleep(4)
pag.write('brave')
pag.sleep(4)
pag.press('enter') 
pag.sleep(4)
pag.hotkey('command','t')
pag.sleep(4)

pag.write('https://helpman.komtera.lt/chessocr/')
pag.press('enter')
pag.sleep(4)
pag.moveTo(456,415)
pag.click()
pag.sleep(4)
pag.moveTo(787,387)
pag.click()
pag.sleep(4)
pag.moveTo(1026,645)
pag.click()
pag.sleep(2)
pag.moveTo(974,563)
pag.sleep(6)
pag.click()
#   # to read from clipboard

fen = pyperclip.paste().strip()

print("Using FEN from clipboard:", fen)

# Initialize python-chess board
board = chess.Board(fen)
print("\nBoard:")
print(board)

stockfish = Stockfish(path="/opt/homebrew/bin/stockfish")

# Optional: set engine parameters (you can tune these)
stockfish.update_engine_parameters({
    "Threads": 20,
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