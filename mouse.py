import cv2
import mediapipe as mp
import numpy as np
import util
import pyautogui as pag
import time
import subprocess
import streamlit as st

screen_c=0
# Setup mediapipe
pag.FAILSAFE = False
mp_hands = mp.solutions.hands
hands = mp_hands.Hands(
    static_image_mode=False,
    max_num_hands=1,
    min_detection_confidence=0.7,
    min_tracking_confidence=0.7,
    model_complexity=1
)
draw = mp.solutions.drawing_utils

# Cooldown timers
last_left_click = 0
last_right_click = 0
last_screenshot = 0
dragging = False
last_drag = 0
def move_mouse(index_finger_tip):
    if index_finger_tip is not None:
        x = int(index_finger_tip.x * pag.size().width)
        y = int(index_finger_tip.y * pag.size().height)
        pag.moveTo(x, y, duration=0.05)
    else:
        print("No finger tip detected")


def find_finger_tip(results):
    if results.multi_hand_landmarks:
        hand_landmark = results.multi_hand_landmarks[0]
        return hand_landmark.landmark[mp.solutions.hands.HandLandmark.INDEX_FINGER_TIP]
    return None


def is_left_click(landmark, thumb_index_distance, angle):
    return (
        angle < 50 and
        thumb_index_distance > 50 and
        util.get_angle(landmark[9], landmark[10], landmark[12]) > 90
    )


def is_right_click(landmark, thumb_index_distance, angle):
    return (
        angle > 90 and
        thumb_index_distance > 50 and
        util.get_angle(landmark[9], landmark[10], landmark[12]) < 50
    )



def palm_open_screenshot(land_mark):
    global last_screenshot
    global screen_c  # declare global separately

    thumb_pinky_dist = util.get_distance([land_mark[4], land_mark[20]])  # thumb tip = 4, pinky tip = 20

    # Check if thumb tip touches pinky tip (distance small enough)
    if thumb_pinky_dist is not None and thumb_pinky_dist < 40:  # adjust threshold as per your setup
        now = time.time()
        if now - last_screenshot > 4:  # Minimum 4 sec delay
            last_screenshot = now
            screen_c += 1   # increment counter
            print(f"Screenshot #{screen_c} taken")
            return True
    return False


def detect_gesture(frame, land_mark, results):
    global last_left_click, last_right_click, last_screenshot
    global dragging, last_drag

    if len(land_mark) < 21:
        return

    index_finger_tip = find_finger_tip(results)
    thumb_index_dis = util.get_distance([land_mark[4], land_mark[5]])
    angle = util.get_angle(land_mark[5], land_mark[6], land_mark[8])

    if thumb_index_dis is not None:
        # Move mouse (pinch but not dragging)
        if thumb_index_dis < 50 and angle > 90:
            move_mouse(index_finger_tip)

        # Left click
        elif is_left_click(land_mark, thumb_index_dis, angle):
            if time.time() - last_left_click > 0.5:
                pag.click(button='left')
                print("Left Click")
                last_left_click = time.time()

       # Gesture-based dragging: index + middle tip touch thumb tip
    
        if len(land_mark) >= 21:
            thumb_tip = land_mark[4]
            index_tip = land_mark[8]
            middle_tip = land_mark[12]

            screen_w, screen_h = pag.size()
            frame_h, frame_w = frame.shape[:2]

            # Map frame coords to screen coords
            cursor_x = int(index_tip[0] / frame_w * screen_w)
            cursor_y = int(index_tip[1] / frame_h * screen_h)

            # Check if both index and middle touch thumb
            if util.get_distance([thumb_tip, index_tip]) < 40 and util.get_distance([thumb_tip, middle_tip]) < 40:
                if not dragging:
                    dragging = True
                    pag.mouseDown(button="left")
                    print("Drag Start")
                pag.moveTo(cursor_x, cursor_y, duration=0.01)
            else:
                if dragging:
                    dragging = False
                    pag.mouseUp(button="left")
                    print("Drag End")

        # Right click
        if is_right_click(land_mark, thumb_index_dis, angle):
            if time.time() - last_right_click > 0.5:
                pag.click(button='right')
                print("Right Click")
                last_right_click = time.time()

        # Palm open screenshot
        if palm_open_screenshot(land_mark):
            print("Palm open detected → Running board.py")
            subprocess.Popen(["python3", "board.py"])
            pag.sleep(4)
            subprocess.Popen(["python3", "analyze.py"])



def main():
    cap = cv2.VideoCapture(0)
    subprocess.Popen(
                ["venv/bin/streamlit", "run", "app.py"]
            )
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
