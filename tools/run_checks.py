"""Chạy thử các tính năng mới và vẽ bảng động tác mới (không cần can thiệp bằng tay)."""
import math
import sys
import time
import traceback
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import pet as P
from PyQt5 import QtCore, QtGui, QtWidgets
from PyQt5.QtCore import Qt

QtWidgets.QApplication.setAttribute(Qt.AA_DisableHighDpiScaling, True)
app = QtWidgets.QApplication(sys.argv)
pet = P.Pet(app)
pet.cfg["follow_mouse"] = False
pet.cfg["sleepy"] = False
pet.cfg["chatty"] = False
errors = []


def run(seconds):
    end = time.time() + seconds
    while time.time() < end:
        app.processEvents()
        time.sleep(0.01)


def check(name, fn, wait=0.6):
    try:
        fn()
        run(wait)
        print(f"ok  {name:28s} state={pet.state:8s} bubble={pet.cur_bubble!r}")
    except Exception:
        errors.append(name)
        print(f"ERR {name}")
        traceback.print_exc()


run(3.0)    # để pet rơi xuống đứng yên
print("đang đứng:", pet.on, pet.state)

for name in ("do_dance", "do_twirl", "do_wave", "do_stretch", "do_laugh", "do_angry",
             "chat_now", "compliment", "tell_time"):
    check(name, getattr(pet, name))
check("tell_joke(think->laugh)", pet.tell_joke, 0.3)
run(2.6)
print("  sau khi nghĩ:", pet.state, repr(pet.cur_bubble))
check("on_copy", lambda: (setattr(pet, "last_copy", 0), pet.on_copy()))
check("mouseDoubleClick", lambda: pet.mouseDoubleClickEvent(
    QtGui.QMouseEvent(QtCore.QEvent.MouseButtonDblClick, QtCore.QPointF(5, 5), Qt.LeftButton, Qt.LeftButton, Qt.NoModifier)))
# bấm liên tục -> giận
pet._set("idle", 5)
for _ in range(5):
    pet.on_click()
print("  sau 5 lần bấm:", pet.state)
# giật mình khi chuột lao nhanh
pet._set("idle", 5)
pet.hover = False
pet.startle_cd = 0
cx = int(pet.px)
pet.cursor_prev = (cx + 90, int(pet.y - pet.sh / 2), time.time() - 0.01)   # tưởng như vừa ở xa
import winutil
orig = winutil.cursor_pos
winutil.cursor_pos = lambda: (cx + 20, int(pet.y - pet.sh / 2))
pet._mouse_ai(0.03)
print("  chuột lao tới:", pet.state)
winutil.cursor_pos = orig
run(1.5)
# vuốt ve
pet._set("idle", 5)
pet.hover = True
pet.hover_t = 1.0
pet.pet_cd = 0
pet.cursor_prev = None
pet._mouse_ai(0.03)
print("  rê chuột lên pet:", pet.state, "hạt:", len(pet.particles))
pet.hover = False
# cửa sổ mới
pet.known_wins = set()
pet.win_keys = set()
pet.last_newwin = 0
pet._set("idle", 5)
pet._note_windows([(123456, 100, 300, 600, 500)])
print("  cửa sổ mới ->", repr(pet.cur_bubble), "pending:", pet.pending_jump)
# ứng dụng
for t, proc in (("Spotify Premium", "spotify.exe"), ("Zoom Meeting", "zoom.exe"), ("x", "cmd.exe"), ("a", "notepad.exe")):
    print("  categorize", proc, "->", P.Pet.categorize(t.lower(), proc))

# bảng động tác mới
scenes = ["surprised", "angry", "dance", "peck", "twirl", "laugh", "think", "idle"]
pet.t_main.stop()
pet.t_slow.stop()
pet.t_surf.stop()
cell = None
rows = []
pet.cur_bubble = None
for name in scenes:
    row = []
    pet.state = {"surprised": "startle"}.get(name, name)
    pet.state_t = 99
    pet.on = ("g", 0)
    pet.squash = 0
    pet.anim_name, pet.anim_t = "", 0.0
    for i in range(4):
        pet.anim_t += 0.09 if i else 0.0
        pet.update()
        pm = pet.grab()
        row.append(pm.copy(QtCore.QRect(pet.W // 2 - pet.sw // 2 - 6, pet.H - pet.pad - pet.sh - 4, pet.sw + 12, pet.sh + 16)))
    rows.append((name, row))
cw, ch = rows[0][1][0].width(), rows[0][1][0].height()
sheet = QtGui.QImage(cw * 8 + 8, ((len(rows) + 1) // 2) * (ch + 16), QtGui.QImage.Format_ARGB32)
sheet.fill(QtGui.QColor(92, 132, 190))
qp = QtGui.QPainter(sheet)
qp.setPen(QtGui.QColor(255, 255, 255))
for i, (name, row) in enumerate(rows):
    ox, oy = (i % 2) * cw * 4, (i // 2) * (ch + 16)
    qp.drawText(ox + 3, oy + 12, name)
    for j, c in enumerate(row):
        qp.drawPixmap(ox + j * cw, oy + 15, c)
qp.end()
sheet.save(str(P.DATA / "newanims.png"))
print("LỖI:", errors if errors else "không có")
