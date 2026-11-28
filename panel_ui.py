"""Bảng điều khiển: mọi việc hay dùng trong MỘT cửa sổ, không cần chuột phải vào pet.
Mở bằng: bấm vào biểu tượng ở khay hệ thống, phím tắt (mặc định Ctrl+Alt+M), hoặc mở lại chương trình (lối tắt Desktop).

Bố cục: tab "Tổng quan" (trắng đen, việc chung: tóm tắt, gõ lệnh nhanh, macro, nhắc việc, hẹn giờ, chơi chung)
        + mỗi pet một tab riêng, tô màu đặc trưng của pet (chỉ số sống, việc pet phụ trách, chăm sóc, làm trò, cài đặt riêng).
Bảng tự cập nhật: chỉ số chạy theo thời gian thực; macro / nhắc việc / các bạn đổi ở nơi khác thì tab đó tự dựng lại."""
import html
import re
import time
from datetime import date

from PyQt5 import QtCore, QtGui, QtSvg, QtWidgets
from PyQt5.QtCore import Qt

import assistant
import friends as F
import ledger
from command_ui import CommandBox
from widgets import SettingsComboBox
from habitat_ui import Habitat, LANDMARKS, PROPS
from config import APP_NAME, ASSETS, BADGE_ART, BUBBLE_THEME, FAT_LABELS, FOODS, SPECIES

PET_ORDER = ("penguin", "pig", "owl", "octopus")
PET_INFO = {
    "penguin": ("Phẫn nộ: hay cáu, dễ nổi cơn thịnh nộ", "Phụ trách macro và lệnh gõ"),
    "pig": ("Háu ăn, dễ béo, đốt mỡ chậm", "Phụ trách dọn thư mục Tải xuống"),
    "owl": ("Lười, hay ngủ, biết bay", "Phụ trách nhắc việc và thông báo trình duyệt"),
    "octopus": ("Tham lam: gom xu, giành đồ ăn, biết ngụp lặn", "Phụ trách sổ chi tiêu"),
}
# các khoá cài đặt riêng của từng pet được hiện trong tab (đổi ở nơi khác thì tab tự dựng lại)
PET_TOGGLES = (("Âm thanh", "sound"), ("Tự nói chuyện", "chatty"), ("Đi trên cửa sổ", "walk_on_windows"),
               ("Thỉnh thoảng đi theo chuột", "follow_mouse"), ("Leo trèo tường và cửa sổ", "climb"),
               ("Phản ứng theo ứng dụng", "react_apps"), ("Tương tác chuột (giật mình, vuốt ve)", "react_mouse"),
               ("Tính cách ham ăn", "foodie"), ("Nhắc nhở nước / mắt / vận động", "reminders"),
               ("Cảnh báo hệ thống (CPU/RAM/pin/mạng)", "alerts"), ("Ẩn khi mở ứng dụng toàn màn hình", "hide_fullscreen"),
               ("Báo giờ mỗi tiếng", "chime"), ("Ngủ khi không dùng máy", "sleepy"),
               ("Phản ứng khi mở cửa sổ mới / sao chép", "react_windows"), ("Chơi với biểu tượng desktop", "desktop_icons"),
               ("Mở liên kết bằng Chrome", "chrome_links"))
PET_COMBOS = (
    ("Kích thước", "size", (("Nhỏ", 0.7), ("Vừa", 1.0), ("Lớn", 1.4), ("Rất lớn", 1.9)), 1.0),
    ("Tốc độ", "speed", (("Chậm", 0.6), ("Bình thường", 1.0), ("Nhanh", 1.6)), 1.0),
    ("Độ trong suốt", "opacity", (("100%", 1.0), ("80%", 0.8), ("60%", 0.6)), 1.0),
    ("Ngủ khi không dùng máy", "sleep_after", (("30 giây", 30), ("1 phút", 60), ("2 phút", 120), ("4 phút", 240),
                                               ("10 phút", 600), ("30 phút", 1800), ("1 tiếng", 3600)), 240),
)
TRICKS = (("Nhảy múa", "do_dance"), ("Lộn nhào", "do_twirl"), ("Vẫy chào", "do_wave"), ("Vươn vai", "do_stretch"),
          ("Cười ha hả", "do_laugh"), ("Giả vờ giận", "do_angry"), ("Leo trèo", "go_climb"),
          ("Ghé biểu tượng desktop", "go_icon"), ("Tập thể dục (đốt mỡ)", "do_exercise"))
TALKS = (("Nói gì đó đi", "chat_now"), ("Kể chuyện cười", "tell_joke"), ("Khen mình đi", "compliment"),
         ("Mấy giờ rồi?", "tell_time"), ("Cân nặng bao nhiêu?", "tell_weight"))

# ---------------------------------------------------------------------------------------- giao diện
NEUTRAL_STYLE = """
QDialog { background: #f5effd; }
QWidget#page { background: #f5effd; }
QScrollArea { background: #f5effd; border: none; }
QLabel { color: #111111; }
QLabel#h1 { font-size: 20px; font-weight: bold; }
QLabel#section { color:#483478; font-weight: bold; font-size: 13px; padding-top: 10px; border-bottom: 1px solid #d4c3ed; }
QLabel#muted { color: #666666; font-size: 11px; }
QLabel#big { font-size: 16px; font-weight: bold; }
QFrame#card, QFrame#row { border: 1px solid #111111; border-radius: 8px; background: #fafafa; }
QFrame#card QLabel, QFrame#row QLabel { border: none; background: transparent; }
QTabWidget::pane { border: 0; background: #f5effd; }
QTabBar::tab { background: #eeeeee; color: #111111; padding: 7px 10px; border: 1px solid #111111; border-bottom: none;
               border-top-left-radius: 6px; border-top-right-radius: 6px; margin-right: 2px; }
QTabBar::tab:selected { background: #111111; color: #ffffff; font-weight: bold; }
QPushButton { background: #62459d; color: #ffffff; border: 1px solid #523687; border-radius: 7px; padding: 6px 12px; }
QPushButton:hover { background: #7755b7; }
QPushButton:disabled { background: #cccccc; border-color: #cccccc; color: #888888; }
QPushButton#ghost { background: #ffffff; color: #111111; }
QPushButton#ghost:hover { background: #e8e8e8; }
QPushButton#danger { background: #ffffff; color: #111111; border: 2px solid #111111; font-weight: bold; }
QPushButton#danger:hover { background: #111111; color: #ffffff; }
QLineEdit, QComboBox, QPlainTextEdit, QSpinBox { background: #ffffff; color: #111111; border: 1px solid #111111;
                                                 border-radius: 4px; padding: 4px; }
QCheckBox { color: #111111; }
QProgressBar { border: 1px solid #111111; border-radius: 4px; text-align: center; background: #ffffff; color: #111111; height: 16px; }
QProgressBar::chunk { background: #111111; }
"""


def _rgb(c):
    return QtGui.QColor(*c)


def pet_style(species):
    """Bảng màu của riêng pet, lấy từ màu khung chat / huy hiệu của pet đó."""
    th = BUBBLE_THEME[species]
    border, fill, text, soft = _rgb(th["border"]), _rgb(th["fill"]), _rgb(th["text"]), _rgb(th["badge_bg"])
    return f"""
QWidget#page {{ background: {fill.name()}; }}
QScrollArea {{ background: {fill.name()}; border: none; }}
QLabel {{ color: {text.name()}; }}
QLabel#h1 {{ font-size: 20px; font-weight: bold; color: {border.name()}; }}
QLabel#section {{ font-weight: bold; font-size: 13px; color: {border.name()}; padding-top: 10px;
                  border-bottom: 2px solid {border.name()}; }}
QLabel#muted {{ color: {text.lighter(150).name()}; font-size: 11px; }}
QLabel#big {{ font-size: 15px; font-weight: bold; color: {border.name()}; }}
QFrame#card {{ border: 2px solid {border.name()}; border-radius: 8px; background: {soft.lighter(118).name()}; }}
QFrame#card QLabel {{ border: none; background: transparent; }}
QPushButton {{ background: {border.name()}; color: #ffffff; border: 2px solid {border.darker(130).name()};
               border-radius: 6px; padding: 6px 12px; }}
QPushButton:hover {{ background: {border.lighter(125).name()}; }}
QPushButton:disabled {{ background: {soft.name()}; border-color: {soft.name()}; color: #ffffff; }}
QPushButton#ghost {{ background: {soft.name()}; color: {text.name()}; border-color: {border.name()}; }}
QPushButton#ghost:hover {{ background: {soft.lighter(115).name()}; }}
QComboBox, QLineEdit, QSpinBox {{ background: #ffffff; color: {text.name()}; border: 2px solid {soft.darker(115).name()};
                                  border-radius: 5px; padding: 3px; }}
QCheckBox {{ color: {text.name()}; }}
QProgressBar {{ border: 2px solid {border.name()}; border-radius: 5px; text-align: center; background: #ffffff;
                color: {text.name()}; height: 16px; }}
QProgressBar::chunk {{ background: {border.lighter(130).name()}; border-radius: 3px; }}
"""


def badge_pixmap(species, scale=6):
    """Mặt pet vẽ pixel (cùng hình với huy hiệu ở khung chat)."""
    th, art = BUBBLE_THEME[species], BADGE_ART[species]
    pad = 2
    size = (max(len(r) for r in art) + 2 * pad) * scale
    pm = QtGui.QPixmap(size, size)
    pm.fill(Qt.transparent)
    p = QtGui.QPainter(pm)
    p.setRenderHint(QtGui.QPainter.Antialiasing)
    p.setPen(Qt.NoPen)
    p.setBrush(_rgb(th["badge_bg"]))
    p.drawRoundedRect(0, 0, size, size, scale * 2, scale * 2)
    for y, row in enumerate(art):
        for x, ch in enumerate(row):
            col = th["icon"].get(ch)
            if col:
                p.fillRect((x + pad) * scale, (y + pad) * scale, scale, scale, _rgb(col))
    p.end()
    return pm


def mmss(sec):
    sec = max(0, int(sec))
    return f"{sec // 60}:{sec % 60:02d}"


def parse_items(text):
    """Một mục mỗi dòng (hoặc cách nhau bằng dấu phẩy / chấm phẩy)."""
    return [x.strip() for x in re.split(r"[\n,;]", text) if x.strip()]


class MacroDialog(QtWidgets.QDialog):
    """Thêm / sửa một macro: tên + danh sách mục (app, trang web, địa chỉ)."""

    def __init__(self, parent, name="", items=(), taken=()):
        super().__init__(parent)
        self.taken = set(taken)
        self.setWindowTitle("Sửa macro" if name else "Thêm macro")
        self.setWindowFlag(Qt.WindowStaysOnTopHint, True)
        self.resize(460, 340)
        lay = QtWidgets.QVBoxLayout(self)
        lay.addWidget(QtWidgets.QLabel("Tên macro (gõ \"mở <tên>\" để chạy):"))
        self.name = QtWidgets.QLineEdit(name)
        lay.addWidget(self.name)
        lay.addWidget(QtWidgets.QLabel("Các mục, mỗi dòng một mục (tên app trên máy, trang quen thuộc như gmail / "
                                       "youtube / github, hoặc địa chỉ web):"))
        self.items = QtWidgets.QPlainTextEdit("\n".join(items))
        lay.addWidget(self.items, 1)
        row = QtWidgets.QHBoxLayout()
        row.addStretch(1)
        ok = QtWidgets.QPushButton("Lưu")
        cancel = QtWidgets.QPushButton("Huỷ")
        cancel.setObjectName("ghost")
        row.addWidget(cancel)
        row.addWidget(ok)
        lay.addLayout(row)
        ok.clicked.connect(self.accept)
        cancel.clicked.connect(self.reject)

    def accept(self):
        name = self.name.text().strip()
        if not name or not parse_items(self.items.toPlainText()):
            QtWidgets.QMessageBox.warning(self, "Thiếu thông tin", "Cần có tên và ít nhất một mục.")
            return
        if name in self.taken:
            QtWidgets.QMessageBox.warning(self, "Trùng tên", f'Đã có macro "{name}". Hãy chọn tên khác.')
            return
        super().accept()

    def data(self):
        return self.name.text().strip(), parse_items(self.items.toPlainText())


def panel_icon(key):
    shapes = {
        "focus": ('<path d="M3 6Q3 2 7 2L9 4 5 8Z M21 6Q21 2 17 2L15 4 19 8Z" fill="#ffbdde"/>'
                  '<path d="M7 19l-2 3m12-3l2 3" stroke="#ffd5ed"/>'
                  '<circle cx="12" cy="13" r="8" fill="#cbb6ff" stroke="#fff0fa"/>'
                  '<circle cx="12" cy="13" r="6.1" fill="#fff6e3" stroke="none"/>'
                  '<path d="M12 8.9V13l2 1.2" stroke="#62408c" stroke-width="1.25"/>'
                  '<ellipse cx="8.7" cy="14.8" rx="1.1" ry=".65" fill="#f5a1c4" stroke="none"/>'
                  '<ellipse cx="15.3" cy="14.8" rx="1.1" ry=".65" fill="#f5a1c4" stroke="none"/>'
                  '<path d="M10.9 16q1.1 1 2.2 0" stroke="#945180" stroke-width=".8"/>'),
        "back": '<path d="M20 12H4m7-7-7 7 7 7"/>',
        "overview": '<path d="M3 11l9-7 9 7M6 10v10h12V10M10 20v-6h4v6"/>',
        "pets": '<ellipse cx="12" cy="16" rx="5" ry="4"/><circle cx="5" cy="11" r="2"/><circle cx="9" cy="6" r="2"/><circle cx="15" cy="6" r="2"/><circle cx="19" cy="11" r="2"/>',
        "games": '<path d="M8 8h8q4 0 5 8 0 4-3 3l-4-3h-4l-4 3q-3 1-3-3 1-8 5-8zM8 10v5m-2-2h4m5-1h1m2 2h1"/>',
        "reminders": '<rect x="4" y="6" width="16" height="15" rx="3"/><path d="M8 3v6m8-6v6M4 11h16m-12 4h2m4 0h2m-8 3h2"/>',
        "macros": '<rect x="3" y="5" width="18" height="14" rx="3"/><path d="M7 9l3 3-3 3m6 0h4"/>',
        "downloads": '<path d="M3 8h7l2 2h9v10H3zM12 3v12m-3-3l3 3 3-3"/>',
        "money": '<rect x="3" y="6" width="18" height="13" rx="3"/><path d="M16 10h5v5h-5q-4-2.5 0-5zM5 6l11-3"/>',
        "settings": '<path d="M5 6h14M5 12h14M5 18h14"/><circle cx="9" cy="6" r="2" fill="#6650a2"/><circle cx="15" cy="12" r="2" fill="#6650a2"/><circle cx="10" cy="18" r="2" fill="#6650a2"/>',
        "weather": '<circle cx="15" cy="8" r="4" fill="#ffe39d"/><path d="M15 2v1m6 5h1M5 18q-4-1-2-5 1-2 4-2 2-5 6-2 2 1 2 4 5 0 5 3 0 2-3 2z" fill="#c0d9ff"/>',
        "owner": '<path d="M12 20 4 12C-1 6 8 2 12 8c4-6 13-2 8 4z" fill="#f2a4d4"/>',
    }
    svg = ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24">'
           '<g fill="none" stroke="#fff0fa" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round">'
           + shapes[key] + '</g></svg>')
    pix = QtGui.QPixmap(48, 48)
    pix.fill(Qt.transparent)
    painter = QtGui.QPainter(pix)
    QtSvg.QSvgRenderer(QtCore.QByteArray(svg.encode("utf-8"))).render(painter)
    painter.end()
    return QtGui.QIcon(pix)


class WrapButton(QtWidgets.QPushButton):
    def __init__(self, text, left=False):
        super().__init__(text)
        self.left = left
        policy = QtWidgets.QSizePolicy(QtWidgets.QSizePolicy.Ignored, QtWidgets.QSizePolicy.Minimum)
        policy.setHeightForWidth(True)
        self.setSizePolicy(policy)
        self.setMinimumHeight(42)

    def heightForWidth(self, width):
        available = max(30, width - 22 - (self.iconSize().width() + 8 if not self.icon().isNull() else 0))
        measured = self.fontMetrics().boundingRect(QtCore.QRect(0, 0, available, 2000),
                                                   Qt.TextWordWrap | Qt.TextWrapAnywhere, self.text())
        return max(42, measured.height() + 14)

    def paintEvent(self, event):
        option = QtWidgets.QStyleOptionButton()
        self.initStyleOption(option)
        option.text = ""
        option.icon = QtGui.QIcon()
        painter = QtWidgets.QStylePainter(self)
        painter.drawControl(QtWidgets.QStyle.CE_PushButton, option)
        bounds = self.rect().adjusted(10, 5, -10, -5)
        if not self.icon().isNull():
            width, height = self.iconSize().width(), self.iconSize().height()
            self.icon().paint(painter, QtCore.QRect(bounds.left(), (self.height() - height) // 2, width, height))
            bounds.adjust(width + 8, 0, 0, 0)
        color = "#71657d" if not self.isEnabled() else "#493468" if self.objectName() == "ghost" else "#fff7ff"
        painter.setPen(QtGui.QColor(color))
        alignment = Qt.AlignLeft if self.left else Qt.AlignHCenter
        painter.drawText(bounds, alignment | Qt.AlignVCenter | Qt.TextWordWrap | Qt.TextWrapAnywhere, self.text())
        painter.end()


class PetScene(QtWidgets.QWidget):
    pet_selected = QtCore.pyqtSignal(str)
    habitat_status = QtCore.pyqtSignal(str)

    def __init__(self, key, pets):
        super().__init__()
        self.pets = pets
        self.key = key
        self.controls = []
        self.sprites = []
        for pet in pets:
            frame = pet.frames["idle"][0][0]
            visible = QtGui.QRegion(frame.mask()).boundingRect()
            self.sprites.append(frame.copy(visible) if not visible.isEmpty() else frame)
        self.setMinimumHeight(390 if key == "overview" else 475)
        self.scene = QtGui.QPixmap(str(ASSETS / f"pet-scene-{key}.png"))
        self.panorama = QtGui.QPixmap(str(ASSETS / f"pet-wide-{key}.png"))
        self.habitat = Habitat(self, pets[0]) if key in LANDMARKS and pets else None
        if self.habitat:
            self.setMouseTracking(True)
        if key == "overview" and pets:
            self.setCursor(Qt.PointingHandCursor)

    def showEvent(self, event):
        super().showEvent(event)
        if self.habitat and (self.habitat.destination or self.habitat.guest or self.habitat.traces):
            self.habitat.timer.start()

    def mouseMoveEvent(self, event):
        if self.habitat:
            index = self.habitat.pick(self._art_rect(), event.pos())
            prop = self.habitat.pick_prop(self._art_rect(), event.pos())
            touching = self.habitat.sprite_bounds.contains(QtCore.QPointF(event.pos()))
            self.setCursor(Qt.PointingHandCursor if index is not None or prop is not None or touching else Qt.ArrowCursor)
            label = (PROPS[self.key][prop][0] if prop is not None else
                     "Chạm nhẹ vào pet" if touching else self.habitat.landmarks[index].name if index is not None else "")
            self.setToolTip(label)
            if index != self.habitat.hovered:
                self.habitat.hovered = index
                self.update()
        super().mouseMoveEvent(event)

    def leaveEvent(self, event):
        if self.habitat:
            self.habitat.hovered = None
            self.update()
        super().leaveEvent(event)

    def add_control(self, key, label, action, *, left=False):
        button = QtWidgets.QToolButton(self)
        button.setText(label.replace(" với ", "\nvới "))
        button.setToolTip(label)
        button.setAccessibleName(label)
        button.setToolButtonStyle(Qt.ToolButtonTextUnderIcon)
        button.setIcon(panel_icon(key))
        button.setIconSize(QtCore.QSize(27, 27))
        button.setFixedSize(90, 90)
        button.setStyleSheet("QToolButton{background:#6955a8;color:white;border:2px solid #f6e5ff;"
                             "border-radius:45px;font-weight:600;padding:6px;}"
                             "QToolButton:hover{background:#8e6ed3;}")
        button.clicked.connect(lambda checked=False: action())
        button.setProperty("alignLeft", left)
        self.controls.append(button)

    def resizeEvent(self, event):
        super().resizeEvent(event)
        art = self._art_rect()
        right_index = 0
        for button in self.controls:
            if button.property("alignLeft"):
                x = art.left() + 16
            else:
                x = art.right() - 105 - right_index * 100
                right_index += 1
            button.move(x, art.top() + 16)

    def mousePressEvent(self, event):
        if self.habitat and event.button() == Qt.LeftButton:
            art = self._art_rect()
            prop = self.habitat.pick_prop(art, event.pos())
            index = self.habitat.pick(art, event.pos())
            near_marker = index is not None and (self.habitat.marker(art, index).toPoint() - event.pos()).manhattanLength() <= 15
            if prop is not None and not near_marker:
                self.habitat.use_prop(prop)
                return
            if not near_marker and self.habitat.sprite_bounds.contains(QtCore.QPointF(event.pos())):
                self.habitat.touch()
                return
            if index is not None:
                self.habitat.go(index)
                return
        if self.key == "overview" and event.button() == Qt.LeftButton:
            for index, pet in enumerate(self.pets):
                if self._sprite_box(index).contains(event.pos()):
                    self.pet_selected.emit(pet.species)
                    return
        super().mousePressEvent(event)

    def _sprite_box(self, index):
        count = len(self.pets)
        art = self._art_rect()
        column = art.width() / count
        size = min(int(column * .98), 220 if count > 1 else 315, int(art.height() * .67))
        center = art.left() + int(column * (index + .5))
        foot = art.bottom() - max(12, int(art.height() * .075))
        return QtCore.QRect(center - size // 2, foot - size, size, size)

    def _art_rect(self):
        available = self.rect().adjusted(4, 4, -4, -4)
        if self.scene.isNull() or available.isEmpty():
            return available
        size = self.scene.size().scaled(available.size(), Qt.KeepAspectRatio)
        art = QtCore.QRect(QtCore.QPoint(), size)
        art.moveCenter(available.center())
        return art

    def paintEvent(self, event):
        p = QtGui.QPainter(self)
        p.setRenderHint(QtGui.QPainter.Antialiasing)
        bounds = self.rect()
        path = QtGui.QPainterPath()
        path.addRoundedRect(QtCore.QRectF(bounds), 16, 16)
        p.fillPath(path, QtGui.QColor("#393363"))
        art = self._art_rect()
        if not self.panorama.isNull() and art.left() > 5:
            p.save()
            p.setClipPath(path)
            wide_width = max(bounds.width(), round(self.panorama.width() * art.height() / self.panorama.height()))
            target = QtCore.QRect((bounds.width() - wide_width) // 2, art.top(), wide_width, art.height())
            p.drawPixmap(target, self.panorama)
            p.restore()
        elif not self.scene.isNull():
            p.setRenderHint(QtGui.QPainter.SmoothPixmapTransform, False)
            p.drawPixmap(art, self.scene)
        if self.habitat:
            self.habitat.paint(p, art)
            p.end()
            return
        sprite_height = min((self._sprite_box(i).width() * sprite.height() // max(1, sprite.width())
                             for i, sprite in enumerate(self.sprites)), default=0)
        for i, sprite in enumerate(self.sprites):
            box = self._sprite_box(i)
            if box.isEmpty():
                continue
            center, foot = box.center().x(), box.bottom()
            height = min(box.height(), sprite_height)
            if height < 1:
                continue
            sprite = sprite.scaledToHeight(height, Qt.FastTransformation)
            p.setPen(Qt.NoPen)
            p.setBrush(QtGui.QColor(29, 23, 59, 100))
            p.drawEllipse(QtCore.QPointF(center, foot - 1), sprite.width() * .43, 7)
            p.drawPixmap(center - sprite.width() // 2, foot - sprite.height(), sprite)


class ControlPanel(QtWidgets.QDialog):
    def __init__(self, main):
        super().__init__(None)
        self.main = main
        self.fr = main.friends
        self._busy = 0                      # >0 khi đang chạy một hành động (hộp thoại): tạm ngừng dựng lại
        self._pages = {}
        self._command_draft = ""
        self._command_target = None
        self._page_history = []
        self._focus_work = 25
        self._focus_break = 5
        self._focus_macro = None
        self.setWindowTitle("Pets")
        self.setWindowFlags(Qt.Window | Qt.WindowTitleHint | Qt.WindowSystemMenuHint
                            | Qt.WindowMinMaxButtonsHint | Qt.WindowCloseButtonHint)
        self.setWindowFlag(Qt.WindowStaysOnTopHint, True)
        self.setStyleSheet(NEUTRAL_STYLE)
        self.resize(1050, 690)
        self.setMinimumSize(620, 490)
        outer = QtWidgets.QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        content = QtWidgets.QHBoxLayout()
        content.setSpacing(0)
        outer.addLayout(content, 1)
        rail = QtWidgets.QFrame()
        rail.setObjectName("petRail")
        rail.setFixedWidth(186)
        rail.setStyleSheet("""
            QFrame#petRail {background:#352b68;}
            QLabel#petBrand {color:white; font-size:30px; font-weight:800; padding:8px;}
            QPushButton {text-align:left; color:#f5efff; background:transparent; border:0;
                         border-radius:9px; padding:9px 10px; font-weight:600;}
            QPushButton:hover, QPushButton:checked {background:#7855cb; color:white;}
        """)
        nav = QtWidgets.QVBoxLayout(rail)
        nav.setContentsMargins(11, 10, 11, 16)
        nav.setSpacing(3)
        title = QtWidgets.QLabel("Pets")
        title.setObjectName("petBrand")
        nav.addWidget(title)
        content.addWidget(rail)
        pages = QtWidgets.QVBoxLayout()
        pages.setContentsMargins(0, 0, 0, 0)
        pages.setSpacing(0)
        content.addLayout(pages, 1)
        self._back_button = QtWidgets.QToolButton()
        self._back_button.setIcon(panel_icon("back"))
        self._back_button.setIconSize(QtCore.QSize(21, 21))
        self._back_button.setFixedSize(38, 38)
        self._back_button.setToolTip("Quay lại (Alt+←)")
        self._back_button.setAccessibleName("Quay lại")
        self._back_button.setStyleSheet("QToolButton{background:#62459d;border:1px solid #523687;border-radius:19px;}"
                                        "QToolButton:hover{background:#7855cb;}"
                                        "QToolButton:focus{border:2px solid #b99bf0;}")
        self._back_button.setShortcut(QtGui.QKeySequence("Alt+Left"))
        self._back_button.clicked.connect(self._go_back)
        self._back_button.hide()
        header = QtWidgets.QHBoxLayout()
        header.addSpacing(16)
        header.addWidget(self._back_button)
        header.addStretch(1)
        pages.addLayout(header)
        self.tabs = QtWidgets.QTabWidget()
        self.tabs.setIconSize(QtCore.QSize(24, 24))
        self.tabs.setUsesScrollButtons(False)
        self.tabs.tabBar().hide()
        pages.addWidget(self.tabs, 1)

        self._add_page("overview", "Tổng quan", self._build_overview, self._sig_overview)
        for sp in PET_ORDER:
            pet = self._pet(sp)
            if pet is None:
                continue
            page = self._add_page(sp, SPECIES[sp]["name"], lambda s=sp: self._build_pet(s),
                                  lambda s=sp: self._sig_pet(s), style=pet_style(sp))
            self.tabs.setTabIcon(self.tabs.indexOf(page["scroll"]), QtGui.QIcon(badge_pixmap(sp, 4)))
        for key, title, build in (
            ("pets", "Các Pet", self._build_pets), ("games", "Mini Game", self._build_games),
            ("reminders", "Nhắc nhở", self._build_reminders),
            ("downloads", "Quản lý Downloads", self._build_downloads), ("money", "Chi tiêu", self._build_money),
            ("settings", "Cài đặt", self._build_settings), ("weather", "Thời tiết", self._weather_tools),
            ("owner", "Tương tác với chủ", self._owner_tools),
        ):
            self._add_page(key, title, build, self._sig_overview)
        self._add_page("macros", "Macro / Ứng dụng", self._build_macros, self._sig_macros)
        for sp in PET_ORDER:
            if self._pet(sp) is not None:
                self._add_page("settings_" + sp, SPECIES[sp]["name"], lambda s=sp: self._build_pet_settings(s),
                               lambda s=sp: self._sig_pet(s), style=pet_style(sp))
        self._rebuild_page("overview")

        self._nav_buttons = {}
        for key, label in (("overview", "Trang chủ"), ("pets", "Các Pet"),
                           ("games", "Mini Game"), ("reminders", "Nhắc nhở"),
                           ("macros", "Macro / Ứng dụng"), ("downloads", "Quản lý Downloads"),
                           ("money", "Chi tiêu"), ("settings", "Cài đặt")):
            button = WrapButton(label, left=True)
            button.setIcon(panel_icon(key))
            button.setIconSize(QtCore.QSize(24, 24))
            button.setCheckable(True)
            button.clicked.connect(lambda _, k=key: self._navigate(k))
            nav.addWidget(button)
            self._nav_buttons[key] = button
        nav.addStretch(1)
        self._sync_nav()
        self.tabs.currentChanged.connect(self._sync_nav)

        self._fullscreen_shortcut = QtWidgets.QShortcut(QtGui.QKeySequence("F11"), self)
        self._fullscreen_shortcut.activated.connect(self._toggle_fullscreen)

        self._timer = QtCore.QTimer(self, interval=700)           # đổi ở nơi khác -> tab tự dựng lại; chỉ số chạy trực tiếp
        self._timer.timeout.connect(self._tick)
        self._timer.start()
        self.tabs.currentChanged.connect(lambda _=0: self._update_live())

    # ------------------------------------------------------------------ truy cập pet
    def _toggle_fullscreen(self):
        if self.isFullScreen():
            if self._was_maximized:
                self.showMaximized()
            else:
                self.showNormal()
        else:
            self._was_maximized = self.isMaximized()
            self.showFullScreen()

    def _sync_nav(self, index=None):
        current = self.tabs.currentWidget()
        key = next((k for k, page in self._pages.items() if current is page["scroll"]), None)
        if key in PET_ORDER:
            active = "pets"
        elif key and key.startswith("settings_"):
            active = "settings"
        else:
            active = "overview" if key in ("weather", "owner") else key
        for name, button in self._nav_buttons.items():
            button.setChecked(name == active)

    def _navigate(self, key):
        page = self._pages.get(key)
        if page is None:
            return
        current = self.tabs.currentWidget()
        previous = next((k for k, item in self._pages.items() if item["scroll"] is current), None)
        if key == previous:
            return
        if key == "overview":
            self._page_history.clear()
        elif previous is not None:
            self._page_history.append(previous)
        self._show_page(key)

    def _show_page(self, key):
        page = self._pages[key]
        if page["scroll"].widget() is None:
            self._rebuild_page(key)
        self.tabs.setCurrentWidget(page["scroll"])
        self._sync_nav()
        self._back_button.setVisible(bool(self._page_history))

    def _go_back(self):
        if self._page_history:
            self._show_page(self._page_history.pop())

    def _open_focus_tools(self):
        self._navigate("reminders")
        scroll = self._pages["reminders"]["scroll"]

        def reveal():
            heading = scroll.widget().findChild(QtWidgets.QLabel, "jump_focus")
            if heading is not None and self.tabs.currentWidget() is scroll:
                scroll.verticalScrollBar().setValue(heading.y())

        QtCore.QTimer.singleShot(0, reveal)

    def _pet(self, sp):
        members = self.fr.members if self.fr is not None else (self.main,)
        return next((p for p in members if p.species == sp), None)

    def _present(self, sp):
        return self.fr.enabled.get(sp, False) if self.fr is not None else self._pet(sp) is not None

    def _role(self, name):
        return self.main.role_pet(name)

    # ------------------------------------------------------------------ khung trang + tự cập nhật
    def _add_page(self, key, title, build, sig, style=None):
        scroll = QtWidgets.QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QtWidgets.QFrame.NoFrame)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAsNeeded)
        if style:
            scroll.setStyleSheet(style)
        self.tabs.addTab(scroll, title)
        self._pages[key] = dict(scroll=scroll, build=build, sig=sig, live=[], last=None)
        return self._pages[key]

    def _rebuild_page(self, key):
        pg = self._pages[key]
        sb = pg["scroll"].verticalScrollBar().value()
        body = QtWidgets.QWidget()
        body.setObjectName("page")
        body.setSizePolicy(QtWidgets.QSizePolicy.Ignored, QtWidgets.QSizePolicy.Preferred)
        self._lay = QtWidgets.QVBoxLayout(body)
        self._lay.setSizeConstraint(QtWidgets.QLayout.SetNoConstraint)
        self._lay.setContentsMargins(16, 8, 16, 16)
        self._lay.setSpacing(6)
        self._live = []
        pg["build"]()
        if key != "overview":
            self._lay.addStretch(1)
        pg["live"] = self._live
        pg["last"] = pg["sig"]()
        old = pg["scroll"].takeWidget()
        pg["scroll"].setWidget(body)
        if old is not None:
            old.deleteLater()
        QtCore.QTimer.singleShot(0, lambda: pg["scroll"].verticalScrollBar().setValue(sb))
        self._update_live(key)

    def rebuild(self):
        for key, page in self._pages.items():
            if page["scroll"].widget() is not None:
                self._rebuild_page(key)

    def _tick(self):
        if self._busy:
            return
        for key, pg in self._pages.items():
            if pg["scroll"].widget() is not None and pg["sig"]() != pg["last"]:
                self._rebuild_page(key)
        self._update_live()

    def _update_live(self, only=None):
        keys = [only] if only else [k for k, pg in self._pages.items() if pg["scroll"] is self.tabs.currentWidget()]
        for key in keys:
            for fn in self._pages[key]["live"]:
                try:
                    fn()
                except RuntimeError:                  # widget đã bị xoá giữa chừng
                    pass

    def _act(self, fn):
        """Chạy một hành động; trong lúc hộp thoại đang mở không dựng lại tab (tránh xoá nút đang bấm)."""
        self._busy += 1
        try:
            fn()
        finally:
            self._busy -= 1

    # ------------------------------------------------------------------ viên gạch giao diện
    def _section(self, text, anchor=None):
        lb = QtWidgets.QLabel(text)
        lb.setObjectName("section")
        self._lay.addWidget(lb)
        if anchor:
            lb.setObjectName("jump_" + anchor)
            lb.setStyleSheet("font-size:14px; font-weight:700; padding-top:8px; color:#483478;")
        grid = QtWidgets.QGridLayout()
        grid.setSpacing(6)
        self._lay.addLayout(grid)
        return grid

    def _note(self, text, grid=None):
        lb = QtWidgets.QLabel(text)
        lb.setObjectName("muted")
        lb.setWordWrap(True)
        if grid is None:
            self._lay.addWidget(lb)
        else:
            grid.addWidget(lb, grid.rowCount(), 0, 1, 3)
        return lb

    def _btn(self, grid, i, label, fn, cols=3, tip=None, ghost=False):
        b = WrapButton(label)
        if tip:
            b.setToolTip(tip)
        if ghost:
            b.setObjectName("ghost")
        b.clicked.connect(lambda _=False, f=fn: self._act(f))
        grid.addWidget(b, i // cols, i % cols)
        return b

    def _buttons(self, grid, items, cols=3):
        start = grid.rowCount() * cols if grid.count() else 0
        for i, (label, fn) in enumerate(items, start=start):
            self._btn(grid, i, label, fn, cols)

    def _live_label(self, grid, row, getter, span=3):
        lb = QtWidgets.QLabel()
        lb.setWordWrap(True)
        grid.addWidget(lb, row, 0, 1, span)

        def upd():
            lb.setText(getter())
        upd()
        self._live.append(upd)
        return lb

    def _card(self, grid, r, c, title, getter):
        f = QtWidgets.QFrame()
        f.setObjectName("card")
        v = QtWidgets.QVBoxLayout(f)
        t = QtWidgets.QLabel(title)
        t.setObjectName("muted")
        val = QtWidgets.QLabel()
        val.setObjectName("big")
        val.setWordWrap(True)
        sub = QtWidgets.QLabel()
        sub.setObjectName("muted")
        sub.setWordWrap(True)
        for w in (t, val, sub):
            v.addWidget(w)

        def upd():
            a, b = getter()
            val.setText(a)
            sub.setText(b)
        upd()
        self._live.append(upd)
        grid.addWidget(f, r, c)

    def _bar(self, grid, row, label, getter, fmt=None):
        grid.addWidget(QtWidgets.QLabel(label), row, 0)
        bar = QtWidgets.QProgressBar()
        bar.setRange(0, 100)
        grid.addWidget(bar, row, 1, 1, 2)

        def upd():
            v = max(0.0, min(100.0, float(getter())))
            bar.setValue(int(v))
            bar.setFormat(fmt(v) if fmt else f"{int(v)}%")
        upd()
        self._live.append(upd)

    # ================================================================== TAB TỔNG QUAN (trắng đen)
    def _sig_overview(self):
        macros = tuple((k, tuple(v)) for k, v in self.main.cfg.get("macros", {}).items())
        rem = tuple((r["ts"], r["text"], repr(r.get("repeat"))) for r in self.main.hub.reminders.sorted())
        enabled = tuple(sorted(self.fr.enabled.items())) if self.fr is not None else ()
        return macros, rem, enabled

    def _money_text(self):
        led = getattr(self.main.hub, "ledger", None)
        if led is None:
            return ("—", ""), ("—", "")
        today = date.today()
        fc = led.forecast(today.year, today.month)
        day = (ledger.fmt_money(led.day_spent(today)), "đã chi hôm nay")
        if fc["budget"]:
            sub = f"ngân sách {ledger.fmt_money(fc['budget'])}"
            if fc["remain"] is not None and fc["remain"] <= 0:
                sub += " · ĐÃ VƯỢT"
            elif fc["per_day"]:
                sub += f" · còn {ledger.fmt_money(fc['per_day'])}/ngày"
        else:
            sub = f"dự báo cả tháng {ledger.fmt_money(fc['projected'])}"
        return day, (ledger.fmt_money(fc["spent"]), sub)

    def _remind_text(self):
        lst = self.main.hub.reminders.sorted()
        if not lst:
            return "Không có việc nào", "Thêm nhắc việc để cú nhắc bạn"
        r = lst[0]
        return f"{len(lst)} việc", f"Sắp tới: {assistant.describe(r['ts'], r.get('repeat'))} — {r['text'][:40]}"

    def _timer_text(self):
        now = time.time()
        main = self.main
        parts = []
        if main.pomo:
            phase = "tập trung" if main.pomo["phase"] == "work" else "nghỉ"
            label = f"Phiên làm việc · {phase}" if main.pomo.get("focus") else f"Pomodoro {phase}"
            parts.append((label, main.pomo["end"] - now))
        for end, label in main.timers:
            parts.append((f"Hẹn {label}", end - now))
        if main.sw_start is not None:
            parts.append(("Bấm giờ", None))
        if not parts:
            return "Không có", "Pomodoro, hẹn giờ, bấm giờ"
        first = parts[0]
        head = f"{first[0]}: " + (mmss(first[1]) if first[1] is not None else mmss(now - main.sw_start))
        rest = "; ".join(n + (": " + mmss(v) if v is not None else "") for n, v in parts[1:4])
        return head, rest or "đang chạy"

    def _build_overview(self):
        main, hub = self.main, self.main.hub
        scene = PetScene("overview", self.fr.members if self.fr is not None else [main])
        scene.pet_selected.connect(self._navigate)
        self._lay.addWidget(scene)
        for key, label in (("weather", "Thời tiết"), ("owner", "Tương tác với chủ")):
            scene.add_control(key, label, lambda k=key: self._navigate(k))
        scene.add_control("focus", "Tập trung", self._open_focus_tools, left=True)

    def _build_pets(self):
        grid = self._section("Điểm hẹn trên desktop")
        icons = QtWidgets.QComboBox()
        names = sorted({item["name"] for item in self.main.icons} | set(self.main.cfg.get("desktop_meetups", ())))
        icons.addItems(names)
        grid.addWidget(icons, 0, 0, 1, 3)
        selected = QtWidgets.QCheckBox("Dùng shortcut này làm điểm hẹn")
        grid.addWidget(selected, 1, 0, 1, 3)
        def sync_meetup():
            selected.blockSignals(True)
            selected.setEnabled(bool(icons.currentText()))
            selected.setChecked(icons.currentText() in self.main.cfg.get("desktop_meetups", []))
            selected.blockSignals(False)
        def mark(enabled):
            chosen = set(self.main.cfg.get("desktop_meetups", ()))
            name = icons.currentText()
            if not name:
                return
            if enabled:
                chosen.add(name)
            else:
                chosen.discard(name)
            self.main._set_cfg("desktop_meetups", sorted(chosen))
        def visit():
            name = icons.currentText()
            if name in self.main.cfg.get("desktop_meetups", []):
                pets = self.fr.active() if self.fr else [self.main]
                for pet in pets:
                    if not (pet.social or pet.dragging or pet.focus_quiet or pet.goto):
                        pet.visit_desktop_meetup(name)
        selected.toggled.connect(mark)
        icons.currentIndexChanged.connect(sync_meetup)
        sync_meetup()
        self._btn(grid, 6, "Gọi pet tới điểm hẹn", visit)
        self._note("Chọn một biểu tượng desktop để các pet có thể ghé và để lại dấu nhỏ.", grid)
        snack = self._section("Mời pet ăn shortcut")
        menu = QtWidgets.QComboBox()
        menu.addItems(sorted(set(names) | set(self.main.cfg.get("shortcut_snacks", ()))))
        eater = QtWidgets.QComboBox()
        for pet in (self.fr.active() if self.fr else [self.main]):
            eater.addItem(SPECIES[pet.species]["name"], pet.species)
        snack.addWidget(menu, 0, 0, 1, 2)
        snack.addWidget(eater, 0, 2)
        favorite = QtWidgets.QCheckBox("Đánh dấu món ưa thích")
        snack.addWidget(favorite, 1, 0, 1, 3)
        def sync_favorite():
            favorite.blockSignals(True)
            favorite.setEnabled(bool(menu.currentText()))
            favorite.setChecked(menu.currentText() in self.main.cfg.get("shortcut_snacks", ()))
            favorite.blockSignals(False)
        def set_favorite(enabled):
            name = menu.currentText()
            chosen = set(self.main.cfg.get("shortcut_snacks", ()))
            if name:
                if enabled:
                    chosen.add(name)
                else:
                    chosen.discard(name)
                self.main._set_cfg("shortcut_snacks", sorted(chosen))
        feedback = self._note("Để lộ shortcut trên desktop. Khi mời ăn, bảng điều khiển sẽ thu nhỏ để bạn xem hiệu ứng.")
        def serve(group_meal=False):
            pet = self._pet(eater.currentData())
            if pet and pet.request_shortcut_snack(menu.currentText(), group_meal=group_meal):
                feedback.setText("Pet đang tới chia phần." if group_meal else "Pet đang tới nếm thử.")
                self.showMinimized()
            else:
                feedback.setText("Chưa mời được. Kiểm tra pet đang hiện, không bận và đã bật chơi với biểu tượng desktop.")
        sync_favorite()
        menu.currentIndexChanged.connect(sync_favorite)
        favorite.toggled.connect(set_favorite)
        self._btn(snack, 6, "Mời ăn thử", serve)
        self._btn(snack, 7, "Chia phần", lambda: serve(True))
        def rescue():
            if self.main.rescue_shortcut_pet(menu.currentText()):
                feedback.setText("Pet đang tới đỡ bạn.")
            else:
                feedback.setText("Chưa có pet vừa hụt chân ở shortcut này hoặc chưa có bạn tới đỡ.")
        self._btn(snack, 8, "Cứu bạn", rescue)
        links = QtWidgets.QGridLayout()
        self._lay.addLayout(links)
        for i, sp in enumerate(PET_ORDER):
            if sp in self._pages:
                button = self._btn(links, i, SPECIES[sp]["name"], lambda s=sp: self._navigate(s), cols=2)
                button.setIcon(QtGui.QIcon(badge_pixmap(sp, 4)))
        if self.fr is not None:
            g = self._section("Các bạn")
            for i, p in enumerate(self.fr.members):
                cb = QtWidgets.QCheckBox(SPECIES[p.species]["name"])
                cb.setChecked(self._present(p.species))
                cb.toggled.connect(lambda enabled, pet=p: self.fr.set_enabled(pet, enabled))
                g.addWidget(cb, 0, i)
            g.addWidget(self._group_visibility_button(), 1, 0, 1, 2)
            call = WrapButton("Gọi các bạn lại đây")
            call.clicked.connect(lambda: self._act(self._call_all))
            g.addWidget(call, 1, 2, 1, 2)

    def _build_money(self):
        g = self._section("Chi tiêu")
        self._card(g, 0, 0, "Hôm nay", lambda: self._money_text()[0])
        self._card(g, 0, 1, "Tháng này", lambda: self._money_text()[1])
        self._buttons(g, [("Sổ thu chi", lambda: self._role("money").open_ledger()),
                          ("Ghi nhanh thu / chi", lambda: self._role("money").quick_expense_dialog())])

    def _build_downloads(self):
        self._btn(self._section("Quản lý Downloads"), 0, "Dọn thư mục Tải xuống…",
                  lambda: self._role("cleanup").cleanup_downloads())

    def _build_settings(self):
        self._btn(self._section("Cài đặt"), 0, "Mở cài đặt chung", self.main.open_settings)
        grid = self._section("Cài đặt riêng từng pet")
        for i, sp in enumerate(PET_ORDER):
            key = "settings_" + sp
            if key in self._pages:
                button = self._btn(grid, i, SPECIES[sp]["name"], lambda k=key: self._navigate(k), cols=2)
                button.setIcon(QtGui.QIcon(badge_pixmap(sp, 4)))

    def _build_pet_settings(self, species):
        pet = self._pet(species)
        self._section("Cài đặt · " + SPECIES[species]["name"])
        self._pet_settings(pet)
        if species == "owl":
            g = self._section("Thông báo trình duyệt")
            for label, key in (("Báo thông báo của trình duyệt", "browser_notices"),
                               ("Đọc cả nội dung thông báo", "notice_detail")):
                checkbox = QtWidgets.QCheckBox(label)
                checkbox.setChecked(bool(self.main.cfg.get(key, True)))
                checkbox.toggled.connect(lambda enabled, k=key: self.main._set_cfg(k, enabled))
                g.addWidget(checkbox, g.rowCount(), 0, 1, 3)

    def _build_macros(self):
        main = self.main
        available = self.fr.active() if self.fr is not None else [main]
        available = available or [main]
        pet = next((p for p in available if p.species == self._command_target), None)
        preferred = self._role("macro")
        pet = pet or (preferred if preferred in available else available[0])
        self._command_target = pet.species
        choices = QtWidgets.QComboBox()
        choices.setAccessibleName("Pet thực hiện")
        for member in available:
            choices.addItem(SPECIES[member.species]["name"], member.species)
        choices.setCurrentIndex(choices.findData(pet.species))
        self._section("Chọn pet thực hiện").addWidget(choices, 0, 0, 1, 3)
        choices.currentIndexChanged.connect(lambda _: self._switch_macro_pet(choices.currentData()))
        self._command_tools(pet)
        # ---- macro
        macros = main.cfg.get("macros", {})
        g = self._section(f"Macro mở nhanh ({len(macros)})", "macros")
        for i, (name, items) in enumerate(macros.items()):
            g.addWidget(self._macro_row(name, items, pet), i, 0)
        if not macros:
            self._note("Chưa có macro nào. Macro mở một loạt app / trang web bằng một cú bấm.", g)
        add = QtWidgets.QPushButton("+ Thêm macro")
        add.clicked.connect(lambda: self._act(lambda: self._edit_macro(None)))
        self._lay.addWidget(add, 0, Qt.AlignLeft)
        self._tools(pet)
        self._time_tools(pet)

    def _switch_macro_pet(self, species):
        self._command_target = species
        self._rebuild_page("macros")

    def _sig_macros(self):
        members = self.fr.members if self.fr is not None else [self.main]
        shortcuts = tuple((p.species, tuple((item["name"], item["target"]) for item in p.cfg["shortcuts"]))
                          for p in members)
        return self._sig_overview(), shortcuts

    def _build_reminders(self):
        main, hub = self.main, self.main.hub
        lst = hub.reminders.sorted()
        g = self._section(f"Nhắc việc ({len(lst)})", "reminders")
        for i, r in enumerate(lst[:8]):
            g.addWidget(self._remind_row(i, r), i, 0)
        if len(lst) > 8:
            self._note(f"...và {len(lst) - 8} việc nữa (xem đủ ở tab Cú Lười).", g)
        if not lst:
            self._note('Chưa có việc nào cần nhắc. Thử: "nộp báo cáo lúc 15h thứ sáu" hoặc "uống thuốc 8h tối mỗi ngày".', g)
        row = QtWidgets.QHBoxLayout()
        b = QtWidgets.QPushButton("+ Thêm nhắc việc")
        b.clicked.connect(lambda: self._act(lambda: self._role("remind").add_reminder_dialog()))
        row.addWidget(b)
        if lst:
            c = QtWidgets.QPushButton("Xoá hết")
            c.setObjectName("ghost")
            c.clicked.connect(lambda: self._act(self._clear_reminders))
            row.addWidget(c)
        row.addStretch(1)
        self._lay.addLayout(row)
        self._focus_tools()

    def _build_games(self):
        if self.fr is not None:
            self._shared_games()
        else:
            self._note("Bật thêm pet để chơi cùng nhau.")

    def _focus_tools(self):
        main = self.main
        grid = self._section("Phiên tập trung", "focus")
        work = QtWidgets.QSpinBox()
        work.setRange(1, 180)
        work.setSuffix(" phút")
        work.setValue(self._focus_work)
        work.valueChanged.connect(lambda value: setattr(self, "_focus_work", value))
        pause = QtWidgets.QSpinBox()
        pause.setRange(1, 60)
        pause.setSuffix(" phút")
        pause.setValue(self._focus_break)
        pause.valueChanged.connect(lambda value: setattr(self, "_focus_break", value))
        macros = QtWidgets.QComboBox()
        macros.setSizeAdjustPolicy(QtWidgets.QComboBox.AdjustToMinimumContentsLengthWithIcon)
        macros.setMinimumContentsLength(12)
        macros.addItem("Không mở macro", None)
        for name, items in main.cfg.get("macros", {}).items():
            if items:
                macros.addItem(name, name)
        macros.setCurrentIndex(max(0, macros.findData(self._focus_macro)))
        macros.currentIndexChanged.connect(lambda _: setattr(self, "_focus_macro", macros.currentData()))
        for col, (label, widget) in enumerate((("Tập trung", work), ("Nghỉ", pause), ("Macro khi bắt đầu", macros))):
            caption = QtWidgets.QLabel(label)
            caption.setBuddy(widget)
            widget.setAccessibleName(label)
            grid.addWidget(caption, 0, col)
            grid.addWidget(widget, 1, col)
        grid.setColumnStretch(2, 1)
        status = QtWidgets.QLabel()
        status.setWordWrap(True)
        grid.addWidget(status, 2, 0, 1, 3)
        start = WrapButton("")
        grid.addWidget(start, 3, 0, 1, 3)

        def toggle():
            if main.pomo and main.pomo.get("focus"):
                main.stop_pomo()
            else:
                main.start_focus(work.value(), pause.value(), macros.currentData())
            update()

        def update():
            session = main.pomo
            active = bool(session and session.get("focus"))
            start.setText("Dừng phiên làm việc" if active else "Bắt đầu phiên làm việc")
            start.setEnabled(active or session is None)
            for widget in (work, pause, macros):
                widget.setEnabled(session is None)
            if active:
                phase = "Đang tập trung" if session["phase"] == "work" else "Đang nghỉ"
                status.setText(f"{phase} · còn {mmss(session['end'] - time.time())}")
            elif session:
                status.setText("Dừng Pomodoro hiện tại để bắt đầu phiên làm việc.")
            else:
                status.setText("Các pet sẽ yên lặng trong giờ làm và báo khi đến giờ nghỉ.")

        start.clicked.connect(toggle)
        self._live.append(update)

    def _command_tools(self, pet):
        g = self._section("Lệnh")
        g.setColumnStretch(0, 1)

        def run(text, confirm):
            self._act(lambda: pet.run_command(text, confirm_expense=confirm, use_self_for_macro=True))

        box = CommandBox(self.main.hub, run, executor=pet)
        box.edit.setText(self._command_draft)
        box.edit.textChanged.connect(lambda text: setattr(self, "_command_draft", text))
        g.addWidget(box, 0, 0)

    def _owner_tools(self):
        mode = self.main.owner_play
        grid = self._section("Tương tác với chủ")
        enable = QtWidgets.QCheckBox("Bật Tương tác với chủ")
        enable.setChecked(mode.enabled)
        grid.addWidget(enable, 0, 0, 1, 3)
        hint = QtWidgets.QLabel("Giữ trái 2 giây để chọn, rồi rê ngang. Khi pet có dấu xanh, lăn chuột ở bất kỳ đâu để đổi tầng. Giữ phải và kéo để nhấc pet.")
        hint.setWordWrap(True)
        grid.addWidget(hint, 1, 0, 1, 3)
        stop_guide = self._btn(grid, 6, "Dừng dẫn đường", mode.guide.stop)

        def update():
            hint.setVisible(mode.enabled)
            stop_guide.setEnabled(mode.guide.pet is not None)

        def toggle(enabled):
            mode.set_enabled(enabled)
            update()

        update()
        enable.toggled.connect(toggle)
        self._live.append(update)

    def _time_tools(self, pet):
        g = self._section("Hẹn giờ và ghi chú")
        pomo = self._btn(g, 0, "Bắt đầu Pomodoro", lambda: (pet.stop_pomo if pet.pomo else pet.start_pomo)())
        sw = self._btn(g, 1, "Bấm giờ: bắt đầu", pet.sw_toggle)
        self._btn(g, 2, "Đặt hẹn giờ...", pet.set_timer)
        self._btn(g, 3, "Xem còn bao lâu", pet.show_remaining, ghost=True)
        self._btn(g, 4, "Ghi chú nhanh...", pet.add_note)
        self._btn(g, 5, "Xem ghi chú", pet.show_notes, ghost=True)

        def upd_time():
            focus = pet.pomo and pet.pomo.get("focus")
            pomo.setEnabled(not focus)
            label = "Dừng Pomodoro" if pet.pomo else "Bắt đầu Pomodoro (25/5)"
            pomo.setText("Phiên làm việc đang chạy" if focus else label)
            sw.setText("Bấm giờ: dừng và xem" if pet.sw_start is not None else "Bấm giờ: bắt đầu")
        upd_time()
        self._live.append(upd_time)

    def _weather_tools(self):
        weather = self.main.hub.desktop_weather
        grid = self._section("Thời tiết desktop")
        labels = (("Mưa", "rain"), ("Tuyết", "snow"), ("Gió", "wind"), ("Nắng", "sun"))
        auto = self._btn(grid, 0, "Tự động", weather.start_auto)
        for index, (label, kind) in enumerate(labels, 1):
            self._btn(grid, index, label, lambda kind=kind: weather.start(kind))
        snowman = self._btn(grid, 5, "Nặn người tuyết", weather.build_snowman)
        stop = self._btn(grid, 6, "Tắt thời tiết", weather.stop, ghost=True)
        status = QtWidgets.QLabel()
        grid.addWidget(status, 3, 0, 1, 3)

        def update():
            status.setText(weather.status())
            auto.setEnabled(not weather.automatic)
            snowman.setEnabled(weather.can_build())
            stop.setEnabled(weather.timer.isActive())

        update()
        self._live.append(update)

    def _shared_games(self):
        g = self._section("Chơi cùng nhau", "games")
        have = {p.species for p in self.fr.active()}
        if len(have) < 2:
            self._note("Bật ít nhất hai bạn để chơi cùng nhau.", g)
            return
        actions = [(label, lambda k=key: self._play(k)) for label, key in F.FRIEND_MENU
                   if key not in F.NEEDS or F.NEEDS[key] in have]
        if self.fr.tower_team() is not None:
            actions.append(("Bốn bạn xếp tháp lướt nước", self.fr.start_tower))
        self._buttons(g, actions)

    def _muted(self, text):
        lb = QtWidgets.QLabel(text)
        lb.setObjectName("muted")
        lb.setWordWrap(True)
        return lb

    def _row_frame(self):
        f = QtWidgets.QFrame()
        f.setObjectName("row")
        h = QtWidgets.QHBoxLayout(f)
        h.setContentsMargins(10, 6, 10, 6)
        return f, h

    def _macro_row(self, name, items, pet):
        f, h = self._row_frame()
        text = QtWidgets.QLabel(f"<b>{html.escape(name)}</b><br>"
                                f"<span style='color:#666'>{html.escape(', '.join(items)[:90])}</span>")
        text.setTextFormat(Qt.RichText)
        text.setWordWrap(True)
        h.addWidget(text, 1)
        run = WrapButton(f"Mở: {name}")
        run.setMinimumWidth(85)
        run.clicked.connect(lambda _=False, n=name: self._act(lambda: pet.run_macro(n)))
        edit = QtWidgets.QPushButton("Sửa")
        edit.setObjectName("ghost")
        edit.clicked.connect(lambda _=False, n=name: self._act(lambda: self._edit_macro(n)))
        rm = QtWidgets.QPushButton("Xoá")
        rm.setObjectName("ghost")
        rm.clicked.connect(lambda _=False, n=name: self._act(lambda: self._delete_macro(n)))
        h.addWidget(run, 1)
        for b in (edit, rm):
            h.addWidget(b)
        return f

    def _remind_row(self, i, r):
        f, h = self._row_frame()
        text = QtWidgets.QLabel(f"{assistant.describe(r['ts'], r.get('repeat'))} — {r['text']}")
        text.setWordWrap(True)
        h.addWidget(text, 1)
        rm = QtWidgets.QPushButton("Xoá")
        rm.setObjectName("ghost")
        rm.clicked.connect(lambda _=False, k=i: self.main.hub.reminders.remove_index(k))
        h.addWidget(rm)
        return f

    # ---- macro: lưu / xoá (tách riêng để dễ kiểm thử)
    def _store_macro(self, old, name, items):
        macros = self.main.cfg.setdefault("macros", {})
        new, placed = {}, False
        for k, v in macros.items():
            if k == old:
                new[name], placed = list(items), True
            elif k != name:
                new[k] = v
        if not placed:
            new[name] = list(items)
        macros.clear()
        macros.update(new)
        self.main.save_cfg()

    def _edit_macro(self, old):
        macros = self.main.cfg.get("macros", {})
        dlg = MacroDialog(self, old or "", macros.get(old, []), taken=[k for k in macros if k != old])
        if dlg.exec_() == QtWidgets.QDialog.Accepted:
            name, items = dlg.data()
            self._store_macro(old, name, items)

    def _delete_macro(self, name):
        if QtWidgets.QMessageBox.question(self, "Xoá macro", f'Xoá macro "{name}"?') == QtWidgets.QMessageBox.Yes:
            self.main.cfg.get("macros", {}).pop(name, None)
            self.main.save_cfg()

    def _clear_reminders(self):
        if QtWidgets.QMessageBox.question(self, "Nhắc việc", "Xoá hết mọi việc cần nhắc?") == QtWidgets.QMessageBox.Yes:
            self.main.hub.reminders.clear()

    # ================================================================== TAB TỪNG PET (màu riêng)
    def _sig_pet(self, sp):
        pet = self._pet(sp)
        cfg = tuple((k, pet.cfg.get(k)) for _, k in PET_TOGGLES) + tuple((k, pet.cfg.get(k)) for _, k, _, _ in PET_COMBOS)
        extra = ()
        if sp == "owl":
            extra = (self.main.cfg.get("browser_notices"), self.main.cfg.get("notice_detail"))
        roster = tuple(self.fr.enabled.items()) if self.fr is not None else ()
        return self._present(sp), pet.fat_lv, cfg, extra, roster

    def _build_pet(self, sp):
        pet = self._pet(sp)
        scene = PetScene(sp, [pet])
        self._lay.addWidget(scene)
        places = QtWidgets.QGridLayout()
        self._lay.addLayout(places)
        for i, spot in enumerate(scene.habitat.landmarks):
            places.setColumnStretch(i, 1)
            self._btn(places, i, spot.name, lambda index=i: scene.habitat.go(index), cols=4)
        status = self._note("Bấm dấu tròn để di chuyển, dấu vuông để chạm vào vật, hoặc bấm trực tiếp vào pet.")
        scene.habitat_status.connect(status.setText)
        objects = self._section("Vật trong cảnh")
        for i, (name, *_coords) in enumerate(PROPS[sp]):
            objects.setColumnStretch(i, 1)
            self._btn(objects, i, name, lambda index=i: scene.habitat.use_prop(index), cols=4)
        visitors = self._section("Mời bạn sang chơi")
        guests = [other for species in PET_ORDER if species != sp and (other := self._pet(species)) is not None]
        for i, guest in enumerate(guests):
            visitors.setColumnStretch(i, 1)
            self._btn(visitors, i, SPECIES[guest.species]["name"], lambda p=guest: scene.habitat.invite(p))
        spec = SPECIES[sp]
        present = self._present(sp)
        trait, job = PET_INFO[sp]
        # ---- đầu trang
        head = QtWidgets.QHBoxLayout()
        pic = QtWidgets.QLabel()
        pic.setPixmap(badge_pixmap(sp, 7))
        head.addWidget(pic)
        info = QtWidgets.QVBoxLayout()
        name = QtWidgets.QLabel(spec["name"])
        name.setObjectName("h1")
        info.addWidget(name)
        info.addWidget(self._muted(trait))
        info.addWidget(self._muted(job))
        info.addWidget(self._muted(job))
        head.addLayout(info, 1)
        cb = QtWidgets.QCheckBox("Có mặt trên màn hình")      # cùng một ô cho mọi pet, ai cũng như ai
        cb.setChecked(present)
        cb.setEnabled(self.fr is not None)
        if self.fr is not None:
            cb.toggled.connect(lambda enabled: self.fr.set_enabled(pet, enabled))
        head.addWidget(cb, 0, Qt.AlignTop)
        self._lay.addLayout(head)
        if not present:
            self._lay.addWidget(self._muted("Đang nghỉ. Bật lại để tương tác với bạn này."))
        # ---- chỉ số sống
        g = self._section("Chỉ số")
        st = pet.st
        self._bar(g, 0, "No", lambda: st["hunger"])
        self._bar(g, 1, "Vui", lambda: st["happy"])
        self._bar(g, 2, "Sức khoẻ", lambda: st["energy"])
        self._bar(g, 3, "Cân nặng", lambda: st["weight"], lambda v: f"{FAT_LABELS[pet.fat_lv]} ({int(v)}%)")
        r = 4
        if spec["temper"]:
            self._bar(g, r, "Giận", lambda: pet.anger)
            r += 1
        if spec.get("greedy"):
            self._live_label(g, r, lambda: f"Kho báu: {st.get('coins', 0)} xu")
        # ---- tương tác với pet đang có mặt
        box = QtWidgets.QWidget()
        box_lay = QtWidgets.QVBoxLayout(box)
        box_lay.setContentsMargins(0, 0, 0, 0)
        box.setEnabled(present)
        main_lay, self._lay = self._lay, box_lay
        self._tricks(pet, spec)
        self._care(pet, spec)
        self._play_with(pet)
        self._lay = main_lay
        self._lay.addWidget(box)
        if sp != "penguin":
            getattr(self, "_role_" + sp)(pet)

    def _care(self, pet, spec):
        g = self._section("Chăm sóc")
        foods = [(spec_["name"], k) for k, spec_ in FOODS.items() if k != "coin"]
        self._note("Bấm món để thả đồ ăn xuống chỗ con trỏ chuột của pet:", g)
        base = g.rowCount()
        for i, (label, key) in enumerate(foods):
            b = QtWidgets.QPushButton(label)
            b.setObjectName("ghost")
            b.clicked.connect(lambda _=False, k=key: self._act(lambda: pet.drop_food(k)))
            g.addWidget(b, base + i // 5, i % 5)
        g2 = self._section("")
        self._buttons(g2, [("Đút cá trực tiếp", pet.feed), ("Chơi cùng", pet.play), ("Gọi lại đây", pet.call_here)])
        sleep = self._btn(g2, 3, "Cho đi ngủ", lambda: (pet.wake("Ơ... mấy giờ rồi?", sound="yawn", force=True)
                                                        if pet.state == "sleep" else pet.go_sleep()))
        combo = QtWidgets.QComboBox()
        for label, mins in (("15 phút", 15), ("30 phút", 30), ("45 phút", 45), ("1 tiếng", 60), ("2 tiếng", 120),
                            ("4 tiếng", 240)):
            combo.addItem(label, mins)
        combo.setCurrentIndex(1)
        g2.addWidget(combo, 1, 1)
        go = QtWidgets.QPushButton("Ngủ yên để tập trung")
        go.clicked.connect(lambda: self._act(lambda: pet.focus_sleep(combo.currentData())))
        g2.addWidget(go, 1, 2)
        self._btn(g2, 3, "Thời lượng khác…", pet.focus_sleep_custom)

        def upd():
            sleep.setText("Đánh thức" if pet.state == "sleep" else "Cho đi ngủ")
        upd()
        self._live.append(upd)

    def _tricks(self, pet, spec):
        g = self._section("Kỹ năng")
        if pet.species == "penguin":
            self._buttons(g, [("Trượt băng tuyết", pet.start_slide),
                              ("Cõng bạn trượt băng", lambda: self._carry("slideride", pet))])
        elif pet.species == "pig":
            self._buttons(g, [("Cuộn tròn rồi lăn", pet.do_roll),
                              ("Cõng bạn lăn tròn", lambda: self._carry("rollride", pet))])
        elif spec.get("fly"):
            self._buttons(g, [("Bay lên", pet.do_fly)])
        elif spec.get("swim"):
            self._buttons(g, [("Ngụp lặn", pet.do_dive), ("Đổi bề mặt", pet.do_hop_surface),
                              ("Phun mực", pet.do_ink), ("Đếm xu trong kho báu", pet.tell_coins)])
        g = self._section("Làm trò")
        items = [(label, getattr(pet, fn)) for label, fn in TRICKS]
        if spec["temper"]:
            items += [("Xoa dịu cơn giận", pet.calm_down), ("Nổi cơn thịnh nộ!", pet.tantrum)]
        self._buttons(g, items)
        g = self._section("Chơi với màn hình")
        ball = self._btn(g, 0, "Chơi bóng", pet.toggle_ball, cols=4)
        self._btn(g, 1, "Trốn tìm", pet.start_hide_seek, cols=4)
        self._btn(g, 2, "Gõ cửa sổ", pet.do_knock, cols=4)
        self._btn(g, 3, "Ló đầu", pet.do_peek, cols=4)
        self._live.append(lambda: ball.setText("Cất bóng" if pet.ball else "Chơi bóng"))
        g = self._section("Nói chuyện")
        self._buttons(g, [(label, getattr(pet, fn)) for label, fn in TALKS])

    def _carry(self, key, pet):
        """Cho `pet` cõng một bạn đang có mặt (chọn ngẫu nhiên) trên lưng rồi trượt băng / lăn tròn."""
        if self.fr is None or len(self.fr.active()) < 2:
            pet.say("Cần bật thêm một bạn nữa để cõng nhau!", 3, priority=True)
            return
        self.fr.start(key, pet)

    def _play_with(self, pet):
        if self.fr is None:
            return
        g = self._section("Chơi cùng bạn bè")
        partners = QtWidgets.QComboBox()
        activities = QtWidgets.QComboBox()
        for other in self.fr.active():
            if other is not pet:
                partners.addItem(SPECIES[other.species]["name"], other.species)
        play = QtWidgets.QPushButton("Chơi")
        g.addWidget(partners, 0, 0)
        g.addWidget(activities, 0, 1)
        g.addWidget(play, 0, 2)

        def update_games():
            activities.clear()
            partner = partners.currentData()
            if partner is not None:
                for label, key in F.FRIEND_MENU:
                    if key not in F.NEEDS or F.NEEDS[key] in (pet.species, partner):
                        activities.addItem(label, key)
            play.setEnabled(activities.count() > 0)

        def start_game():
            partner = self._pet(partners.currentData())
            key = activities.currentData()
            if partner is not None and key is not None:
                self.fr.start(key, pet, partner)

        partners.currentIndexChanged.connect(update_games)
        play.clicked.connect(lambda: self._act(start_game))
        update_games()

    def _tools(self, pet):
        g = self._section("Lối tắt của pet")
        shortcuts = [(item["name"], lambda target=item["target"]: pet.launch(target))
                     for item in pet.cfg["shortcuts"]]
        self._buttons(g, [("Thêm lối tắt…", pet.add_shortcut)] + shortcuts)
        if shortcuts:
            def clear_shortcuts():
                if QtWidgets.QMessageBox.question(self, "Lối tắt", "Xoá hết lối tắt của bạn này?") == QtWidgets.QMessageBox.Yes:
                    pet.clear_shortcuts()
            self._buttons(g, [("Xoá hết lối tắt…", clear_shortcuts)])

    def _pet_settings(self, pet):
        g = self._section("Cài đặt riêng của bạn này")
        for i, (label, key, opts, default) in enumerate(PET_COMBOS):
            g.addWidget(QtWidgets.QLabel(label), i, 0)
            cb = SettingsComboBox()
            cur = pet.cfg.get(key, default)
            best = 0
            for j, (txt, val) in enumerate(opts):
                cb.addItem(txt, val)
                if abs(val - cur) < abs(opts[best][1] - cur):
                    best = j
            cb.setCurrentIndex(best)
            after = pet._resize_pet if key == "size" else (lambda p=pet: p.setWindowOpacity(1.0)) if key == "opacity" else None
            cb.activated.connect(lambda _i, c=cb, k=key, a=after: pet._set_cfg(k, c.currentData(), a))
            g.addWidget(cb, i, 1, 1, 2)
        n = len(PET_COMBOS)
        for i, (label, key) in enumerate(PET_TOGGLES):
            c = QtWidgets.QCheckBox(label)
            c.setChecked(bool(pet.cfg.get(key, True)))
            c.toggled.connect(lambda v, k=key: pet._set_cfg(k, bool(v)))
            g.addWidget(c, n + i // 2, (i % 2) * 2, 1, 2)

    # ---- việc riêng từng loài -------------------------------------------------------------------
    def _role_pig(self, pet):
        g = self._section("Dọn thư mục Tải xuống")
        self._note(f"Thư mục: {assistant.downloads_dir()}. Bỏ qua tệp đang tải dở và tệp mới trong 10 phút; "
                   "luôn hỏi trước khi dọn và hoàn tác được.", g)
        self._buttons(g, [("Dọn thư mục Tải xuống...", lambda: self._role("cleanup").cleanup_downloads()),
                          ("Hoàn tác lần dọn gần nhất", lambda: self._role("cleanup").undo_cleanup())], cols=2)

    def _role_owl(self, pet):
        main = self.main
        g = self._section("Nhắc việc")
        self._live_label(g, 0, lambda: self._remind_text()[0] + "  ·  " + self._remind_text()[1])
        self._buttons(g, [("Thêm nhắc việc...", lambda: self._role("remind").add_reminder_dialog()),
                          ("Xem và xoá nhắc việc", lambda: self._role("remind").show_reminders())], cols=2)
        g = self._section("Thông báo trình duyệt")

        def state():
            left = main.hub.notice_mute_until - time.time()
            return f"Đang im lặng, còn {int(left // 60) + 1} phút." if left > 0 else "Thông báo đang bật."
        self._live_label(g, 0, state)
        self._buttons(g, [("Xem thông báo gần đây", lambda: self._role("remind").show_notices()),
                          ("Im lặng 30 phút", lambda: self._role("remind").mute_notices(30)),
                          ("Im lặng 1 tiếng", lambda: self._role("remind").mute_notices(60)),
                          ("Bật lại thông báo", lambda: self._role("remind").unmute_notices())], cols=4)

    def _role_octopus(self, pet):
        g = self._section("Sổ thu chi")
        cards = QtWidgets.QGridLayout()
        self._lay.addLayout(cards)
        self._card(cards, 0, 0, "Hôm nay", lambda: self._money_text()[0])
        self._card(cards, 0, 1, "Tháng này", lambda: self._money_text()[1])
        money = lambda: self._role("money")
        self._buttons(g, [("Sổ chi tiêu và kế hoạch", lambda: money().open_ledger()),
                          ("Ghi nhanh thu / chi", lambda: money().quick_expense_dialog()),
                          ("Xoá khoản vừa ghi", lambda: money().ledger_undo()),
                          ("Báo cáo tuần này", lambda: money().report_week()),
                          ("Báo cáo tháng này", lambda: money().report_month()),
                          ("Các khoản chi định kỳ", lambda: money().list_recurring()),
                          ("Chi tiêu hôm nay", lambda: money().spend_today()),
                          ("Chi tiêu tháng này", lambda: money().spend_month()),
                          ("Còn được tiêu bao nhiêu?", lambda: money().budget_left())], cols=3)

    # ------------------------------------------------------------------ hành động chung
    def _play(self, key):
        if self.fr is not None:
            required = F.NEEDS.get(key)
            self.fr.start(key, self._pet(required) if required else None, None)

    def _group_visibility_button(self):
        button = QtWidgets.QPushButton()
        button.clicked.connect(self.fr.toggle_hidden)

        def update():
            button.setText("Hiện lại tất cả" if self.fr.hidden else "Tạm ẩn tất cả")

        update()
        self._live.append(update)
        return button

    def _call_all(self):
        self.main.call_group()

