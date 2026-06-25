import json
import os
import subprocess
import sys
import time
from pathlib import Path

import cv2
import mediapipe as mp
import numpy as np

import config
import util


DATA_DIR = Path("data")
ANALYSIS_FILE = DATA_DIR / "chess_analysis.json"
LATEST_SCREEN_FILE = DATA_DIR / "latest_screen.json"
READY_FILE = DATA_DIR / "ready.flag"


def is_truthy_env(name: str) -> bool:
    value = os.getenv(name)
    return bool(value and value.strip().lower() in {"1", "true", "yes", "on"})


def write_runtime_error(message: str) -> None:
    ANALYSIS_FILE.write_text(json.dumps({"error": message}, indent=4))
    READY_FILE.write_text("ready")


def reset_data_files() -> None:
    DATA_DIR.mkdir(exist_ok=True)
    ANALYSIS_FILE.write_text("{}")
    LATEST_SCREEN_FILE.write_text("{}")
    if READY_FILE.exists():
        READY_FILE.unlink()


screen_c = 0
last_left_click = 0.0
last_right_click = 0.0
last_screenshot = 0.0
prev_wrist_y = None
fist_triggered = False
pag = None

mp_hands = mp.solutions.hands
hands = mp_hands.Hands(
    static_image_mode=False,
    max_num_hands=1,
    min_detection_confidence=0.7,
    min_tracking_confidence=0.7,
    model_complexity=1,
)
draw = mp.solutions.drawing_utils


def get_pyautogui():
    global pag
    if pag is None:
        import pyautogui

        pyautogui.FAILSAFE = False
        pag = pyautogui
    return pag


def move_mouse(index_finger_tip):
    if index_finger_tip is None:
        return
    pyautogui = get_pyautogui()
    x = int(index_finger_tip.x * pyautogui.size().width)
    y = int(index_finger_tip.y * pyautogui.size().height)
    pyautogui.moveTo(x, y, duration=0.05)


def find_finger_tip(results):
    if results.multi_hand_landmarks:
        hand_landmark = results.multi_hand_landmarks[0]
        return hand_landmark.landmark[mp.solutions.hands.HandLandmark.INDEX_FINGER_TIP]
    return None


def is_left_click(landmark, thumb_index_distance, angle):
    return (
        angle < 50
        and thumb_index_distance > 50
        and util.get_angle(landmark[9], landmark[10], landmark[12]) > 90
    )


def is_right_click(landmark, thumb_index_distance, angle):
    return (
        angle > 90
        and thumb_index_distance > 50
        and util.get_angle(landmark[9], landmark[10], landmark[12]) < 50
    )


def palm_open_screenshot(land_mark):
    global last_screenshot, screen_c

    thumb_pinky_dist = util.get_distance([land_mark[4], land_mark[20]])
    if thumb_pinky_dist is not None and thumb_pinky_dist < 40:
        now = time.time()
        if now - last_screenshot > 4:
            last_screenshot = now
            screen_c += 1
            print(f"Screenshot #{screen_c} taken")
            return True
    return False


def is_palm_closed(land_mark):
    folded = 0
    for tip, base in [(8, 5), (12, 9), (16, 13), (20, 17)]:
        if land_mark[tip][1] > land_mark[base][1]:
            folded += 1
    return folded >= 3


def detect_fist_move_down(land_mark):
    global prev_wrist_y, fist_triggered
    wrist_y = land_mark[0][1]

    if prev_wrist_y is not None:
        delta_y = wrist_y - prev_wrist_y
        if delta_y > 20 and is_palm_closed(land_mark) and not fist_triggered:
            pyautogui = get_pyautogui()
            pyautogui.hotkey("command", "`")
            fist_triggered = True
            time.sleep(0.5)
        elif delta_y < -5:
            fist_triggered = False

    prev_wrist_y = wrist_y


def run_analysis_pipeline():
    pyautogui = get_pyautogui()
    subprocess.run([sys.executable, "screen_shot.py"], check=True)
    pyautogui.sleep(2)
    LATEST_SCREEN_FILE.write_text(json.dumps({"screen_c": screen_c}))
    subprocess.run([sys.executable, "fen_gen.py"], check=False)


def detect_gesture(land_mark, results):
    global last_left_click, last_right_click

    if len(land_mark) < 21:
        return

    index_finger_tip = find_finger_tip(results)
    thumb_index_dis = util.get_distance([land_mark[4], land_mark[5]])
    angle = util.get_angle(land_mark[5], land_mark[6], land_mark[8])

    if thumb_index_dis is not None:
        pyautogui = get_pyautogui()
        if thumb_index_dis < 50 and angle > 90:
            move_mouse(index_finger_tip)
        elif is_left_click(land_mark, thumb_index_dis, angle):
            if time.time() - last_left_click > 0.5:
                pyautogui.click(button="left")
                last_left_click = time.time()

        if is_right_click(land_mark, thumb_index_dis, angle):
            if time.time() - last_right_click > 0.5:
                pyautogui.click(button="right")
                last_right_click = time.time()

        if palm_open_screenshot(land_mark):
            run_analysis_pipeline()
            return True

    detect_fist_move_down(land_mark)
    return False


def launch_streamlit():
    subprocess.Popen([sys.executable, "-m", "streamlit", "run", "app.py"])


def prepare_board_locator() -> None:
    subprocess.run([sys.executable, "runner.py"], check=True)


def main():
    if config.settings.disable_automation:
        write_runtime_error(
            "Automation is disabled. Unset CHESSFLOW_DISABLE_AUTOMATION to use webcam and desktop control."
        )
        return

    try:
        get_pyautogui()
    except Exception as exc:
        write_runtime_error(f"PyAutoGUI unavailable: {exc}")
        return

    if not is_truthy_env("CHESSFLOW_SKIP_STREAMLIT"):
        launch_streamlit()

    try:
        prepare_board_locator()
    except Exception as exc:
        write_runtime_error(f"Board locator failed: {exc}")
        return

    cap = cv2.VideoCapture(0)

    if not cap.isOpened():
        write_runtime_error("Unable to access webcam. Check camera permissions and retry.")
        return

    try:
        while True:
            ret, frame = cap.read()
            if not ret:
                write_runtime_error("Webcam stream stopped unexpectedly.")
                break

            frame = cv2.flip(frame, 1)
            h, w, _ = frame.shape
            rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            results = hands.process(rgb_frame)
            land_mark = []

            if results.multi_hand_landmarks:
                for hand_landmarks in results.multi_hand_landmarks:
                    draw.draw_landmarks(frame, hand_landmarks, mp_hands.HAND_CONNECTIONS)
                    land_mark = np.array(
                        [(int(lm.x * w), int(lm.y * h)) for lm in hand_landmarks.landmark]
                    )

            detect_gesture(land_mark, results)
            cv2.imshow("ChessFlow", frame)

            if cv2.waitKey(1) & 0xFF == ord("q"):
                break
    except Exception as exc:
        write_runtime_error(str(exc))
    finally:
        cap.release()
        cv2.destroyAllWindows()


if __name__ == "__main__":
    reset_data_files()
    main()
