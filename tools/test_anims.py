"""Ép pet qua từng động tác và lưu ảnh để kiểm tra bằng mắt."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import pet as P
from PyQt5 import QtCore, QtGui, QtWidgets
from PyQt5.QtCore import Qt

QtWidgets.QApplication.setAttribute(Qt.AA_DisableHighDpiScaling, True)
app = QtWidgets.QApplication(sys.argv)
pet = P.Pet(app)
pet.cfg["follow_mouse"] = False
pet.cfg["react_apps"] = False
pet.cfg["sleepy"] = False
pet.t_main.stop()          # ta tự điều khiển thời gian
pet.t_slow.stop()
pet.t_surf.stop()

SCENES = [
    ("idle", {}), ("walk", {}), ("run", {}), ("sit", {}), ("sleep", {}), ("happy", {}),
    ("wave", {}), ("eat", {}), ("stretch", {}), ("dizzy", {}), ("jump", dict(vy=-400)),
    ("fall", dict(vy=300)), ("drag", {}),
]
imgs = []
pet.cur_bubble = "Xin chào! Mình là chim cánh cụt."
pet.cur_bubble_t = 999
for name, extra in SCENES:
    pet.state = name
    pet.state_t = 99
    pet.on = ("g", 0)
    pet.anim_name, pet.anim_t = "", 0.0
    pet.vx = pet.vy = 0
    for k, v in extra.items():
        setattr(pet, k, v)
    row = []
    for i in range(3):
        pet.anim_t += 0.17
        pet.t += 0.17
        pet.update()
        pm = pet.grab()
        crop = pm.copy(QtCore.QRect(pet.W // 2 - pet.sw // 2 - 20, pet.H - pet.pad - pet.sh - 10, pet.sw + 40, pet.sh + 30))
        row.append(crop)
    imgs.append((name, row))

cell_w, cell_h = imgs[0][1][0].width(), imgs[0][1][0].height()
cols = 3
cols_per_row = 2   # hai động tác mỗi hàng
rows = (len(imgs) + cols_per_row - 1) // cols_per_row
sheet = QtGui.QImage(cell_w * cols * cols_per_row + 10, rows * (cell_h + 18), QtGui.QImage.Format_ARGB32)
sheet.fill(QtGui.QColor(92, 132, 190))
p = QtGui.QPainter(sheet)
p.setPen(QtGui.QColor(255, 255, 255))
for i, (name, row) in enumerate(imgs):
    ox = (i % cols_per_row) * cell_w * cols
    oy = (i // cols_per_row) * (cell_h + 18)
    p.drawText(ox + 4, oy + 12, name)
    for j, c in enumerate(row):
        p.drawPixmap(ox + j * cell_w, oy + 16, c)
p.end()
sheet.save(str(P.DATA / "anims.png"))
print("ok", sheet.width(), sheet.height())
