import cv2
import numpy as np
import pyautogui
import time
from ctypes import windll
import win32gui
import win32ui
import mss

MONITOR = {"top": 0, "left": 0, "width": 1920, "height": 1080}
HALF_WIDTH = MONITOR["width"] // 2

# Полоска с зеленой зоной
LINE_X1 = 686
LINE_Y1 = 891
LINE_X2 = 1237
LINE_Y2 = 906

debug = False

def capture_window(window_title):
    windll.user32.SetProcessDPIAware()
    hwnd = win32gui.FindWindow(None, window_title)
    if not hwnd:
        raise ValueError(f"Окно '{window_title}' не найдено")
    left, top, right, bottom = win32gui.GetClientRect(hwnd)
    w, h = right - left, bottom - top
    hwnd_dc = win32gui.GetWindowDC(hwnd)
    mfc_dc = win32ui.CreateDCFromHandle(hwnd_dc)
    save_dc = mfc_dc.CreateCompatibleDC()
    bitmap = win32ui.CreateBitmap()
    bitmap.CreateCompatibleBitmap(mfc_dc, w, h)
    save_dc.SelectObject(bitmap)
    result = windll.user32.PrintWindow(hwnd, save_dc.GetSafeHdc(), 3)
    if not result:
        win32gui.DeleteObject(bitmap.GetHandle())
        save_dc.DeleteDC()
        mfc_dc.DeleteDC()
        win32gui.ReleaseDC(hwnd, hwnd_dc)
        raise RuntimeError("Не захватил")
    bmpinfo = bitmap.GetInfo()
    bmpstr = bitmap.GetBitmapBits(True)
    img = np.frombuffer(bmpstr, dtype=np.uint8).reshape((bmpinfo['bmHeight'], bmpinfo['bmWidth'], 4))
    img = np.ascontiguousarray(img)[..., :-1]
    win32gui.DeleteObject(bitmap.GetHandle())
    save_dc.DeleteDC()
    mfc_dc.DeleteDC()
    win32gui.ReleaseDC(hwnd, hwnd_dc)
    return img

window_title = 'Majestic Multiplayer'
clicks = 0
last_click_time = 0


print("Полоска запущена")


running = True
ref_green = None
counter = 0

with mss.MSS() as sct:
    time.sleep(1)
    while running:
        counter += 1
        frame = np.array(sct.grab(MONITOR))[:, :, :3]
        y1, y2 = LINE_Y1, LINE_Y2
        x1, x2 = LINE_X1, LINE_X2
        line_roi = frame[y1:y2, x1:x2]
        hsv_roi = cv2.cvtColor(line_roi, cv2.COLOR_BGR2HSV)
        
        h_roi, w_roi, _ = line_roi.shape  # 15x551
        center_y = h_roi // 2  # 7
        
        green_xs = []
        for x in range(w_roi):
            col = hsv_roi[center_y, x]
            # Зелёный: H=40-80, средняя яркость
            if 40 <= col[0] <= 80 and col[1] > 60 and col[2] > 80:
                green_xs.append(x)
        
        # Найти БЕЛЫЙ бегунок
        pointer_x = None
        for x in range(w_roi):
            col = hsv_roi[center_y, x]
            if col[1] < 40 and col[2] > 200:
                pointer_x = x
                break
        
        clicked = False
        
        if pointer_x is not None and len(green_xs) > 10:
            if min(green_xs) <= pointer_x <= max(green_xs):
                current_time = time.time()
                if current_time - last_click_time > 2.0:
                    pyautogui.press('space')
                    clicks += 1
                    last_click_time = current_time
                    print(f"КЛИК #{clicks} | бегунок@{pointer_x} в зелёном {min(green_xs)}-{max(green_xs)}")
                    clicked = True
                    break
        pyautogui.press("E")

        if debug:
            debug_roi = line_roi.copy()
            if green_xs:
                cv2.rectangle(debug_roi, (min(green_xs), 0), (max(green_xs), h_roi), (0, 255, 0), 2)
            if pointer_x is not None:
                cv2.circle(debug_roi, (pointer_x, center_y), 3, (255, 0, 0), -1)
            
            
            if counter % 30 == 0:
                print(f"[{counter}] бегунок@{pointer_x} | зелёный: {min(green_xs) if green_xs else 'нет'}-{max(green_xs) if green_xs else 'нет'}")
            

        
        if cv2.waitKey(1) & 0xFF == 27:
            break
        




