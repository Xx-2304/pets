"""Chế độ Tương tác với chủ, chỉ nhận thao tác khi người dùng bật."""
import statistics
import time

from PyQt5 import QtCore, QtGui, QtWidgets
from PyQt5.QtCore import Qt

from config import beep_async, clamp, save_json
from owner_guide import CursorGuide
from pet_life import TOY_COLORS, TOY_SIZE, paint_toy, valid_toy


class ToyPlacement(QtWidgets.QWidget):
    finished = QtCore.pyqtSignal(object)
    closed = QtCore.pyqtSignal()

    def __init__(self):
        super().__init__(None, Qt.Tool | Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint)
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setAttribute(Qt.WA_DeleteOnClose)
        self.setFocusPolicy(Qt.StrongFocus)
        self.setCursor(Qt.CrossCursor)
        self.timeout = QtCore.QTimer(self, singleShot=True, timeout=self.close)
        self.timeout.start(30000)
        bounds = QtCore.QRect()
        for screen in QtWidgets.QApplication.screens():
            bounds = bounds.united(screen.geometry())
        self.setGeometry(bounds)

    def closeEvent(self, event):
        self.closed.emit()
        super().closeEvent(event)

    def keyPressEvent(self, event):
        if event.key() == Qt.Key_Escape:
            self.close()

    def mouseReleaseEvent(self, event):
        if event.button() == Qt.LeftButton:
            point = (event.globalX(), event.globalY())
            self.close()
            self.finished.emit(point)

    def paintEvent(self, _):
        painter = QtGui.QPainter(self)
        painter.fillRect(self.rect(), QtGui.QColor(22, 27, 49, 62))
        painter.setRenderHint(QtGui.QPainter.Antialiasing)
        area = QtWidgets.QApplication.primaryScreen().availableGeometry()
        strip = QtCore.QRect(area.x() - self.x() + 12, area.y() - self.y() + 16, max(1, area.width() - 24), 40)
        painter.setPen(Qt.NoPen)
        painter.setBrush(QtGui.QColor("#23253c"))
        painter.drawRoundedRect(strip, 8, 8)
        painter.setPen(Qt.white)
        painter.drawText(strip, Qt.AlignCenter, "Bấm vào desktop để thả đồ chơi · Esc để hủy")


class RhythmDialog(QtWidgets.QDialog):
    def __init__(self, mode, parent):
        super().__init__(parent)
        self.mode = mode
        self.setWindowTitle("Chơi nhịp với pet")
        self.setWindowFlag(Qt.WindowStaysOnTopHint)
        layout = QtWidgets.QVBoxLayout(self)
        layout.addWidget(QtWidgets.QLabel("Gõ Space ít nhất ba lần để lấy nhịp."))
        self.status = QtWidgets.QLabel("Sẵn sàng")
        layout.addWidget(self.status)
        row = QtWidgets.QHBoxLayout()
        tap = QtWidgets.QPushButton("Gõ nhịp")
        self.replay = QtWidgets.QPushButton("Chơi lại 8 nhịp")
        self.replay.setEnabled(False)
        stop = QtWidgets.QPushButton("Dừng")
        for button in (tap, self.replay, stop):
            row.addWidget(button)
            button.setAutoDefault(False)
        layout.addLayout(row)
        tap.clicked.connect(self.tap)
        self.replay.clicked.connect(mode.play_rhythm)
        stop.clicked.connect(mode.stop_rhythm)
        key = QtWidgets.QShortcut(QtGui.QKeySequence(Qt.Key_Space), self)
        key.setAutoRepeat(False)
        key.activated.connect(self.tap)
        self.finished.connect(lambda _: mode.stop_rhythm())

    def tap(self):
        beat = self.mode.tap()
        self.status.setText(f"{round(60 / beat)} nhịp/phút" if beat else "Gõ thêm để xác định nhịp")
        self.replay.setEnabled(beat is not None)


class PixelGrid(QtWidgets.QWidget):
    def __init__(self):
        super().__init__()
        self.cell = 22
        self.color = 2
        self.pixels = [[0] * TOY_SIZE for _ in range(TOY_SIZE)]
        self.setFixedSize(self.cell * TOY_SIZE + 1, self.cell * TOY_SIZE + 1)

    def draw_cell(self, event):
        x, y = event.x() // self.cell, event.y() // self.cell
        if 0 <= x < TOY_SIZE and 0 <= y < TOY_SIZE:
            self.pixels[y][x] = self.color
            self.update()

    def mousePressEvent(self, event):
        if event.button() == Qt.LeftButton:
            self.draw_cell(event)

    def mouseMoveEvent(self, event):
        if event.buttons() & Qt.LeftButton:
            self.draw_cell(event)

    def paintEvent(self, _):
        painter = QtGui.QPainter(self)
        painter.fillRect(self.rect(), QtGui.QColor("#e9edf4"))
        paint_toy(painter, self.pixels, 0, 0, self.cell)
        painter.setPen(QtGui.QColor("#b5bfce"))
        for i in range(TOY_SIZE + 1):
            edge = i * self.cell
            painter.drawLine(0, edge, self.width(), edge)
            painter.drawLine(edge, 0, edge, self.height())

    def umbrella(self):
        self.pixels = [[int(c) for c in row] for row in (
            "000001000000", "000111110000", "001333331000", "013333333100",
            "133333333310", "111111111110", "000001000000", "000001000000",
            "000001000000", "000001010000", "000001110000", "000000000000")]
        self.update()


class ToyDialog(QtWidgets.QDialog):
    def __init__(self, pets, parent):
        super().__init__(parent)
        self.setWindowTitle("Xưởng đồ chơi pixel")
        self.setWindowFlag(Qt.WindowStaysOnTopHint)
        layout = QtWidgets.QVBoxLayout(self)
        self.grid = PixelGrid()
        layout.addWidget(self.grid, alignment=Qt.AlignHCenter)
        palette = QtWidgets.QHBoxLayout()
        palette.setSpacing(4)
        for i, color in enumerate(TOY_COLORS, 1):
            button = QtWidgets.QPushButton()
            button.setFixedSize(25, 24)
            button.setStyleSheet(f"background: {color}; border: 1px solid #41465a")
            button.setAccessibleName(f"Màu {i}")
            button.clicked.connect(lambda _, j=i: setattr(self.grid, "color", j))
            palette.addWidget(button)
        erase = QtWidgets.QPushButton("Tẩy")
        erase.clicked.connect(lambda: setattr(self.grid, "color", 0))
        sample = QtWidgets.QPushButton("Mẫu ô")
        sample.clicked.connect(self.grid.umbrella)
        palette.addWidget(erase)
        palette.addWidget(sample)
        layout.addLayout(palette)
        form = QtWidgets.QFormLayout()
        self.target = QtWidgets.QComboBox()
        self.target.addItem("Cả nhóm", None)
        for pet in pets:
            self.target.addItem(pet.sp["name"], pet.species)
        form.addRow("Ai chơi", self.target)
        layout.addLayout(form)
        self.status = QtWidgets.QLabel()
        layout.addWidget(self.status)
        buttons = QtWidgets.QDialogButtonBox()
        buttons.addButton("Thả lên desktop", QtWidgets.QDialogButtonBox.AcceptRole)
        buttons.addButton("Hủy", QtWidgets.QDialogButtonBox.RejectRole)
        buttons.accepted.connect(self._submit)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)

    def _submit(self):
        if valid_toy(self.grid.pixels):
            self.accept()
        else:
            self.status.setText("Vẽ một món đồ trước khi thả.")


class ToyWidget(QtWidgets.QWidget):
    def __init__(self, pixels):
        super().__init__(None, Qt.Tool | Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint | Qt.WindowTransparentForInput)
        self.pixels = pixels
        self.pose = None
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setAttribute(Qt.WA_ShowWithoutActivating)
        self.resize(96, 70)

    def paintEvent(self, _):
        painter = QtGui.QPainter(self)
        painter.translate(self.width() / 2, self.height() / 2)
        if self.pose == "pig":
            painter.rotate(180)
        elif self.pose in ("penguin", "octopus"):
            painter.scale(1.4, 0.43 if self.pose == "penguin" else 0.62)
        paint_toy(painter, self.pixels, -30, -30, 5)


class OwnerPlay(QtCore.QObject):
    def __init__(self, hub):
        super().__init__(hub)
        self.hub = hub
        self.enabled = False
        self.guide = CursorGuide(self)
        self.canvas = self.dialog = self.toy = None
        self.moves = {}
        self.poses = {}
        self.taps = []
        self.beat_index = self.beats_left = 0
        self.rhythm = QtCore.QTimer(self, timeout=self._replay_beat)
        self.toy_timer = QtCore.QTimer(self, interval=33, timeout=self._toy_tick)

    def pets(self):
        pets = self.hub.friends.active() if self.hub.friends else (self.hub,)
        return [p for p in pets if p.isVisible()]

    def busy(self, pet):
        return (self.enabled and (self.guide.controls(pet) or self.canvas is not None or self.dialog is not None or self.toy is not None or
                any(actor is pet and getattr(actor, attr) is move for (actor, attr), move in self.moves.items())))

    def set_enabled(self, enabled):
        self.enabled = bool(enabled)
        if self.enabled:
            return
        self.guide.stop()
        self.stop_rhythm()
        self.taps.clear()
        self.beat_index = 0
        for window in (self.canvas, self.dialog):
            if window is not None:
                window.close()
        self._close_toy()
        for pet in {actor for actor, _ in self.moves}:
            self.cancel_moves(pet)
        for pet, (state, end) in self.poses.items():
            if pet.state == state and abs(pet.t + pet.state_t - end) < 0.12:
                pet._set("idle" if pet.on is not None else "fall", 0.8)
        self.poses.clear()

    def cancel_moves(self, pet):
        for attr in ("fly_goal", "surf", "goto"):
            move = self.moves.pop((pet, attr), None)
            if move is None or getattr(pet, attr) is not move:
                continue
            if attr == "fly_goal":
                pet.land()
                continue
            setattr(pet, attr, None)
            if attr == "surf":
                pet.sink = 0.0
            pet.vx = 0.0
            if pet.state in ("slide", "curl", "roll", "surf", "walk", "run"):
                pet._set("idle" if pet.on is not None else "fall", 0.8)

    def _pose(self, pet, state, duration):
        pet._set(state, duration)
        self.poses[pet] = (state, pet.t + duration)

    def _canvas(self, callback):
        if not self.enabled or self.canvas is not None:
            return
        canvas = ToyPlacement()
        self.canvas = canvas

        def clear_canvas():
            if self.canvas is canvas:
                self.canvas = None

        canvas.closed.connect(clear_canvas)
        canvas.finished.connect(lambda value: QtCore.QTimer.singleShot(0, lambda: callback(value) if self.enabled else None))
        canvas.show()
        canvas.raise_()
        canvas.activateWindow()
        canvas.setFocus()

    def _ready(self, pet):
        return (pet.on is not None and not (pet.dragging or pet.social or pet.errand or pet.ride_on or pet.focus_until)
                and pet.state not in ("climb", "cling", "drag", "dive_in", "swim", "dive_out", "surf", "peek"))

    def _move(self, pet, x, y):
        if self.guide.controls(pet) or not self._ready(pet):
            return
        pet._wake_for()
        pet.follow_until = 0.0
        seg = pet._seg_here()
        if seg is None:
            return
        if pet.can_fly:
            target, tx = pet.landing_near(x, y)
            if target is not None:
                goal = dict(x=tx, y=None, left=target.left, key=target.key, tol=10,
                            until=time.time() + 14, finished=False, done=False)
                pet.start_fly(goal)
                self.moves[pet, "fly_goal"] = goal
            return
        margin = min(max(10, pet.sw * 0.42), (seg.x1 - seg.x0) / 2)
        tx = clamp(x, seg.x0 + margin, seg.x1 - margin)
        direction = 1 if tx >= pet.px else -1
        if pet.sp.get("swim"):
            if pet.start_surf((tx,)):
                self.moves[pet, "surf"] = pet.surf
        else:
            duration = max(1.4, abs(tx - pet.px) / (95 * pet.u * max(0.3, pet.cfg["speed"])) + 1.2)
            goal = dict(x=tx, run=False, tol=max(10, 9 * pet.u), until=time.time() + duration,
                        finished=False, done=False)
            if pet.species == "pig":
                pet.roll(dur=duration, direction=direction, goto=goal, quiet=True)
            else:
                pet.start_slide(v0=280 * pet.cfg["speed"], dur=duration, direction=direction, goto=goal, quiet=True)
            self.moves[pet, "goto"] = goal

    def open_rhythm(self, parent):
        if not self.enabled or self.dialog is not None:
            return
        self.taps.clear()
        self.dialog = RhythmDialog(self, parent)
        try:
            self.dialog.exec_()
        finally:
            self.dialog = None

    def tap(self, now=None):
        if not self.enabled:
            return None
        now = time.monotonic() if now is None else now
        if self.taps and now - self.taps[-1] > 2:
            self.taps.clear()
        if not self.taps or now - self.taps[-1] >= 0.16:
            self.taps = [*self.taps[-7:], now]
            self.stop_rhythm()
            self._beat()
        return self.interval()

    def interval(self):
        return statistics.median(b - a for a, b in zip(self.taps, self.taps[1:])) if len(self.taps) >= 3 else None

    def play_rhythm(self):
        beat = self.interval()
        if self.enabled and beat is not None:
            self.beat_index, self.beats_left = 0, 8
            self.rhythm.start(round(beat * 1000))
            self._replay_beat()

    def stop_rhythm(self):
        self.rhythm.stop()
        self.beats_left = 0

    def _replay_beat(self):
        if self.enabled and self.beats_left:
            self._beat()
            self.beats_left -= 1
        if not self.beats_left:
            self.rhythm.stop()

    def _beat(self):
        if not self.enabled:
            return
        index = self.beat_index % 4
        self.beat_index += 1
        for pet in self.pets():
            if self.guide.controls(pet) or not self._ready(pet) or pet.state in ("slide", "roll", "curl"):
                continue
            pet._wake_for()
            species = pet.species
            if species == "pig":
                pet.squash = 0.32
                self._pose(pet, "stretch", 0.32)
                pet.emit("puff", 1)
            elif species == "octopus" and index % 2 == 1:
                self._pose(pet, "wave", 0.33)
                pet.emit_bubble(2)
            elif species == "owl" and index == 3:
                self._pose(pet, "tower_flap", 0.35)
                pet.emit("note", 1)
            elif species == "penguin" and index == 2:
                self._move(pet, pet.px + pet.face * 32 * pet.u, pet.y)
                pet.emit("note", 1)
        if self.hub.cfg.get("sound") and not self.hub.focus_quiet:
            beep_async([((190, 420, 660, 880)[index], 68)])

    def open_toys(self, parent):
        if not self.enabled or self.dialog is not None:
            return
        self.dialog = ToyDialog(self.pets(), parent)
        try:
            if self.dialog.exec_() and self.enabled:
                pixels, species = self.dialog.grid.pixels, self.dialog.target.currentData()
                self._canvas(lambda point: self.place_toy(pixels, species, point))
        finally:
            self.dialog = None

    def place_toy(self, pixels, species, point):
        if not self.enabled or not valid_toy(pixels):
            return
        self._close_toy()
        self.toy = ToyWidget(pixels)
        self.toy.move(round(point[0] - 48), round(point[1] - 35))
        self.toy.show()
        self.toy_queue = [p for p in self.pets() if species in (None, p.species)]
        self.toy_pet = None
        self.toy_next = time.monotonic() + 0.75
        self.toy_wait_until = self.toy_next + 5
        self.toy_timer.start()

    def _toy_tick(self):
        if not self.enabled or self.toy is None:
            self._close_toy()
            return
        now = time.monotonic()
        if now >= self.toy_next:
            self.toy_queue = [p for p in self.toy_queue if p in self.pets()]
            ready = next((p for p in self.toy_queue if self._ready(p) and not self.guide.controls(p)), None)
            if ready is None:
                if self.toy_queue and now < self.toy_wait_until:
                    self.toy_pet = None
                    self.toy_next = now + 0.35
                    return
                self._close_toy()
                return
            self.toy_queue.remove(ready)
            self.toy_pet = ready
            self.toy_origin = (self.toy.x(), self.toy.y())
            self.toy_next = now + 2.7
            self.toy_wait_until = self.toy_next + 5
            self.toy.pose = ready.species
            self.toy.update()
            ready.st["dream_toy"] = self.toy.pixels
            save_json(ready.state_file, ready.st)
            if ready.species == "pig":
                ready._wake_for()
                self._pose(ready, "happy", 1.7)
                ready.emit("heart", 2)
            else:
                direction = ready._runway_direction() or (ready.face or 1)
                distance = 155 if ready.species == "owl" else 115
                self._move(ready, ready.px + direction * distance * ready.u, ready.y)
        if self.toy_pet is not None:
            pet = self.toy_pet
            h = {"pig": -0.95 * pet.sh, "owl": 10, "penguin": -3, "octopus": -8}[pet.species]
            mix = clamp((2.7 - (self.toy_next - now)) / 0.42, 0, 1)
            mix = mix * mix * (3 - 2 * mix)
            x, y = pet.px - 48, pet.y + h - 35
            self.toy.move(round(self.toy_origin[0] * (1 - mix) + x * mix),
                          round(self.toy_origin[1] * (1 - mix) + y * mix))

    def _close_toy(self):
        self.toy_timer.stop()
        if self.toy is not None:
            self.toy.close()
            self.toy.deleteLater()
            self.toy = None
