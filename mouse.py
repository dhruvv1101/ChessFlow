import cv2
import mediapipe as mp
import numpy as np
import util
import pyautogui as pag
import time
import subprocess
import streamlit as st

# Setup mediapipe
mp_hands = mp.solutions.hands
hands = mp_hands.Hands(
    static_image_mode=False,
    max_num_hands=1,
    min_detection_confidence=0.7,
    min_tracking_confidence=0.7,
    model_complexity=1
)
draw = mp.solutions.drawing_utils

# Cooldown timers for clicks
last_left_click = 0
last_right_click = 0
last_screenshot = 0


def move_mouse(index_finger_tip):
    if index_finger_tip is not None:
        x = int(index_finger_tip.x * pag.size().width)
        y = int(index_finger_tip.y * pag.size().height)
        pag.moveTo(x, y, duration=0.05)  # smoother + faster
    else:
        print("No finger tip detected")


def find_finger_tip(results):
    if results.multi_hand_landmarks:
        hand_landmark = results.multi_hand_landmarks[0]
        return hand_landmark.landmark[mp_hands.HandLandmark.INDEX_FINGER_TIP]
    return None


# Gesture: left click
def is_left_click(landmark, thumb_index_distance, angle):
    return (
        angle < 50 and
        thumb_index_distance > 50 and
        util.get_angle(landmark[9], landmark[10], landmark[12]) > 90
    )


# Gesture: right click
def is_right_click(landmark, thumb_index_distance, angle):
    return (
        angle > 90 and
        thumb_index_distance > 50 and
        util.get_angle(landmark[9], landmark[10], landmark[12]) < 50
    )


# Gesture: palm open (thumb tip far from pinky tip)
last_screenshot = 0  # global variable to store last screenshot time

def palm_open_screenshot(land_mark):
    global last_screenshot
    thumb_pinky_dist = util.get_distance([land_mark[4], land_mark[20]])

    if thumb_pinky_dist is not None and thumb_pinky_dist > 150:
        now = time.time()
        if now - last_screenshot > 30:   # 30 sec cooldown
            last_screenshot = now
            return True
    return False


def detect_gesture(frame, land_mark, results):
    global last_left_click, last_right_click, last_screenshot

    if len(land_mark) < 21:
        return

    index_finger_tip = find_finger_tip(results)
    thumb_index_dis = util.get_distance([land_mark[4], land_mark[5]])
    angle = util.get_angle(land_mark[5], land_mark[6], land_mark[8])

    if thumb_index_dis is not None:
        # Move mouse if pinch
        if thumb_index_dis < 50 and angle > 90:
            move_mouse(index_finger_tip)

        # Left click
        elif is_left_click(land_mark, thumb_index_dis, angle):
            if time.time() - last_left_click > 0.5:  # cooldown
                pag.click(button='left')
                print("Left Click")
                last_left_click = time.time()

        # Right click
        elif is_right_click(land_mark, thumb_index_dis, angle):
            if time.time() - last_right_click > 0.5:
                pag.click(button='right')
                print("Right Click")
                last_right_click = time.time()

        # Palm open screenshot
        elif palm_open_screenshot(land_mark):
            if time.time() - last_screenshot > 2:
                print("Palm open detected → Running board.py")
                subprocess.Popen(["python3", "board.py"])
                last_screenshot = time.time()


def main():
    cap = cv2.VideoCapture(0)
    subprocess.Popen(
                ["/Users/dhruvverma/Downloads/ChessProj/venv/bin/streamlit", "run", "app.py"]
            )
    subprocess.Popen(["streamlit", "run", "app.py"])
    try:
        while True:
            ret, frame = cap.read()
            if not ret:
                break

            frame = cv2.flip(frame, 1)
            h, w, c = frame.shape
            rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            results = hands.process(rgb_frame)
            land_mark = []

            if results.multi_hand_landmarks:
                for hand_landmarks in results.multi_hand_landmarks:
                    draw.draw_landmarks(frame, hand_landmarks, mp_hands.HAND_CONNECTIONS)
                    land_mark = np.array(
                        [(int(lm.x * w), int(lm.y * h)) for lm in hand_landmarks.landmark]
                    )

            detect_gesture(frame, land_mark, results)
            cv2.imshow('AutoChess', frame)

            if cv2.waitKey(1) & 0xFF == ord('q'):
                break
    finally:
        cap.release()
        cv2.destroyAllWindows()


if __name__ == "__main__":
    main()
