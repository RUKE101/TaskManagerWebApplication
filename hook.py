import cv2
import numpy as np
import win32gui
import win32ui
from ctypes import windll
from PIL import ImageGrab  
import time
import pyautogui
import mss
MONITOR = {"top": 0, "left": 0, "width": 1920, "height": 1080}
def capture_window(window_title):
    windll.user32.SetProcessDPIAware()
    hwnd = win32gui.FindWindow(None, window_title)
    if not hwnd: raise ValueError(f"Окно '{window_title}' не найдено")
    
    left, top, right, bottom = win32gui.GetClientRect(hwnd)
    w, h = right - left, bottom - top
    
    hwnd_dc = win32gui.GetWindowDC(hwnd)
    mfc_dc = win32ui.CreateDCFromHandle(hwnd_dc)
    save_dc = mfc_dc.CreateCompatibleDC()
    bitmap = win32ui.CreateBitmap()
    bitmap.CreateCompatibleBitmap(mfc_dc, w, h)
    save_dc.SelectObject(bitmap)
    result = windll.user32.PrintWindow(hwnd, save_dc.GetSafeHdc(), 2)
    
    bmpinfo = bitmap.GetInfo()
    bmpstr = bitmap.GetBitmapBits(True)
    img = cv2.cvtColor(np.frombuffer(bmpstr, dtype=np.uint8).reshape((bmpinfo['bmHeight'], bmpinfo['bmWidth'], 4))[..., :-1], cv2.COLOR_BGRA2BGR)
    
    win32gui.DeleteObject(bitmap.GetHandle())
    save_dc.DeleteDC()
    mfc_dc.DeleteDC()
    win32gui.ReleaseDC(hwnd, hwnd_dc)
    return img

x1, y1, x2, y2 = 1427, 899, 1445, 915
window_title = "Majestic Multiplayer"



TARGET_COLOR_BGR = np.array([166, 166, 166])
COLOR_TOLERANCE = 25

def is_close_to_target(roi, tolerance=COLOR_TOLERANCE):
    lower = np.maximum(0, TARGET_COLOR_BGR - tolerance)
    upper = np.minimum(255, TARGET_COLOR_BGR + tolerance)
    mask = cv2.inRange(roi, lower, upper)
    
    close_pixels = np.sum(mask > 0)
    total_pixels = roi.shape[0] * roi.shape[1]
    percent = close_pixels / total_pixels * 100
    
    close_mask = mask > 0
    if np.any(close_mask):
        distances = np.mean([np.sum(np.abs(p - TARGET_COLOR_BGR)) for p in roi[close_mask].reshape(-1, 3)])
    else:
        distances = 999
    
    return close_pixels, percent, distances


try:
    with mss.MSS() as sct:
        while True:
            frame = np.array(sct.grab(MONITOR))[:, :, :3]
            
            roi_y_start = min(y1, frame.shape[0]-1)
            roi_y_end = min(y2, frame.shape[0])
            roi_x_start = min(x1, frame.shape[1]-1)
            roi_x_end = min(x2, frame.shape[1])
            roi = frame[roi_y_start:roi_y_end, roi_x_start:roi_x_end]
            
            close_count, percent, avg_dist = is_close_to_target(roi)
            total = roi.shape[0] * roi.shape[1]
            
        
            
            # СРАБАТЫВАНИЕ для маленькой области (64+ пикселей из 128)
            if close_count >= 64 and avg_dist < 25:
                pyautogui.press("space")
                time.sleep(0.5)
                break
                
            time.sleep(0.08)  # ~12 FPS

except KeyboardInterrupt:
    pass