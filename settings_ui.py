"""Cửa sổ Cài đặt: gom mọi tuỳ chọn (trước đây nằm rải rác trong menu chuột phải) vào một chỗ. Đổi là áp dụng ngay."""
import os
import shutil
import time
import zipfile
from pathlib import Path

from PyQt5 import QtCore, QtGui, QtWidgets
from PyQt5.QtCore import Qt

import commands
import ledger_ui
import winutil
from widgets import SettingsComboBox, SettingsSpinBox

VERSION = "1.0"
SIZES = [("Nhỏ", 0.7), ("Vừa", 1.0), ("Lớn", 1.4), ("Rất lớn", 1.9)]
SPEEDS = [("Chậm", 0.6), ("Bình thường", 1.0), ("Nhanh", 1.6)]
OPACITY = [("100%", 1.0), ("80%", 0.8), ("60%", 0.6)]
SOCIAL = [("Rất nhiều", 0.25), ("Nhiều (mặc định)", 0.5), ("Vừa", 1.0), ("Ít", 2.0), ("Rất ít", 4.0)]
SHARED_TOGGLES = [
    ("sound", "Âm thanh"), ("hide_fullscreen", "Ẩn khi có ứng dụng toàn màn hình"), ("walk_on_windows", "Đi trên thanh tiêu đề cửa sổ"),
    ("follow_mouse", "Thỉnh thoảng đi theo con trỏ chuột"), ("climb", "Leo trèo tường và cửa sổ"),
    ("desktop_icons", "Chơi với biểu tượng desktop"), ("react_mouse", "Tương tác chuột (giật mình, vuốt ve, giận)"),
    ("chatty", "Tự nói chuyện"),
]
MAIN_TOGGLES = [
    ("react_apps", "Phản ứng khi mở app / trang web (Facebook, YouTube, Teams...)"),
    ("react_windows", "Phản ứng khi mở cửa sổ mới / sao chép"),
    ("alerts", "Cảnh báo hệ thống: CPU, RAM, pin, mạng (Cú báo)"),
    ("reminders", "Nhắc uống nước, nghỉ mắt, vận động (Cú báo)"),
    ("chime", "Báo giờ mỗi tiếng (Cú báo)"),
    ("browser_notices", "Cú báo thông báo của trình duyệt"),
    ("notice_detail", "Cú đọc cả nội dung thông báo (tắt = chỉ báo có thông báo)"),
    ("chrome_links", "Mở link bằng Chrome"),
    ("foodie", "Tính cách ham ăn"),
    ("sleepy", "Ngủ khi bạn không dùng máy"),
]


def combo(items, current):
    cb = SettingsComboBox()
    best = 0
    for i, (label, val) in enumerate(items):
        cb.addItem(label, val)
        if abs(float(val) - float(current)) < 1e-6:
            best = i
    cb.setCurrentIndex(best)
    return cb


class SettingsDialog(QtWidgets.QDialog):
    def __init__(self, main):
        super().__init__(None)
        self.main = main
        self.fr = main.friends
        self.pets = list(self.fr.members) if self.fr is not None else [main]
        self.setWindowTitle("Cài đặt — Pet và các bạn")
        self.setWindowFlag(Qt.WindowStaysOnTopHint, True)
        self.setStyleSheet(ledger_ui.STYLE)
        self.resize(760, 620)
        root = QtWidgets.QVBoxLayout(self)
        self.tabs = QtWidgets.QTabWidget()
        root.addWidget(self.tabs, 1)
        self._tab_general()
        self._tab_friends()
        self._tab_helpers()
        self._tab_hotkeys()
        self._tab_system()
        close = QtWidgets.QPushButton("Đóng")
        close.clicked.connect(self.close)
        row = QtWidgets.QHBoxLayout()
        row.addStretch(1)
        row.addWidget(close)
        root.addLayout(row)

    # ------------------------------------------------------------------ tiện ích
    def set_all(self, key, value):
        """Đặt một cài đặt cho tất cả các pet và lưu."""
        for p in self.pets:
            p.cfg[key] = value
            p.save_cfg()

    def set_main(self, key, value):
        self.main.cfg[key] = value
        self.main.save_cfg()

    def _check(self, layout, key, label, all_pets):
        cb = QtWidgets.QCheckBox(label)
        cb.setChecked(bool(self.main.cfg.get(key, True)))
        cb.toggled.connect(lambda v, k=key: (self.set_all(k, bool(v)) if all_pets else self.set_main(k, bool(v)),
                                             self._after_toggle(k)))
        layout.addWidget(cb)
        return cb

    def _after_toggle(self, key):
        if key == "reminders":
            for p in self.pets:
                p._schedule_reminders()

    # ------------------------------------------------------------------ Chung
    def _tab_general(self):
        w = QtWidgets.QWidget()
        lay = QtWidgets.QVBoxLayout(w)
        form = QtWidgets.QFormLayout()
        cfg = self.main.cfg
        self.cb_size = combo(SIZES, cfg.get("size", 1.0))
        self.cb_speed = combo(SPEEDS, cfg.get("speed", 1.0))
        self.cb_opacity = combo(OPACITY, cfg.get("opacity", 1.0))
        form.addRow("Kích thước các bạn:", self.cb_size)
        form.addRow("Tốc độ di chuyển:", self.cb_speed)
        form.addRow("Độ trong suốt:", self.cb_opacity)
        lay.addLayout(form)
        self.cb_size.currentIndexChanged.connect(self._apply_size)
        self.cb_speed.currentIndexChanged.connect(lambda: self.set_all("speed", self.cb_speed.currentData()))
        self.cb_opacity.currentIndexChanged.connect(self._apply_opacity)
        lay.addWidget(QtWidgets.QLabel("Hành vi (áp dụng cho tất cả các bạn):"))
        for key, label in SHARED_TOGGLES:
            self._check(lay, key, label, True)
        lay.addStretch(1)
        self.tabs.addTab(w, "Chung")

    def _apply_size(self):
        self.set_all("size", self.cb_size.currentData())
        for p in self.pets:
            p._resize_pet()

    def _apply_opacity(self):
        self.set_all("opacity", self.cb_opacity.currentData())

    # ------------------------------------------------------------------ Các bạn
    def _tab_friends(self):
        w = QtWidgets.QWidget()
        lay = QtWidgets.QVBoxLayout(w)
        lay.addWidget(QtWidgets.QLabel("Các bạn đang có mặt:"))
        if self.fr is not None:
            names = {"penguin": "Cánh Cụt", "pig": "Heo Ú", "owl": "Cú Lười", "octopus": "Bạch Tuộc"}
            for p in self.fr.members:
                cb = QtWidgets.QCheckBox(f"Bạn {names.get(p.species, p.species)}")
                cb.setChecked(self.fr.enabled[p.species])
                cb.toggled.connect(lambda v, pp=p: self.fr.set_enabled(pp, bool(v)))
                lay.addWidget(cb)
        form = QtWidgets.QFormLayout()
        self.cb_social = combo(SOCIAL, self.main.cfg.get("social_gap", 0.5))
        self.cb_social.currentIndexChanged.connect(lambda: self.set_main("social_gap", self.cb_social.currentData()))
        form.addRow("Tần suất các bạn chơi với nhau:", self.cb_social)
        lay.addLayout(form)
        lay.addWidget(QtWidgets.QLabel("Ngủ sau khi bạn không dùng máy (cho từng bạn):"))
        grid = QtWidgets.QFormLayout()
        steps = [("30 giây", 30), ("1 phút", 60), ("2 phút", 120), ("4 phút", 240), ("10 phút", 600), ("30 phút", 1800),
                 ("1 tiếng", 3600)]
        names2 = {"penguin": "Cánh Cụt", "pig": "Heo", "owl": "Cú", "octopus": "Bạch Tuộc"}
        for p in self.pets:
            cb = combo(steps, p.cfg.get("sleep_after", 240))
            cb.currentIndexChanged.connect(lambda _=0, c=cb, pp=p: (pp.cfg.__setitem__("sleep_after", c.currentData()), pp.save_cfg()))
            grid.addRow(names2.get(p.species, p.species) + ":", cb)
        lay.addLayout(grid)
        lay.addStretch(1)
        self.tabs.addTab(w, "Các bạn")

    # ------------------------------------------------------------------ Trợ thủ
    def _tab_helpers(self):
        w = QtWidgets.QWidget()
        lay = QtWidgets.QVBoxLayout(w)
        for key, label in MAIN_TOGGLES:
            self._check(lay, key, label, key in ("chrome_links", "foodie", "sleepy"))
        form = QtWidgets.QFormLayout()
        rm = self.main.cfg.get("remind_minutes", {})
        self.rm_spins = {}
        for key, label in (("water", "Nhắc uống nước mỗi (phút, 0 = tắt):"), ("eyes", "Nhắc nghỉ mắt mỗi (phút):"),
                           ("stand", "Nhắc đứng dậy vận động mỗi (phút):")):
            sp = SettingsSpinBox()
            sp.setRange(0, 600)
            sp.setValue(int(rm.get(key, 0)))
            sp.valueChanged.connect(self._apply_remind)
            self.rm_spins[key] = sp
            form.addRow(label, sp)
        self.cb_engine = SettingsComboBox()
        cur = self.main.cfg.get("search_url", "")
        for i, (name, url) in enumerate(commands.SEARCH_ENGINES):
            self.cb_engine.addItem(name, url)
            if url == cur:
                self.cb_engine.setCurrentIndex(i)
        self.cb_engine.currentIndexChanged.connect(lambda: self.set_all("search_url", self.cb_engine.currentData()))
        form.addRow("Công cụ tìm kiếm của pet:", self.cb_engine)
        lay.addLayout(form)
        self.tabs.addTab(w, "Trợ thủ")

    def _apply_remind(self):
        vals = {k: sp.value() for k, sp in self.rm_spins.items()}
        self.set_all("remind_minutes", dict(vals))
        for p in self.pets:
            p._schedule_reminders()

    def _tab_hotkeys(self):
        w = QtWidgets.QWidget()
        lay = QtWidgets.QVBoxLayout(w)
        lay.addWidget(QtWidgets.QLabel("Cú pháp: ctrl+alt+p, f9, ctrl+shift+space ... (ctrl, alt, shift, win + một chữ/số, "
                                       "F1..F12, space, enter, home, end)"))
        self.hk_edits = {}
        form = QtWidgets.QFormLayout()
        for which, label, hid in (("hotkey", "Ẩn / hiện các bạn:", 1), ("ask_hotkey", "Gọi pet làm việc (ô gõ lệnh):", 2),
                                  ("panel_hotkey", "Mở Bảng điều khiển:", 3)):
            ed = QtWidgets.QLineEdit(self.main.cfg.get(which, ""))
            btn = QtWidgets.QPushButton("Áp dụng")
            row = QtWidgets.QHBoxLayout()
            row.addWidget(ed, 1)
            row.addWidget(btn)
            form.addRow(label, row)
            self.hk_edits[which] = ed
            btn.clicked.connect(lambda _=False, wk=which, h=hid: self._apply_hotkey(wk, h))
        lay.addLayout(form)
        self.lbl_hk = QtWidgets.QLabel("")
        lay.addWidget(self.lbl_hk)
        lay.addWidget(QtWidgets.QLabel("Phím mở pet khi chưa chạy: dùng lối tắt \"Penguin Pet\" trên Desktop "
                                       "(đổi ở Properties → Shortcut key)."))
        lay.addStretch(1)
        self.tabs.addTab(w, "Phím tắt")

    def _apply_hotkey(self, which, hid):
        from config import parse_hotkey
        spec = self.hk_edits[which].text().strip().lower()
        if not spec or parse_hotkey(spec) is None:
            self.lbl_hk.setText("Phím tắt không hợp lệ.")
            return
        self.set_main(which, spec)
        if self.main.hk is not None:
            self.main.hk.set_spec(hid, spec)
        self.lbl_hk.setText(f"Đã đổi thành {spec.title()}.")

    # ------------------------------------------------------------------ Hệ thống
    def _tab_system(self):
        w = QtWidgets.QWidget()
        lay = QtWidgets.QVBoxLayout(w)
        self.cb_auto = QtWidgets.QCheckBox("Tự khởi động cùng Windows")
        self.cb_auto.setChecked(winutil.autostart_enabled())
        self.cb_auto.toggled.connect(self._apply_autostart)
        lay.addWidget(self.cb_auto)
        from config import DATA, ROOT
        lay.addWidget(QtWidgets.QLabel(f"Thư mục dữ liệu: {DATA}"))
        row = QtWidgets.QHBoxLayout()
        b_open = QtWidgets.QPushButton("Mở thư mục dữ liệu")
        b_back = QtWidgets.QPushButton("Sao lưu dữ liệu...")
        b_rest = QtWidgets.QPushButton("Khôi phục từ bản sao lưu...")
        for b in (b_open, b_back, b_rest):
            row.addWidget(b)
        lay.addLayout(row)
        b_open.clicked.connect(lambda: os.startfile(str(DATA)))
        b_back.clicked.connect(self._backup)
        b_rest.clicked.connect(self._restore)
        self.lbl_sys = QtWidgets.QLabel("")
        self.lbl_sys.setWordWrap(True)
        lay.addWidget(self.lbl_sys)
        lay.addStretch(1)
        about = QtWidgets.QLabel(f"Pet và các bạn — phiên bản {VERSION}\nCánh Cụt (phẫn nộ), Heo (háu ăn), Cú (lười), "
                                 "Bạch Tuộc (tham lam).\nDữ liệu chỉ nằm trên máy của bạn.")
        lay.addWidget(about)
        self.tabs.addTab(w, "Hệ thống")

    def _apply_autostart(self, on):
        from config import ROOT
        try:
            winutil.set_autostart(bool(on), str(ROOT / "pet.py"))
        except Exception as ex:
            self.lbl_sys.setText(f"Không đổi được: {ex}")

    def _backup(self):
        from config import DATA
        path, _ = QtWidgets.QFileDialog.getSaveFileName(self, "Sao lưu dữ liệu", f"pet_backup_{time.strftime('%Y%m%d')}.zip",
                                                        "Zip (*.zip)")
        if not path:
            return
        for p in self.pets:
            p.save_all()
        with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
            for f in Path(DATA).glob("*.json"):
                z.write(f, f.name)
        self.lbl_sys.setText(f"Đã sao lưu: {path}")

    def _restore(self):
        from config import DATA
        path, _ = QtWidgets.QFileDialog.getOpenFileName(self, "Khôi phục dữ liệu", "", "Zip (*.zip)")
        if not path:
            return
        if QtWidgets.QMessageBox.question(self, "Khôi phục", "Ghi đè dữ liệu hiện tại bằng bản sao lưu này?\n"
                                          "(cần khởi động lại pet sau đó)") != QtWidgets.QMessageBox.Yes:
            return
        with zipfile.ZipFile(path) as z:
            for name in z.namelist():
                if name.endswith(".json") and "/" not in name and "\\" not in name:
                    (Path(DATA) / name).write_bytes(z.read(name))
        self.lbl_sys.setText("Đã khôi phục. Hãy thoát và mở lại pet để dùng dữ liệu mới.")
