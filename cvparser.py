import cv2
import numpy as np
import pyautogui
import time
import win32gui
import win32ui
from ctypes import windll
import win32process
import psutil

window_title = 'Majestic Multiplayer'
BGR=[57, 223, 74]; HSV=(57,190,223); DOM=9
def find_game_windows():
    """Найдет все окна игры"""
    def enum_windows_callback(hwnd, windows):
        if win32gui.IsWindowVisible(hwnd):
            title = win32gui.GetWindowText(hwnd)
            if 'Majestic' in title or 'majestic' in title.lower():
                _, pid = win32process.GetWindowThreadProcessId(hwnd)
                process = psutil.Process(pid)
                windows.append((hwnd, title, process.name()))
        return True
    
    windows = []
    win32gui.EnumWindows(enum_windows_callback, windows)
    return windows

def capture_window(window_title):  
    windll.user32.SetProcessDPIAware()  # Для корректного DPI  
    hwnd = win32gui.FindWindow(None, window_title)  
    if not hwnd:  
        raise ValueError(f"Окно '{window_title}' не найдено")  
    left, top, right, bottom = win32gui.GetClientRect(hwnd)  
    w = right - left  
    h = bottom - top  
    hwnd_dc = win32gui.GetWindowDC(hwnd)  
    mfc_dc = win32ui.CreateDCFromHandle(hwnd_dc)  
    save_dc = mfc_dc.CreateCompatibleDC()  
    bitmap = win32ui.CreateBitmap()  
    bitmap.CreateCompatibleBitmap(mfc_dc, w, h)  
    save_dc.SelectObject(bitmap)  
    result = windll.user32.PrintWindow(hwnd, save_dc.GetSafeHdc(), 3)  # 3 для аппаратного ускорения  
    if not result:  
        win32gui.DeleteObject(bitmap.GetHandle())  
        save_dc.DeleteDC()  
        mfc_dc.DeleteDC()  
        win32gui.ReleaseDC(hwnd, hwnd_dc)  
        raise RuntimeError("Не удалось захватить окно")  
    bmpinfo = bitmap.GetInfo()  
    bmpstr = bitmap.GetBitmapBits(True)  
    img = np.frombuffer(bmpstr, dtype=np.uint8).reshape((bmpinfo['bmHeight'], bmpinfo['bmWidth'], 4))  
    img = np.ascontiguousarray(img)[..., :-1]  # Убираем альфа-канал, BGR  
    win32gui.DeleteObject(bitmap.GetHandle())  
    save_dc.DeleteDC()  
    mfc_dc.DeleteDC()  
    win32gui.ReleaseDC(hwnd, hwnd_dc)  
    return img


def setup_roi():
    frame = capture_window(window_title)
    roi = cv2.selectROI('Выделите ПОЛОСУ', frame)
    cv2.destroyWindow('Выделите ПОЛОСУ')
    return roi

def mouse_callback(event, x, y, flags, param):
    if event == cv2.EVENT_LBUTTONDOWN:
        frame, roi = param
        rx, ry = x - roi[0], y - roi[1]
        if 0 <= rx < roi[2] and 0 <= ry < roi[3]:
            pixel_bgr = frame[ry, rx]
            pixel_hsv = cv2.cvtColor(np.uint8([[pixel_bgr]]), cv2.COLOR_BGR2HSV)[0][0]
            pixel_rgb = pixel_bgr[::-1]  # BGR -> RGB
            
            print(f"ЦВЕТ ПОД КЛИКОМ ({rx},{ry}):")
            print(f"  BGR: {pixel_bgr}")
            print(f"  HSV: H={pixel_hsv[0]}, S={pixel_hsv[1]}, V={pixel_hsv[2]}")
            print(f"  RGB: {pixel_rgb}")
            print("-" * 50)

def get_roi_colors(roi_frame):
    """Средние цвета ROI"""
    mean_bgr = cv2.mean(roi_frame)[:3]
    mean_hsv = cv2.cvtColor(np.uint8([[mean_bgr]]), cv2.COLOR_BGR2HSV)[0][0]
    
    hsv_roi = cv2.cvtColor(roi_frame, cv2.COLOR_BGR2HSV)
    hist_h = cv2.calcHist([hsv_roi], [0], None, [30], [0, 180])
    dominant_h = np.argmax(hist_h)
    
    print(f"ROI ({roi_frame.shape[1]}x{roi_frame.shape[0]}):")
    print(f"   Средний: BGR={list(map(int, mean_bgr))} HSV=({int(mean_hsv[0])},{int(mean_hsv[1])},{int(mean_hsv[2])})")
    print(f"   Доминантный оттенок: H={dominant_h}")
    print("-" * 50)

def detect_elements(roi_frame):
    hsv_roi = cv2.cvtColor(roi_frame, cv2.COLOR_BGR2HSV)
    

    lower_green = np.array([40, 50, 50])   # Измените по вашим значениям
    upper_green = np.array([80, 255, 255])
    green_mask = cv2.inRange(hsv_roi, lower_green, upper_green)
    

    lower_pointer = np.array([0, 0, 0])
    upper_pointer = np.array([180, 30, 200])
    pointer_mask = cv2.inRange(hsv_roi, lower_pointer, upper_pointer)
    
    kernel = np.ones((5,5), np.uint8)
    green_mask = cv2.morphologyEx(green_mask, cv2.MORPH_CLOSE, kernel)
    pointer_mask = cv2.morphologyEx(pointer_mask, cv2.MORPH_OPEN, kernel)
    
    green_contours, _ = cv2.findContours(green_mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    pointer_contours, _ = cv2.findContours(pointer_mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    
    green_zone = cv2.boundingRect(max(green_contours, key=cv2.contourArea)) if green_contours else None
    pointer_pos = None
    if pointer_contours:
        cnt = max(pointer_contours, key=cv2.contourArea)
        M = cv2.moments(cnt)
        if M['m00'] != 0:
            pointer_pos = (int(M['m10']/M['m00']), int(M['m01']/M['m00']))
    
    return green_zone, pointer_pos, green_mask, pointer_mask

roi = setup_roi()


while True:
    
    frame = capture_window(window_title)
    print(f"Захват: {frame.shape}")  
    

    y1, y2 = int(roi[1]), int(roi[1] + roi[3])
    x1, x2 = int(roi[0]), int(roi[0] + roi[2])
    
    
    print(f"ROI: x1={x1} y1={y1} x2={x2} y2={y2} (frame: {frame.shape})")
    
    if (y2 <= frame.shape[0] and x2 <= frame.shape[1] and x1 >= 0 and y1 >= 0):
        roi_frame = frame[y1:y2, x1:x2]
        get_roi_colors(roi_frame)
        print(f"ROI кадр: {roi_frame.shape}")
    else:
        print("ROI за пределами! Перевыделите...")
        roi = setup_roi()  
        continue
    
    green_zone, pointer_pos, g_mask, p_mask = detect_elements(roi_frame)
    
    color_roi = roi_frame.copy()
    display = np.hstack((color_roi, cv2.cvtColor(g_mask, cv2.COLOR_GRAY2BGR), cv2.cvtColor(p_mask, cv2.COLOR_GRAY2BGR)))
    
    if green_zone:
        cv2.rectangle(color_roi, green_zone, (0, 255, 0), 3)
    if pointer_pos:
        cv2.circle(color_roi, pointer_pos, 10, (0, 0, 255), -1)
    
    overlay = frame.copy()
    overlay[y1:y2, x1:x2] = color_roi  
    
    cv2.namedWindow('КЛИКАЙТЕ СЮДА (левый клик)', cv2.WINDOW_NORMAL)
    cv2.setMouseCallback('КЛИКАЙТЕ СЮДА (левый клик)', mouse_callback, (overlay, roi))


    cv2.imshow('КЛИКАЙТЕ СЮДА', overlay)

    key = cv2.waitKey(1) & 0xFF
        
    key = cv2.waitKey(1) & 0xFF
    if key == ord('s'):
        break
    elif key == ord('q'):
        cv2.destroyAllWindows()
        exit()
cv2.destroyAllWindows()