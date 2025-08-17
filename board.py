import pyautogui

# Adjust the region to match the chess.com board on your screen
# region = (left, top, width, height)
pyautogui.sleep(4)
board_region = (197, 145, 685, 685)
board_image = pyautogui.screenshot(region=board_region)
board_image.save("chess_board.png")
