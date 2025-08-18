# from PIL import Image
# import pytesseract
# import re
# import unicodedata
# import chess
# import chess.pgn
# import io
# from stockfish import Stockfish

# # --- load image and OCR ---
# img_path = "assets/screenshot.png"
# img = Image.open(img_path)
# raw_text = pytesseract.image_to_string(img)
# print("OCR Extracted Text:\n", raw_text)

# # --- normalize and clean OCR text ---
# text = unicodedata.normalize("NFKD", raw_text)
# text = text.encode("ascii", "ignore").decode("ascii")   # strips accents like 'é'
# # convert zero-castles to letter-castles
# text = re.sub(r'\b0-0-0\b', "O-O-O", text)
# text = re.sub(r'\b0-0\b', "O-O", text)

# # --- helper to extract SAN tokens from a block of text ---
# san_re = re.compile(r'(?:O-O-O|O-O|[KQBNR]?[a-h]?[1-8]?x?[a-h][1-8](?:=[QRBN])?)')

# def extract_san(block_text):
#     toks = san_re.findall(block_text)
#     # remove stray move-number tokens like "1."
#     toks = [t for t in toks if not re.match(r'^\d+\.$', t)]
#     return toks

# # --- split into blocks by blank lines and find the blocks that contain SAN tokens ---
# blocks = [b.strip() for b in re.split(r'\n\s*\n', text) if b.strip()]
# print(f"\nFound {len(blocks)} text block(s) after splitting by blank line.\n")

# # show blocks for debugging
# for i, b in enumerate(blocks):
#     print(f"--- Block {i} ---\n{b}\n")

# # find first two blocks that contain SAN tokens
# block_sans = [(i, extract_san(b)) for i, b in enumerate(blocks)]
# valid_blocks = [(i, toks) for (i, toks) in block_sans if toks]

# moves = []
# if len(valid_blocks) >= 2:
#     # assume first SAN-containing block = White column, second = Black column
#     w_idx, white_tok = valid_blocks[0]
#     b_idx, black_tok = valid_blocks[1]
#     print("\nWhite column tokens:", white_tok)
#     print("Black column tokens:", black_tok)

#     # interleave: white[0], black[0], white[1], black[1], ...
#     for i in range(max(len(white_tok), len(black_tok))):
#         if i < len(white_tok):
#             moves.append(white_tok[i])
#         if i < len(black_tok):
#             moves.append(black_tok[i])

# else:
#     # fallback: treat OCR text as single stream and extract SAN tokens in order
#     moves = extract_san(text)
#     print("\nFallback (single-stream SAN tokens):", moves)

# print("\nMoves found:", moves)

# # --- build PGN from moves ---
# pgn = ""
# for i in range(0, len(moves), 2):
#     move_white = moves[i]
#     move_black = moves[i+1] if i+1 < len(moves) else ""
#     pgn += f"{i//2 + 1}. {move_white} {move_black} "
# print("\nGenerated PGN:\n", pgn)

# # --- parse PGN with python-chess ---
# pgn_io = io.StringIO(pgn)
# game = chess.pgn.read_game(pgn_io)
# if game is None:
#     raise ValueError("PGN parsing failed. Check OCR output / parsing logic.")

# board = game.end().board()
# print("\nFinal Board from PGN:")
# print(board)

# # --- stockfish analysis (adjust your path if needed) ---
# stockfish = Stockfish(path="/opt/homebrew/bin/stockfish")   # change if needed
# stockfish.update_engine_parameters({"Threads": 2, "Hash": 1024})
# stockfish.set_fen_position(board.fen())

# best_move = stockfish.get_best_move()
# evaluation = stockfish.get_evaluation()

# print("\nStockfish Analysis:")
# print("Best Move:", best_move)
# print("Evaluation:", evaluation)

# if best_move:
#     move = chess.Move.from_uci(best_move)
#     board.push(move)
#     print("\nBoard after best move:")
#     print(board)

