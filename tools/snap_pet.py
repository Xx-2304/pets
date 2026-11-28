"""Chụp cận cảnh cửa sổ pet (theo pid) nhiều lần để kiểm tra chuyển động."""
import ctypes
import sys
import time

try:
    ctypes.windll.shcore.SetProcessDpiAwareness(2)
except Exception:
    pass

import win32gui
import win32process
from PIL import ImageGrab, Image

import psutil

pid = int(sys.argv[1])
PIDS = {pid}
try:  # venv\python.exe là bộ chuyển tiếp: tiến trình thật là con của nó
    PIDS |= {c.pid for c in psutil.Process(pid).children(recursive=True)}
except psutil.Error:
    pass
count = int(sys.argv[2]) if len(sys.argv) > 2 else 4
gap = float(sys.argv[3]) if len(sys.argv) > 3 else 1.5
out = sys.argv[4] if len(sys.argv) > 4 else r"E:\PenguinPet\data\snap.png"


def find():
    res = []

    def cb(h, _):
        if win32gui.IsWindowVisible(h) and win32process.GetWindowThreadProcessId(h)[1] in PIDS:
            l, t, r, b = win32gui.GetWindowRect(h)
            if r - l > 150:
                res.append((l, t, r, b))
        return True
    win32gui.EnumWindows(cb, None)
    return res[0] if res else None


shots = []
for _ in range(count):
    r = find()
    if r:
        l, t, rr, b = r
        im = ImageGrab.grab(bbox=(max(l, 0), max(t, 0), rr, b), all_screens=True)
        shots.append(im.convert("RGB"))
    time.sleep(gap)
if shots:
    w = sum(s.width for s in shots)
    h = max(s.height for s in shots)
    sheet = Image.new("RGB", (w, h), (40, 40, 40))
    x = 0
    for s in shots:
        sheet.paste(s, (x, 0))
        x += s.width
    sheet.save(out)
    print("saved", sheet.size, len(shots))
else:
    print("no window")
