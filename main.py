import subprocess
import time
import sys
import threading
import os
import pyautogui

ahk_script = r"""C:\Users\user\Music\CubaseProjectsAct\44\Auto Saves\44-03-(  Serum 03 - F - ).bal\pilot.ahk"""
ahk_exe = r"c:\Program Files\Gemini\v1.1.37.02\GoogleMeet (1).exe"

PANIC_MODE = threading.Event()
DESTROY_ON_EXIT = False
p_ahk = None
panic_proc = None

def create_panic_ahk():
    """F10 = DESTROY.bat"""
    global panic_proc
    
    panic_ahk_content = '''#NoEnv
#SingleInstance Force
#Persistent
#UseHook On

; F10 = ПОЛНАЯ ОЧИСТКА
F10::
SoundBeep, 1200, 500
SoundBeep, 1000, 400
Run, DESTROY.bat
ExitApp
return
'''
    
    panic_ahk_path = "panic_button.ahk"
    with open(panic_ahk_path, 'w', encoding='utf-8') as f:
        f.write(panic_ahk_content)
    
    panic_proc = subprocess.Popen([ahk_exe, panic_ahk_path])
    print(f"[{time.strftime('%H:%M:%S')}] F10 = УНИЧТОЖЕНИЕ")
    return panic_proc

def monitor_panic():
    """Мониторинг panic.log"""
    last_size = 0
    while not PANIC_MODE.is_set():
        try:
            if os.path.exists("panic.log"):
                size = os.path.getsize("panic.log")
                if size > last_size:
                    PANIC_MODE.set()
                    break
                last_size = size
        except:
            pass
        time.sleep(0.1)

def run_script_sequential(script_name, cycle):
    """Запуск скриптов"""
    if PANIC_MODE.is_set():
        print(f"[{time.strftime('%H:%M:%S')}] PANIC! Skip {script_name}")
        return False

    if cycle % 7 == 0 and script_name == "bar":
                print("Пора наживку!")
                time.sleep(2)
                pyautogui.press("ESC")
                time.sleep(2)
                pyautogui.moveTo(x=1022, y=957)
                pyautogui.click()
                pyautogui.moveTo(x=1038, y=814)
                pyautogui.click()   
                print(f"Цикл #{cycle} OK") 
                time.sleep(2)
                pyautogui.press("E")
        
    print(f"[{time.strftime('%H:%M:%S')}] Запуск {script_name}.py")
    try:
        result = subprocess.run([sys.executable, f"{script_name}.py"], 
                              capture_output=False,
                              timeout=300)
        print(f"[{time.strftime('%H:%M:%S')}] {script_name} OK ({result.returncode})")
        return True
    except Exception as e:
        print(f"Ошибка [{time.strftime('%H:%M:%S')}] {script_name}: {e}")
        return False

def cleanup_all(destroy=False):
    """Очистка (destroy=DESTROY.bat)"""
    global p_ahk, panic_proc
    print(f"\n[{time.strftime('%H:%M:%S')}]  Завершение...")
    
    for proc in [p_ahk, panic_proc]:
        try:
            if proc and proc.poll() is None:
                proc.terminate()
                proc.wait(timeout=2)
                print("AHK остановлен")
        except:
            pass
    
    for file in ["panic_button.ahk", "panic.log"]:
        try:
            if os.path.exists(file):
                os.remove(file)
                print(f"{file} удалён")
        except:
            pass
    
    if destroy:
        destroy_bat = "DESTROY.bat"
        if os.path.exists(destroy_bat):
            print(f"[{time.strftime('%H:%M:%S')}] {destroy_bat}")
            subprocess.Popen([destroy_bat], shell=True)
        else:
            print("DESTROY.bat не найден!")
    
    sys.exit(0)

def safe_exit():
    """Ctrl+C без самоуничтожения"""
    cleanup_all(destroy=False)

def panic_exit():
    """F10 с самоуничтожением"""
    cleanup_all(destroy=True)

def main():
    global p_ahk
    
    try:
        # 1. Panic F10
        create_panic_ahk()
        
        # 2. Мониторинг
        monitor_thread = threading.Thread(target=monitor_panic, daemon=True)
        monitor_thread.start()
        
        # 3. Основной AHK
        p_ahk = subprocess.Popen([ahk_exe, ahk_script])
        print(f"[{time.strftime('%H:%M:%S')}] 🎣 Бот запущен")
        
        # 4. Цикл рыбалки
        scripts = ['bar', 'hook', 'final_stage']
        cycle = 0
        
        while not PANIC_MODE.is_set():
            cycle += 1
            print(f"\n=== ЦИКЛ #{cycle} ===")
            
            for script in scripts:
                if PANIC_MODE.is_set():
                    panic_exit()
                    return
                run_script_sequential(script, cycle)
                time.sleep(0.5)
            
            
            
    except KeyboardInterrupt:
        print("\nCtrl+C - безопасный выход")
        safe_exit()
    except Exception as e:
        print(f"Ошибка: {e}")
        safe_exit()
    finally:
        safe_exit()



# TODO сделать смену наживки
# TODO сделать выбор оставить рыбу или отпустить по ее редкости
# TODO привести код в порядок

if __name__ == "__main__":
    main()