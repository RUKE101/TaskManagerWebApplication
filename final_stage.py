import cv2
import numpy as np
import time
import mss
import pyautogui
from pynput import keyboard as pynput_keyboard
import json


MONITOR = {"top": 0, "left": 0, "width": 1920, "height": 1080}


THRESHOLD_A_POS = 0.5
THRESHOLD_D_NEG = 0.5

OTHER_COLOR = np.array([26, 26, 26])
TARGET_COLOR_BGR = np.array([36, 33, 30])
PURGE_INTERVAL = 2


x1, y1, x2, y2 = 449, 862, 679, 1048
exit1, exit2, exit3, exit4 = 1827, 1028, 1851, 1032
behavior1, behavior2, behavior3, behavior4 = 1172, 939, 1226, 948
FLOW_X_MIN = 1.5
FLOW_Y_MIN = 1.5
MAG_MIN = 0.00000005


FLOW_HISTORY_LEN = 6
DIR_HISTORY_LEN = 6


prev_gray = None
sct = mss.mss()


current_direction = 0
mean_flow = 0.0


def write_cmd(direction):
    global current_direction, mean_flow
    if direction != current_direction:
        cmd = "D" if direction == -1 else "A"
        with open("pilot.txt", "w") as f:
            f.write(cmd)
        print(f"flow={mean_flow:+.8f} → {cmd}")
        current_direction = direction


def push_button(cmd):
        with open("pilot.txt", "w") as f:
            f.write(cmd)

def is_target(roi):
    lower = np.maximum(0, OTHER_COLOR - 1)
    upper = np.minimum(255, OTHER_COLOR + 1)
    mask = cv2.inRange(roi, lower, upper)
    close_pixels = np.sum(mask > 0)
    return close_pixels >= 64

def is_close_to_target(roi):
    lower = np.maximum(0, TARGET_COLOR_BGR - 1)
    upper = np.minimum(255, TARGET_COLOR_BGR + 1)
    mask = cv2.inRange(roi, lower, upper)
    close_pixels = np.sum(mask > 0)
    return close_pixels >= 64


def on_press(key):
    if key == pynput_keyboard.Key.f2:
        raise SystemExit


def compute_flow_in_roi(prev_gray, gray):
    roi1 = prev_gray[y1:y2, x1:x2]
    roi2 = gray[y1:y2, x1:x2]

    if roi1.size == 0 or roi2.size == 0:
        return 0.0, 0.0, 0.0, 0

    flow = cv2.calcOpticalFlowFarneback(
        roi1, roi2, None,
        0.5, 3, 15, 3, 5, 1.2, 0
    )

    fx = flow[..., 0]
    fy = flow[..., 1]
    mag = np.sqrt(fx * fx + fy * fy)

    fxv = fx[np.isfinite(fx)]
    fyv = fy[np.isfinite(fy)]
    magv = mag[np.isfinite(mag)]

    if fxv.size == 0 or fyv.size == 0 or magv.size == 0:
        return 0.0, 0.0, 0.0, 0

    x_med = float(np.median(fxv))
    y_med = float(np.median(fyv))
    m_med = float(np.median(magv))

    if m_med < MAG_MIN:
        return 0.0, 0.0, 0.0, 0

    if abs(x_med) >= abs(y_med):
        if x_med > 0:
            direction = -1
        elif x_med < 0:
            direction = 1
        else:
            direction = 0
    else:
        if y_med > 0:
            direction = -1
        elif y_med < 0:
            direction = 1
        else:
            direction = 0

    return x_med, y_med, m_med, direction


print("final_stage запущена")
listener = pynput_keyboard.Listener(on_press=on_press)
listener.start()

frame0 = np.array(sct.grab(MONITOR))
frame0 = cv2.cvtColor(frame0, cv2.COLOR_BGRA2BGR)
prev_gray = cv2.cvtColor(frame0, cv2.COLOR_BGR2GRAY)

last_roi = time.time()


def main(mode: str):
    print(mode)
    global last_roi, prev_gray, mean_flow

    last_purge = time.time()
    flow_history = []
    dir_history = []
    i = 0

    while True:
        try:
            i += 1
            frame = np.array(sct.grab(MONITOR))
            frame = cv2.cvtColor(frame, cv2.COLOR_BGRA2BGR)
            gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)

            if prev_gray is None or prev_gray.shape != gray.shape:
                prev_gray = gray.copy()
                continue

            x_med, y_med, mag_med, direction_raw = compute_flow_in_roi(prev_gray, gray)

            flow_history.append(mag_med)
            if len(flow_history) > FLOW_HISTORY_LEN:
                flow_history.pop(0)

            mean_flow = float(np.mean(flow_history)) if flow_history else 0.0

            dir_history.append(direction_raw)
            if len(dir_history) > DIR_HISTORY_LEN:
                dir_history.pop(0)

            if dir_history:
                counts = {d: dir_history.count(d) for d in set(dir_history)}
                stable_direction = max(counts, key=counts.get)
            else:
                stable_direction = 0

            direction = 0
            if stable_direction != 0:
                if mean_flow > THRESHOLD_A_POS:
                    direction = stable_direction
                elif mean_flow < -THRESHOLD_D_NEG:
                    direction = -stable_direction
                else:
                    direction = stable_direction


            write_cmd(direction)

            prev_gray = gray

            
            try:
                last_roi = time.time()
                roi_y_start = min(exit2, frame.shape[0] - 1)
                roi_y_end = min(exit4, frame.shape[0])
                roi_x_start = min(exit1, frame.shape[1] - 1)
                roi_x_end = min(exit3, frame.shape[1])
                roi = frame[roi_y_start:roi_y_end, roi_x_start:roi_x_end]

                if is_close_to_target(roi):
                    if mode != "take":
                        pyautogui.moveTo(x=1084, y=725)
                        pyautogui.click()
                    
                    break
            except Exception as e:
                print(f"ROI ошибка: {e}")
                last_roi = time.time()
                time.sleep(0.0005)

            if time.time() - last_purge >= PURGE_INTERVAL:
                flow_history.clear()
                dir_history.clear()
                last_purge = time.time()
            if time.time() - last_roi > 5:
                try:
                    last_roi = time.time()
                    roi_y_start = min(exit2, frame.shape[0] - 1)
                    roi_y_end = min(exit4, frame.shape[0])
                    roi_x_start = min(exit1, frame.shape[1] - 1)
                    roi_x_end = min(exit3, frame.shape[1])
                    roi = frame[roi_y_start:roi_y_end, roi_x_start:roi_x_end]

                    if is_close_to_target(roi):
                        if mode != "take":
                            pyautogui.moveTo(x=1084, y=725)
                            pyautogui.click()
                        
                        break
                except Exception as e:
                    print(f"ROI ошибка: {e}")
                    last_roi = time.time()
                    time.sleep(0.0005)
                    break

            # проверка на вылет с рыбалки
            roiz_y_start = min(behavior2, frame.shape[0] - 1)
            roiz_y_end = min(behavior4, frame.shape[0])
            roiz_x_start = min(behavior1, frame.shape[1] - 1)
            roiz_x_end = min(behavior3, frame.shape[1])
            roiz = frame[roiz_y_start:roiz_y_end, roiz_x_start:roiz_x_end]
            

            if is_target(roiz):
                pass
            else:
                push_button("E")
                time.sleep(4)
                push_button("E")
                break
                    
                        
                        
        except Exception as e:
            print(f"MSS ошибка: {e}")
            break

try:
    with open("configuration.json", "r", encoding="utf-8") as f:
        data = json.load(f)

    mode = data["mode"]
    main(f"{mode}")

except KeyboardInterrupt:
    print("Ctrl+C прервал работу")

finally:
    with open("pilot.txt", "w") as f:
        f.write("STOP")
    print("EXIT")
    sct.close()
    listener.stop()