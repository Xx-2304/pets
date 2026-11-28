"""Các cửa sổ phụ: phím tắt toàn cục, hiệu ứng biểu tượng, đồ ăn, quả bóng."""
import math
import winreg
import win32gui
import win32ui
import winutil

from config import *  # noqa: F401,F403


class SettingsComboBox(QtWidgets.QComboBox):
    """Closed settings lists respond to the arrow, not scrolling over the field."""

    def wheelEvent(self, event):
        event.ignore()

    def mousePressEvent(self, event):
        if event.button() == QtCore.Qt.LeftButton:
            option = QtWidgets.QStyleOptionComboBox()
            self.initStyleOption(option)
            arrow = self.style().subControlRect(QtWidgets.QStyle.CC_ComboBox, option,
                                                QtWidgets.QStyle.SC_ComboBoxArrow, self)
            if not arrow.contains(event.pos()):
                event.ignore()
                return
        super().mousePressEvent(event)


class SettingsSpinBox(QtWidgets.QSpinBox):
    def wheelEvent(self, event):
        event.ignore()


class HotkeyThread(QtCore.QThread):
    """Lắng nghe các phím tắt toàn cục (hoạt động cả khi đang dùng ứng dụng khác). id -> cú pháp phím."""
    pressed = QtCore.pyqtSignal(int)
    failed = QtCore.pyqtSignal(str)

    def __init__(self, specs, parent=None):
        super().__init__(parent)
        self.specs = dict(specs)
        self.pending = {}
        self._stop = False

    def set_spec(self, hid, spec):
        self.pending[hid] = spec

    def stop(self):
        self._stop = True
        self.wait(1000)

    def run(self):
        user32 = ctypes.windll.user32
        msg = ctypes.wintypes.MSG()
        registered = set()

        def register(hid, spec):
            if hid in registered:
                user32.UnregisterHotKey(None, hid)
                registered.discard(hid)
            parsed = parse_hotkey(spec)
            if not parsed or not user32.RegisterHotKey(None, hid, parsed[0] | 0x4000, parsed[1]):
                self.failed.emit(spec)
                return
            registered.add(hid)

        for hid, spec in self.specs.items():
            register(hid, spec)
        while not self._stop:
            if self.pending:
                hid, spec = self.pending.popitem()
                register(hid, spec)
            while user32.PeekMessageW(ctypes.byref(msg), None, 0x312, 0x312, 1):   # WM_HOTKEY
                self.pressed.emit(int(msg.wParam))
            time.sleep(0.03)
        for hid in registered:
            user32.UnregisterHotKey(None, hid)


class IconWiggle(QtWidgets.QWidget):
    """Bản sao (ảnh chụp) của một biểu tượng desktop, đặt chồng lên đúng chỗ và rung rinh trong ~1 giây.
    Không đụng gì tới biểu tượng thật, bấm chuột xuyên qua được."""

    def __init__(self, pix, x, y, on_done=None):
        super().__init__()
        self.pix, self.t, self.on_done = pix, 0.0, on_done
        self.setWindowFlags(Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint | Qt.Tool
                            | Qt.WindowDoesNotAcceptFocus | Qt.NoDropShadowWindowHint)
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setAttribute(Qt.WA_ShowWithoutActivating)
        self.setAttribute(Qt.WA_TransparentForMouseEvents)
        self.m = 14
        self.setGeometry(int(x) - self.m, int(y) - self.m, pix.width() + 2 * self.m, pix.height() + 2 * self.m)
        self.timer = QtCore.QTimer(self, timeout=self._step, interval=16)
        self.timer.start()
        self.show()

    def _step(self):
        self.t += 0.016
        if self.t >= 1.3:
            self.timer.stop()
            self.close()
            if self.on_done:
                self.on_done()
            return
        self.update()

    def paintEvent(self, _):
        decay = max(0.0, 1.0 - self.t / 1.3)
        import math as _m
        dx = _m.sin(self.t * 46) * 3.5 * decay
        rot = _m.sin(self.t * 34) * 7.0 * decay
        p = QtGui.QPainter(self)
        p.setRenderHint(QtGui.QPainter.SmoothPixmapTransform)
        p.translate(self.width() / 2 + dx, self.height() / 2)
        p.rotate(rot)
        p.drawPixmap(-self.pix.width() // 2, -self.pix.height() // 2, self.pix)
        p.end()


class ShortcutBite(QtWidgets.QWidget):
    """A click-through drawing of a bite that shrinks back to the real icon."""

    broken = QtCore.pyqtSignal()
    BREAK_TIME = .24
    RESTORE_START = 1.5

    def __init__(self, image_rect, species, tint):
        super().__init__(None, Qt.Tool | Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint
                         | Qt.WindowDoesNotAcceptFocus | Qt.WindowTransparentForInput)
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setAttribute(Qt.WA_ShowWithoutActivating)
        self.setAttribute(Qt.WA_DeleteOnClose)
        self.tint = QtGui.QColor(tint)
        self.species = species
        self.image_rect = QtCore.QRect()
        self.started = time.monotonic()
        self.break_pending = True
        self.reanchor(image_rect)
        self.timer = QtCore.QTimer(self, interval=40, timeout=self.step)
        self.timer.start()
        self.show()

    def reanchor(self, image_rect):
        if self.image_rect == image_rect or image_rect.isEmpty():
            return
        old_size = self.image_rect.size()
        self.image_rect = QtCore.QRect(image_rect)
        if self.isVisible():
            self.hide()
        margin = 82
        self.icon = QtCore.QRect(margin, margin, image_rect.width(), image_rect.height())
        screen = QtGui.QGuiApplication.screenAt(image_rect.center())
        self.background = self._desktop_background(image_rect, screen)
        self.icon_pixels = self._capture_icon_pixels(image_rect)
        if old_size != image_rect.size():
            self._build_blocks()
        self._build_shards()
        self.setGeometry(image_rect.adjusted(-margin, -margin, margin, margin + 10))
        if hasattr(self, "timer"):
            self.show()
            self.update()

    @staticmethod
    def _capture_icon_pixels(rect):
        if QtGui.QGuiApplication.platformName() != "windows":
            return QtGui.QImage()
        desktop = winutil._desktop_listview()
        if not desktop:
            return QtGui.QImage()
        try:
            left, top, right, bottom = win32gui.GetWindowRect(desktop)
        except win32gui.error:
            return QtGui.QImage()
        width, height = right - left, bottom - top
        crop = rect.translated(-left, -top)
        if not QtCore.QRect(0, 0, width, height).contains(crop):
            return QtGui.QImage()
        screen_dc = win32gui.GetDC(0)
        if not screen_dc:
            return QtGui.QImage()
        try:
            source = win32ui.CreateDCFromHandle(screen_dc)
            target = source.CreateCompatibleDC()
            try:
                bitmap = win32ui.CreateBitmap()
                bitmap.CreateCompatibleBitmap(source, width, height)
                previous = target.SelectObject(bitmap)
                try:
                    # Capture Explorer's client area independently of overlapping windows.
                    ok = ctypes.windll.user32.PrintWindow(ctypes.c_void_p(desktop),
                                                         ctypes.c_void_p(target.GetSafeHdc()), 3)
                    if ok and bitmap.GetInfo()["bmBitsPixel"] == 32:
                        bits = bitmap.GetBitmapBits(True)
                        image = QtGui.QImage(bits, width, height, width * 4, QtGui.QImage.Format_RGB32)
                        return image.copy(crop)
                finally:
                    target.SelectObject(previous)
            finally:
                target.DeleteDC()
        except (win32gui.error, win32ui.error):
            pass
        finally:
            win32gui.ReleaseDC(0, screen_dc)
        return QtGui.QImage()

    def _build_blocks(self):
        cell = max(2, round(min(self.icon.width(), self.icon.height()) / 13))
        self.cell = cell
        self.blocks = []
        for i, x in enumerate(range(self.icon.left(), self.icon.right() + 1, cell)):
            for j in range(math.ceil(self.icon.height() / cell)):
                self.blocks.append((QtCore.QRect(x, self.icon.top() + j * cell,
                                                 min(cell, self.icon.right() + 1 - x),
                                                 min(cell, self.icon.height() - j * cell)),
                                    j, (i * 7 + j * 3) % 5))
        self.blocks.sort(key=lambda block: (-block[1], block[2], block[0].x()))

    def _split_at(self, row):
        zigzag = (0, 1, 0, -1, 1, -1, 0)
        progress = row / max(1, self.icon.height() - 1)
        slope = {"pig": -.24, "owl": .15, "penguin": -.10, "octopus": .18}[self.species]
        x = round(self.icon.width() * (.5 + slope * progress))
        x += self.cell * zigzag[(row // self.cell) % len(zigzag)]
        return max(1, min(self.icon.width() - 1, x))

    def _build_shards(self):
        count = 2 if self.species == "pig" else 3
        size = self.icon.size()
        self.shards = [QtGui.QImage(size, QtGui.QImage.Format_ARGB32_Premultiplied) for _ in range(count)]
        self.icon_outline = QtGui.QRegion()
        for shard in self.shards:
            shard.fill(Qt.transparent)
        colors = [self.tint.darker(130), self.tint, self.tint.lighter(130)]
        self.crumb_colors = []
        for y in range(size.height()):
            seam = self._split_at(y)
            progress = y / max(1, size.height() - 1)
            # A wedge is broad enough to carry part of the logo and tapers to a chipped point.
            wedge = 1 - abs(2 * progress - .72)
            middle = max(0, round(size.width() * .19 * wedge))
            first = None
            for x in range(size.width()):
                if self.icon_pixels.isNull():
                    if min(x, size.width() - 1 - x) + min(y, size.height() - 1 - y) < 2:
                        continue
                    index = 0 if x < seam else count - 1
                    color = colors[index]
                else:
                    color = self.icon_pixels.pixelColor(x, y)
                    bg = self.background.pixelColor(x, y)
                    difference = max(abs(color.red() - bg.red()), abs(color.green() - bg.green()),
                                     abs(color.blue() - bg.blue()))
                    if difference < 12:
                        if first is not None:
                            self.icon_outline |= QtGui.QRegion(first, y, x - first, 1)
                            first = None
                        continue
                    if x % self.cell == 0 and y % self.cell == 0 and difference >= 30:
                        self.crumb_colors.append(color)
                index = 1 if count == 3 and abs(x - seam) < middle else (0 if x < seam else count - 1)
                self.shards[index].setPixelColor(x, y, color)
                if first is None:
                    first = x
            if first is not None:
                self.icon_outline |= QtGui.QRegion(first, y, size.width() - first, 1)
        if not self.crumb_colors:
            self.crumb_colors = colors

    @staticmethod
    def _desktop_background(rect, screen):
        image = QtGui.QImage(rect.size(), QtGui.QImage.Format_RGB32)
        rgb = ctypes.windll.user32.GetSysColor(1)
        image.fill(QtGui.QColor(rgb & 255, (rgb >> 8) & 255, (rgb >> 16) & 255))
        if screen is None:
            return image
        try:
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Control Panel\Desktop") as key:
                path, _ = winreg.QueryValueEx(key, "WallPaper")
                mode, _ = winreg.QueryValueEx(key, "WallpaperStyle")
                tile, _ = winreg.QueryValueEx(key, "TileWallpaper")
        except OSError:
            return image
        if not path:
            return image
        wallpaper = QtGui.QPixmap(path)
        if wallpaper.isNull():
            wallpaper = QtGui.QPixmap(str(Path(os.environ["APPDATA"]) / "Microsoft/Windows/Themes/TranscodedWallpaper"))
        if wallpaper.isNull():
            return image
        monitor = screen.virtualGeometry() if mode == "22" else screen.geometry()
        painter = QtGui.QPainter(image)
        painter.translate(-rect.left(), -rect.top())
        if tile == "1":
            offset = rect.topLeft() - monitor.topLeft()
            painter.drawTiledPixmap(rect, wallpaper, offset)
        else:
            size = wallpaper.size()
            if mode == "2":
                size = monitor.size()
            elif mode in ("6", "10", "22"):
                fit = Qt.KeepAspectRatio if mode == "6" else Qt.KeepAspectRatioByExpanding
                size.scale(monitor.size(), fit)
            target = QtCore.QRect(QtCore.QPoint(), size)
            target.moveCenter(monitor.center())
            painter.setRenderHint(QtGui.QPainter.SmoothPixmapTransform)
            painter.drawPixmap(target, wallpaper)
        painter.end()
        return image

    def step(self):
        age = time.monotonic() - self.started
        if self.break_pending and age >= self.BREAK_TIME:
            self.break_pending = False
            self.broken.emit()
        if age >= 10:
            self.timer.stop()
            self.close()
        else:
            self.update()

    def remaining_blocks(self, age):
        restored = int(len(self.blocks) * max(0, age - self.RESTORE_START) / (10 - self.RESTORE_START))
        return self.blocks[restored:]

    def depth_at(self, desktop_x):
        local = min(self.icon.right(), max(self.icon.left(), desktop_x - self.x()))
        return max((r.bottom() + 1 - self.icon.top()
                    for r, _, _ in self.remaining_blocks(time.monotonic() - self.started)
                    if r.left() <= local <= r.right()), default=0)

    def paintEvent(self, event):
        age = time.monotonic() - self.started
        p = QtGui.QPainter(self)
        p.setClipRect(self.icon)
        if age < self.BREAK_TIME:
            self._draw_bite_cracks(p, age)
        else:
            edge = {}
            for rect, _, _ in self.remaining_blocks(age):
                p.drawImage(rect, self.background, rect.translated(-self.icon.topLeft()))
                if rect.x() not in edge:
                    edge[rect.x()] = rect
            for rect in edge.values():
                y = rect.bottom() + 1
                sx, sy = rect.center().x() - self.icon.x(), y - self.icon.y()
                if not self.icon_pixels.isNull() and sy + 1 < self.icon.height():
                    color = self.icon_pixels.pixelColor(sx, sy + 1)
                    if color == self.background.pixelColor(sx, sy + 1):
                        continue
                    p.fillRect(rect.x(), y, rect.width(), 1, color.darker(210))
                    p.fillRect(rect.x(), y + 1, rect.width(), 1, color.lighter(140))
        p.setClipping(False)
        age -= self.BREAK_TIME
        if age < 0:
            p.end()
            return
        if age < .92:
            self._draw_falling_chips(p, age)
        if age < .80:
            p.setPen(Qt.NoPen)
            p.setOpacity(1 - (age / .80) ** 2)
            for i in range(8):
                fall = max(0, age - i * .035)
                if fall == 0:
                    continue
                x = self.icon.x() + self.icon.width() * (i + 1) // 9
                y = self.icon.center().y() + round(35 * fall + 75 * fall * fall)
                size = max(2, self.cell - i % 2)
                color = self.crumb_colors[i * len(self.crumb_colors) // 8]
                p.fillRect(x, y, size, size, color.darker(145))
                p.fillRect(x, y, size - 1, 1, color.lighter(135))
        p.end()

    def _draw_bite_cracks(self, painter, age):
        painter.save()
        if not self.icon_outline.isEmpty():
            painter.setClipRegion(self.icon_outline.translated(self.icon.topLeft()), Qt.IntersectClip)
        unit = self.cell
        length = min(self.icon.height(), round(unit * 2 + self.icon.height() * age / self.BREAK_TIME))
        points = []
        for row in range(0, length, unit):
            x, y = self.icon.x() + self._split_at(row), self.icon.y() + row
            points.extend((QtCore.QPoint(x, y), QtCore.QPoint(x, y + unit)))
        painter.setPen(QtGui.QPen(self.tint.lighter(180), max(2, unit)))
        painter.drawPolyline(QtGui.QPolygon(points))
        painter.setPen(QtGui.QPen(self.tint.darker(420), max(1, unit // 2)))
        painter.drawPolyline(QtGui.QPolygon(points))
        painter.restore()

    def _draw_falling_chips(self, painter, age):
        for index, shard in enumerate(self.shards):
            direction = (2 * index / (len(self.shards) - 1)) - 1
            dx = round(direction * (self.cell + self.icon.width() * age * .72))
            dy = round(15 * age + (84 + 24 * index) * age ** 2)
            center = self.icon.center()
            painter.save()
            painter.setOpacity(min(1, (.92 - age) * 4))
            painter.translate(center.x() + dx, center.y() + dy)
            painter.rotate(direction * min(13, age * 24))
            painter.drawImage(self.icon.topLeft() - center, shard)
            painter.restore()

class FoodWindow(QtWidgets.QWidget):
    """Một món ăn (hình pixel) rơi xuống màn hình. Bấm chuột xuyên qua được."""

    def __init__(self, art, ps):
        super().__init__()
        self.art, self.ps = art, ps
        self.setWindowFlags(Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint | Qt.Tool
                            | Qt.WindowDoesNotAcceptFocus | Qt.NoDropShadowWindowHint)
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setAttribute(Qt.WA_ShowWithoutActivating)
        self.setAttribute(Qt.WA_TransparentForMouseEvents)
        self.resize((len(art[0]) + 2) * ps, (len(art) + 2) * ps)

    def paintEvent(self, _):
        p = QtGui.QPainter(self)
        ps, art = self.ps, self.art
        cells = {(x, y) for y, row in enumerate(art) for x, ch in enumerate(row) if ch != "."}
        dark = QtGui.QColor(38, 40, 50)
        for (x, y) in cells:                                   # viền tối 1 pixel quanh món ăn
            for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                if (x + dx, y + dy) not in cells:
                    p.fillRect((x + dx + 1) * ps, (y + dy + 1) * ps, ps, ps, dark)
        for y, row in enumerate(art):
            for x, ch in enumerate(row):
                if ch != ".":
                    p.fillRect((x + 1) * ps, (y + 1) * ps, ps, ps, QtGui.QColor(*FOOD_PAL[ch]))
        p.end()


class BallWindow(QtWidgets.QWidget):
    """Quả bóng nảy trên mọi bề mặt (thanh tiêu đề cửa sổ, biểu tượng desktop, sàn). Bấm chuột xuyên qua được."""

    def __init__(self, r):
        super().__init__()
        self.r, self.ang = r, 0.0
        self.setWindowFlags(Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint | Qt.Tool
                            | Qt.WindowDoesNotAcceptFocus | Qt.NoDropShadowWindowHint)
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setAttribute(Qt.WA_ShowWithoutActivating)
        self.setAttribute(Qt.WA_TransparentForMouseEvents)
        self.resize(2 * r + 8, 2 * r + 8)

    def set_state(self, x, y, ang):
        self.ang = ang
        self.move(int(x - self.width() / 2), int(y - self.height() / 2))
        self.update()

    def paintEvent(self, _):
        p = QtGui.QPainter(self)
        r, c = self.r, QtCore.QPointF(self.width() / 2, self.height() / 2)
        path = QtGui.QPainterPath()
        path.addEllipse(c, r, r)
        p.setClipPath(path)
        p.translate(c)
        p.rotate(math.degrees(self.ang))                     # lăn theo quãng đường đi
        for i, col in enumerate(((235, 70, 70), (252, 252, 252), (70, 130, 230), (252, 252, 252))):
            p.fillRect(QtCore.QRectF(-r + i * r / 2, -r, r / 2 + 1, 2 * r), QtGui.QColor(*col))
        p.resetTransform()
        p.setClipping(False)
        p.setPen(QtGui.QPen(QtGui.QColor(38, 40, 50), max(2, r // 5)))
        p.setBrush(Qt.NoBrush)
        p.setRenderHint(QtGui.QPainter.Antialiasing, True)
        p.drawEllipse(c, r, r)
        p.end()
