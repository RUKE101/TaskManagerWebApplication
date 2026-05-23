import pymem
import time
from collections import deque

PROCESS = "GTA5.exe"
ADDR = 0x7FF64742E354

pm = pymem.Pymem(PROCESS)

samples = deque(maxlen=8)
last_dir = "CENTER"

def detect_direction(vals):
    if len(vals) < 2:
        return None
    diffs = [vals[i] - vals[i - 1] for i in range(1, len(vals))]
    avg = sum(diffs) / len(diffs)
    if avg > 0:
        return "RIGHT", avg
    if avg < 0:
        return "LEFT", avg
    return "CENTER", avg

while True:
    try:
        cur = pm.read_float(ADDR)
        samples.append(cur)

        res = detect_direction(samples)
        if res is not None:
            d, avg = res
            if d != "CENTER":
                last_dir = d

            print(last_dir, cur, avg, hex(ADDR))
        else:
            print(last_dir, cur, hex(ADDR))

        time.sleep(0.02)

    except Exception as e:
        print("err:", e)
        time.sleep(0.2)