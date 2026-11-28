"""Thói quen từ lần chơi trực tiếp và cảnh pixel khi ngủ."""
import math

from PyQt5 import QtCore, QtGui

from config import ASSETS


class Habits:
    def __init__(self, state):
        self.counts = state.get("habits")
        if not isinstance(self.counts, dict):
            self.counts = state["habits"] = {}
        self.slide_reward_until = 0.0

    def record(self, action):
        count = self.counts.get(action, 0)
        self.counts[action] = min(99, max(0, count if isinstance(count, int) else 0) + 1)

    def reward_slide(self, now):
        if 0 < now <= self.slide_reward_until:
            self.record("slide")
            self.slide_reward_until = 0.0

    def learned(self, action):
        count = self.counts.get(action)
        return isinstance(count, int) and count >= 3


TOY_COLORS = ("#343051", "#f6cb6a", "#ed7285", "#80c89a", "#79bbef", "#f7ebf4")
TOY_SIZE = 12


def paint_toy(painter, pixels, left, top, cell):
    for y, row in enumerate(pixels):
        for x, index in enumerate(row):
            if index:
                painter.fillRect(left + x * cell, top + y * cell, cell, cell, QtGui.QColor(TOY_COLORS[index - 1]))


def valid_toy(pixels):
    return (isinstance(pixels, list) and len(pixels) == TOY_SIZE and
            all(isinstance(row, list) and len(row) == TOY_SIZE and
                all(type(i) is int and 0 <= i <= len(TOY_COLORS) for i in row) for row in pixels) and
            any(any(row) for row in pixels))


DREAM_COUNT = 50
DREAM_TILE_WIDTH = 96
DREAM_TILE_HEIGHT = 56
_dream_atlas = None


def paint_dream(painter, pet, elapsed):
    """Vẽ ảnh pixel trong khung mây nổi và lớp mây trôi phía trước."""
    global _dream_atlas
    if _dream_atlas is None:
        _dream_atlas = QtGui.QPixmap(str(ASSETS / "pet-dreams.png"))
    scale = min(pet.W / 62, max(2, 3.5 * pet.dpi))
    touch = getattr(pet, "dream_touch_at", None)
    bounce = 0 if touch is None else max(0, 1 - (pet.t - touch) * 2)
    float_y = math.sin(elapsed * 2.1) * 1.15 + bounce * math.sin(pet.t * 19) * 2.4
    left = pet.W / 2 - 26 * scale
    top = max(5, pet.H - pet.pad - pet.sh - 34 * scale) + float_y * scale
    painter.save()
    painter.setOpacity(max(0, min(1, elapsed * 2, (8 - elapsed) * 2)))
    painter.setRenderHint(QtGui.QPainter.Antialiasing, True)
    painter.translate(left, top)
    painter.scale(scale, scale)
    painter.setPen(QtCore.Qt.NoPen)

    def puffs(parts, color):
        painter.setBrush(QtGui.QColor(color))
        for x, y, width, height in parts:
            painter.drawEllipse(QtCore.QRectF(x, y, width, height))

    puffs(((1, 8, 20, 18), (10, 1, 23, 23), (25, 0, 22, 23),
           (35, 8, 17, 19), (3, 17, 47, 15)), "#cfd8ec")
    puffs(((0, 10, 18, 17), (7, 3, 23, 20), (23, 1, 23, 19),
           (35, 8, 18, 17), (2, 15, 49, 14)), "#fbfdff")
    puffs(((2, 13, 11, 6), (9, 5, 13, 6), (27, 3, 13, 6), (42, 10, 8, 6)), "#ffffff")
    window = QtCore.QRectF(7, 5, 39, 23)
    if not _dream_atlas.isNull():
        index = int(getattr(pet, "dream_image", 0)) % DREAM_COUNT
        src = QtCore.QRectF(index % 5 * DREAM_TILE_WIDTH, index // 5 * DREAM_TILE_HEIGHT,
                            DREAM_TILE_WIDTH, DREAM_TILE_HEIGHT)
        painter.save()
        clip = QtGui.QPainterPath()
        clip.addRoundedRect(window, 6, 6)
        painter.setClipPath(clip, QtCore.Qt.IntersectClip)
        painter.setRenderHint(QtGui.QPainter.SmoothPixmapTransform, False)
        painter.drawPixmap(window, _dream_atlas, src)
        painter.restore()
    drift = math.sin(elapsed * 1.6) * 1.1
    puffs(((1 + drift, 21, 13, 8), (7 + drift, 24, 16, 7), (26 - drift, 24, 17, 7),
           (39 - drift, 20, 13, 9), (37, 31 + drift * .3, 4.8, 3.7),
           (42, 36 + drift * .5, 2.9, 2.4)), "#ffffff")
    painter.restore()
