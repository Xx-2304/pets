"""Interactive landmarks for the pet portraits in the control panel."""
from dataclasses import dataclass
import math
import time

from PyQt5 import QtCore, QtGui


@dataclass(frozen=True)
class Landmark:
    name: str
    x: float
    y: float
    pose: str
    effect: str | None
    message: str
    scale: float = 1.0


LANDMARKS = {
    "penguin": (
        Landmark("Tảng băng xa bên phải", .90, .477, "idle", "ice", "Cánh Cụt nhảy lên tảng băng xa bên phải rồi đứng dậy.", .49),
        Landmark("Hang băng", .22, .55, "sit", "snow", "Cánh Cụt ghé hang và phủi những hạt tuyết nhỏ.", .66),
        Landmark("Tảng băng nổi", .47, .53, "happy", "ice", "Cánh Cụt nhảy lên tảng băng nổi.", .58),
        Landmark("Vị trí giữa", .50, .90, "idle", None, "Cánh Cụt đứng dậy ở vị trí xuất phát."),
    ),
    "octopus": (
        Landmark("Bãi cát", .14, .373, "idle", None, "Bạch Tuộc lên bãi cát và đứng ngắm biển.", .66),
        Landmark("Rạn san hô", .70, .70, "surf", "bubble", "Bạch Tuộc luồn qua san hô, để lại một dải bong bóng.", .66),
        Landmark("Mặt nước", .46, .43, "surf", "ripple", "Bạch Tuộc ngoi lên, gợn nước lan ra hai bên.", .52),
        Landmark("Vị trí giữa", .50, .90, "idle", None, "Bạch Tuộc quay về vị trí xuất phát."),
    ),
    "pig": (
        Landmark("Ổ rơm", .20, .64, "sleep", "straw", "Heo vùi mình vào ổ rơm dưới ánh đèn ấm.", .63),
        Landmark("Vũng bùn", .66, .82, "happy", "mud", "Heo lăn vào vũng bùn, bắn vài giọt lên bờ.", .84),
        Landmark("Máng nước", .86, .65, "sit", "ripple", "Heo ghé máng uống nước. Mặt nước gợn nhẹ.", .61),
        Landmark("Vị trí giữa", .50, .90, "idle", None, "Heo đứng lại ở vị trí xuất phát."),
    ),
    "owl": (
        Landmark("Cành cây", .42, .21, "sit", "leaf", "Cú đậu trên cành. Vài chiếc lá rơi theo nhịp cánh.", .51),
        Landmark("Đèn lồng", .16, .46, "look", "glow", "Cú đậu cạnh đèn, ánh vàng hút đom đóm lại gần.", .61),
        Landmark("Gốc cây", .752, .785, "sit", "leaf", "Cú đáp xuống mặt gốc cây.", .85),
        Landmark("Vị trí giữa", .50, .90, "idle", "glow", "Cú quay về giữa cảnh, giữa những đốm sáng đom đóm."),
    ),
}
TRAVEL_POSE = {"penguin": "slide", "octopus": "surf", "pig": "curl", "owl": "fly"}
COLORS = {
    "ice": "#baf0ff", "snow": "#ffffff", "bubble": "#8af4ef", "pearl": "#ffe4a8",
    "ripple": "#aeeafa", "straw": "#ffd273", "mud": "#c68e61", "leaf": "#b6db78", "glow": "#ffe492",
}

PROPS = {
    "penguin": (("Tinh thể băng", .30, .43, "ice"), ("Cành hoa tuyết", .15, .09, "snow"),
                ("Mặt hồ", .65, .52, "ripple"), ("Bụi tuyết", .15, .83, "snow")),
    "octopus": (("Vỏ sò", .80, .82, "pearl"), ("Cụm san hô", .89, .64, "bubble"),
                ("Rong biển", .13, .66, "bubble"), ("Sóng ven bờ", .27, .39, "ripple")),
    "pig": (("Đèn trong chuồng", .28, .39, "glow"), ("Ổ rơm", .18, .56, "straw"),
            ("Máng nước", .86, .61, "ripple"), ("Vũng bùn", .69, .75, "mud")),
    "owl": (("Đèn lồng", .145, .43, "glow"), ("Tán lá", .54, .14, "leaf"),
            ("Đom đóm", .56, .68, "glow"), ("Nấm dưới gốc cây", .28, .64, "leaf")),
}
TOUCH = {
    "penguin": ("happy", "ice", "Cánh Cụt vẫy cánh, đá nhẹ một nhúm tuyết."),
    "octopus": ("surf", "bubble", "Bạch Tuộc vẫy xúc tu, thổi một chùm bong bóng."),
    "pig": ("happy", "straw", "Heo cựa mình, làm vài cọng rơm tung lên."),
    "owl": ("fly", "leaf", "Cú giật mình vỗ cánh, làm lá rơi."),
}
VISITS = {
    "penguin": {"owl": "Cú bay sát mặt hồ và thả một chiếc lá cho Cánh Cụt đón.",
                "octopus": "Bạch Tuộc trồi lên ở mép hồ, Cánh Cụt trượt lại chào.",
                "pig": "Heo lăn tới sát hồ, Cánh Cụt nhảy né bụi tuyết."},
    "octopus": {"owl": "Cú lượn qua mặt biển, Bạch Tuộc thổi bong bóng lên chào.",
                "penguin": "Cánh Cụt trượt đến bờ, Bạch Tuộc vẫy xúc tu từ dưới nước.",
                "pig": "Heo chạy ra bãi cát, Bạch Tuộc quẫy nước bắn nhẹ lên bờ."},
    "pig": {"owl": "Cú liệng qua sân và thả một chiếc lá xuống ổ rơm.",
            "penguin": "Cánh Cụt nhảy né khi Heo lăn qua sân rơm.",
            "octopus": "Bạch Tuộc nhô lên từ máng nước, Heo tò mò ghé lại."},
    "owl": {"penguin": "Cánh Cụt chạy tới bìa rừng, Cú vỗ cánh gọi đom đóm.",
            "pig": "Heo lăn tới gốc cây, Cú bay lên nhường chỗ.",
            "octopus": "Bạch Tuộc trồi lên cạnh gốc cây, Cú bay xuống chào."},
}


class Habitat:
    """Animation state belongs to the portrait widget, separate from the desktop pet."""

    def __init__(self, widget, pet):
        self.widget = widget
        self.pet = pet
        self.landmarks = LANDMARKS[pet.species]
        home = self.landmarks[-1]
        self.position = self.origin = (home.x, home.y)
        self.scale = self.origin_scale = home.scale
        self.destination = None
        self.arrived = None
        self.hovered = None
        self.direction = 1
        self.started = time.monotonic()
        self.duration = 1
        self.frames = {}
        self.trail = []
        self.traces = []
        self.bursts = []
        self.lit = {}
        self.reaction = None
        self.guest = None
        self.sprite_bounds = QtCore.QRectF()
        self.travel_pose = "idle"
        self.timer = QtCore.QTimer(widget, interval=32, timeout=self.tick)

    @staticmethod
    def point(art, x, y):
        return QtCore.QPointF(art.left() + art.width() * x, art.top() + art.height() * y)

    def marker(self, art, index):
        spot = self.landmarks[index]
        return self.point(art, spot.x, max(.06, spot.y - .065))

    def pick(self, art, point):
        if not art.contains(point):
            return None
        def distance(index):
            marker = self.marker(art, index)
            return math.hypot(point.x() - marker.x(), point.y() - marker.y())
        index = min(range(len(self.landmarks)), key=distance)
        spot = self.landmarks[index]
        x = (point.x() - art.left()) / art.width()
        y = (point.y() - art.top()) / art.height()
        if distance(index) <= 29 or ((x - spot.x) / .11) ** 2 + ((y - spot.y) / .13) ** 2 <= 1:
            return index
        return None

    def go(self, index):
        self.origin = self.position
        self.origin_scale = self.scale
        self.destination = self.landmarks[index]
        self.travel_pose = TRAVEL_POSE[self.pet.species]
        self.arrived = None
        self.reaction = None
        self.started = time.monotonic()
        dx = self.destination.x - self.origin[0]
        dy = self.destination.y - self.origin[1]
        self.direction = -1 if dx < 0 else 1
        self.duration = min(1.8, max(.65, math.hypot(dx, dy) * 2.2))
        self.widget.habitat_status.emit(f"{self.pet.sp['name']} đang đến {self.destination.name.lower()}…")
        self.timer.start()
        self.widget.update()

    def use_prop(self, index):
        name, x, y, effect = PROPS[self.pet.species][index]
        if effect == "glow":
            on = not self.lit.get(index, True)
            self.lit[index] = on
            self.widget.habitat_status.emit(f"{name}: {'sáng lên' if on else 'dịu xuống'}.")
            if not on:
                self.widget.update()
                return
        else:
            self.widget.habitat_status.emit(f"{name} khẽ chuyển động.")
        self.react("look", x, y, effect)

    def react(self, pose, x, y, effect):
        now = time.monotonic()
        self.reaction = (pose, now)
        self.bursts = (self.bursts + [(x, y, effect, now)])[-12:]
        self.timer.start()
        self.widget.update()

    def touch(self):
        pose, effect, text = TOUCH[self.pet.species]
        if self.arrived is not None and self.arrived.pose == "sleep":
            pose = "sleep"
        elif self.pet.species == "owl" and self.arrived and self.arrived.pose == "sit":
            pose = "look"
        if self.arrived and self.arrived.effect in ("mud", "straw", "ripple"):
            effect = self.arrived.effect
        self.react(pose, *self.position, effect)
        self.widget.habitat_status.emit(text)

    def invite(self, pet):
        self.guest = (pet, time.monotonic())
        self.widget.habitat_status.emit(VISITS[self.pet.species][pet.species])
        self.timer.start()
        self.widget.update()

    def route(self, t):
        target = self.destination
        species = self.pet.species
        pose = TRAVEL_POSE[species]
        arc = .12 if species == "owl" else 0
        if species == "penguin" and target.name.startswith("Tảng"):
            edge = (target.x - math.copysign(.12, target.x - self.origin[0]), min(.81, target.y + .12))
            if t < .64:
                start, end, phase = self.origin, edge, t / .64
                arc = 0
            else:
                start, end, phase = edge, (target.x, target.y), (t - .64) / .36
                pose, arc = "happy", .09
        elif species == "octopus" and (target.name == "Bãi cát" or self.origin[0] < .22 and self.origin[1] < .42):
            shore = (.24, .43)
            if t < .72:
                start, end, phase = self.origin, shore, t / .72
                if self.origin[0] < .22:
                    pose = "walk"
            else:
                start, end, phase = shore, (target.x, target.y), (t - .72) / .28
                if target.name == "Bãi cát":
                    pose = "walk"
        else:
            start, end, phase = self.origin, (target.x, target.y), t
        smooth = phase * phase * (3 - 2 * phase)
        x = start[0] + (end[0] - start[0]) * smooth
        y = start[1] + (end[1] - start[1]) * smooth - math.sin(math.pi * phase) * arc
        self.travel_pose = pose
        return x, max(.19, y)

    def tick(self):
        if not self.widget.isVisible():
            self.timer.stop()
            return
        now = time.monotonic()
        if self.destination is not None:
            t = min(1, (now - self.started) / self.duration)
            eased = t * t * (3 - 2 * t)
            target = self.destination
            self.scale = self.origin_scale + (target.scale - self.origin_scale) * eased
            x, y = self.position = self.route(t)
            self.trail.append((x, y, now))
            species = self.pet.species
            mark = "wet" if species == "octopus" and self.travel_pose == "walk" else "ice" if species == "penguin" and self.travel_pose == "slide" else None
            if mark and (not self.traces or now - self.traces[-1][3] > .12):
                self.traces = (self.traces + [(x, y, mark, now)])[-90:]
            if t == 1:
                self.arrived, self.destination = target, None
                self.started = now
                if target.effect in ("mud", "straw", "ripple", "ice"):
                    self.traces.append((x, y, target.effect, now))
                self.widget.habitat_status.emit(target.message)
        self.trail = [sample for sample in self.trail if now - sample[2] < .65]
        self.traces = [sample for sample in self.traces if now - sample[3] < 14]
        self.bursts = [sample for sample in self.bursts if now - sample[3] < 2.6]
        if self.reaction and now - self.reaction[1] > 1.6:
            self.reaction = None
        if self.guest and now - self.guest[1] >= 5:
            self.guest = None
        if self.destination is None and not (self.traces or self.bursts or self.guest) and now - self.started > 2.6:
            self.timer.stop()
        self.widget.update()

    def sprite(self, pose, reverse, elapsed, pet=None):
        pet = pet or self.pet
        frames = pet.frames.get(pose, pet.frames["idle"])
        index = int(elapsed * 8) % len(frames)
        key = (pet.species, pose, reverse, index)
        if key not in self.frames:
            frame = frames[index][int(reverse)]
            rect = QtGui.QRegion(frame.mask()).boundingRect()
            self.frames[key] = frame.copy(rect) if not rect.isEmpty() else frame
        return self.frames[key]

    def paint(self, painter, art):
        now = time.monotonic()
        elapsed = now - self.started
        painter.save()
        painter.setClipRect(art)
        for i, (_, x, y, effect) in enumerate(PROPS[self.pet.species]):
            q = self.point(art, x, y)
            color = QtGui.QColor(COLORS[effect])
            color.setAlpha(215 if self.lit.get(i, True) else 75)
            painter.setPen(QtGui.QPen(color, 1.5))
            painter.setBrush(QtGui.QColor(42, 38, 66, 135))
            painter.drawRoundedRect(QtCore.QRectF(q.x() - 5, q.y() - 5, 10, 10), 2, 2)
        for x, y, kind, started in self.traces:
            age = max(0, min(1, (now - started) / 14))
            color = QtGui.QColor({"wet": "#456876", "mud": "#654129", "straw": "#80501f",
                                  "ice": "#c9f4ff", "ripple": "#9de9ee"}[kind])
            color.setAlpha(int((1 - age) * 125))
            point = self.point(art, x, y)
            painter.setPen(QtGui.QPen(color, 1.5))
            painter.setBrush(color if kind in ("mud", "wet", "straw") else QtCore.Qt.NoBrush)
            if kind == "ice":
                painter.drawLine(point - QtCore.QPointF(9, 1), point + QtCore.QPointF(9, 1))
            else:
                width = {"straw": 24, "mud": 13, "wet": 4, "ripple": 12 + age * 34}[kind]
                painter.drawEllipse(point, width, width * .25)
        for i, spot in enumerate(self.landmarks):
            marker = self.marker(art, i)
            hot = i == self.hovered
            radius = 13 if hot else 10
            painter.setPen(QtGui.QPen(QtGui.QColor("#fff3d6"), 1.5))
            painter.setBrush(QtGui.QColor("#7054a5" if hot else "#473968"))
            painter.drawEllipse(marker, radius, radius)
            painter.setPen(QtGui.QColor("#fff2ac"))
            painter.drawLine(marker + QtCore.QPointF(-4, 0), marker + QtCore.QPointF(4, 0))
            painter.drawLine(marker + QtCore.QPointF(0, -4), marker + QtCore.QPointF(0, 4))
        species = self.pet.species
        trail_effect = {"penguin": "ice", "pig": "straw", "owl": "leaf", "octopus": "bubble"}[species]
        for i, (x, y, started) in enumerate(self.trail[::3]):
            age = (now - started) / .65
            q = self.point(art, x, y)
            color = QtGui.QColor(COLORS[trail_effect])
            color.setAlpha(int(max(0, 1 - age) * 180))
            painter.setPen(QtGui.QPen(color, 2))
            painter.setBrush(QtCore.Qt.NoBrush)
            if species == "octopus":
                painter.drawEllipse(q - QtCore.QPointF(0, 9 + age * 26), 3 + age * 5, 3 + age * 5)
            elif species == "penguin":
                painter.drawLine(q - QtCore.QPointF(9, 2), q + QtCore.QPointF(9, 1))
            else:
                painter.drawEllipse(q - QtCore.QPointF(0, 12 + (i % 3) * 5), 4, 2.5)
        if self.arrived is not None and self.arrived.effect and self.timer.isActive():
            self.paint_arrival(painter, self.point(art, *self.position), self.arrived.effect, elapsed)
        for x, y, effect, started in self.bursts:
            self.paint_arrival(painter, self.point(art, x, y), effect, now - started)
        pose = self.travel_pose if self.destination else self.reaction[0] if self.reaction else self.arrived.pose if self.arrived else "idle"
        if self.guest and not self.destination and 1.15 < now - self.guest[1] < 3.55:
            pose = "fly" if species == "owl" else "surf" if species == "octopus" else "happy"
        sprite = self.sprite(pose, self.direction < 0, elapsed if self.timer.isActive() else 0)
        foot = self.point(art, *self.position)
        if self.guest and not self.destination and self.guest[0].species == "pig" and species in ("penguin", "owl"):
            beat = (now - self.guest[1] - 1.05) / .8
            if 0 < beat < 1:
                foot -= QtCore.QPointF(0, math.sin(math.pi * beat) * art.height() * .09)
        size = max(1, int(min(min(235, art.height() * .49) * self.scale,
                              (foot.y() - art.top()) * .94)))
        sprite = sprite.scaled(size, size, QtCore.Qt.KeepAspectRatio, QtCore.Qt.FastTransformation)
        self.sprite_bounds = QtCore.QRectF(foot.x() - sprite.width() / 2, foot.y() - sprite.height(),
                                         sprite.width(), sprite.height())
        painter.setPen(QtCore.Qt.NoPen)
        painter.setBrush(QtGui.QColor(40, 28, 64, 85))
        painter.drawEllipse(foot, sprite.width() * .38, 6)
        painter.save()
        painter.translate(foot)
        if pose == "curl":
            painter.translate(0, -sprite.height() * .5)
            painter.rotate(elapsed * 620 * self.direction)
            painter.drawPixmap(-sprite.width() // 2, -sprite.height() // 2, sprite)
        else:
            painter.drawPixmap(-sprite.width() // 2, -sprite.height(), sprite)
        painter.restore()
        self.paint_guest(painter, art, now)
        painter.restore()

    def pick_prop(self, art, point):
        for index, (_, x, y, _) in enumerate(PROPS[self.pet.species]):
            q = self.point(art, x, y)
            if math.hypot(q.x() - point.x(), q.y() - point.y()) <= 11:
                return index
        return None

    def paint_guest(self, painter, art, now):
        if not self.guest:
            return
        pet, started = self.guest
        elapsed = now - started
        side = -1 if self.position[0] > .32 else 1
        meeting = min(.86, max(.14, self.position[0] + side * .18))
        edge = -.07 if side < 0 else 1.07
        moving = elapsed < 1.25 or elapsed > 3.6
        journey = min(1, elapsed / 1.25) if elapsed < 1.25 else max(0, 1 - (elapsed - 3.6) / 1.4)
        x = edge + (meeting - edge) * journey
        y = min(.92, max(.64, self.position[1] + .02))
        if pet.species == "owl":
            y -= .16 * math.sin(math.pi * journey)
        foot = self.point(art, x, y)
        pose = TRAVEL_POSE[pet.species] if moving else "wave" if pet.species == "owl" else "happy"
        sprite = self.sprite(pose, (side > 0) == (elapsed < 3.6), elapsed, pet)
        size = max(1, int(min(135, art.height() * .29)))
        sprite = sprite.scaled(size, size, QtCore.Qt.KeepAspectRatio, QtCore.Qt.FastTransformation)
        painter.save()
        painter.translate(foot)
        if pose == "curl":
            painter.translate(0, -sprite.height() / 2)
            painter.rotate(elapsed * 580 * -side)
            painter.drawPixmap(-sprite.width() // 2, -sprite.height() // 2, sprite)
        else:
            painter.drawPixmap(-sprite.width() // 2, -sprite.height(), sprite)
        painter.restore()
        if 1.2 < elapsed < 3.58:
            effect = {"owl": "leaf", "penguin": "ice", "octopus": "bubble", "pig": "straw"}[pet.species]
            self.paint_arrival(painter, foot, effect, elapsed - 1.2)
            if pet.species == "owl" and elapsed < 2.3:
                progress = (elapsed - 1.2) / 1.1
                receiver = self.point(art, *self.position)
                leaf = foot * (1 - progress) + receiver * progress
                leaf -= QtCore.QPointF(0, 30 * math.sin(progress * math.pi))
                painter.setPen(QtCore.Qt.NoPen)
                painter.setBrush(QtGui.QColor("#c5e87e"))
                painter.drawEllipse(leaf, 5, 2.8)

    @staticmethod
    def paint_arrival(painter, point, effect, elapsed):
        if effect == "glow":
            light = QtGui.QRadialGradient(point, 46 + 8 * math.sin(elapsed * 4))
            light.setColorAt(0, QtGui.QColor(255, 215, 108, int(120 * max(0, 1 - elapsed / 2.6))))
            light.setColorAt(1, QtGui.QColor(255, 215, 108, 0))
            painter.setPen(QtCore.Qt.NoPen)
            painter.setBrush(QtGui.QBrush(light))
            painter.drawEllipse(point, 56, 56)
        if effect == "pearl" and elapsed < 2.4:
            pearl = point + QtCore.QPointF(19, -24 - math.sin(elapsed * 3) * 8)
            painter.setPen(QtGui.QPen(QtGui.QColor("#f3bcdb"), 2))
            painter.setBrush(QtGui.QColor("#fff5d9"))
            painter.drawEllipse(pearl, 7, 7)
            painter.setPen(QtGui.QColor("#fffef5"))
            painter.drawPoint(pearl + QtCore.QPointF(-2, -3))
        if effect in ("ice", "ripple", "mud", "bubble"):
            for offset in (0, .34):
                phase = (elapsed - offset) / 1.2
                if 0 <= phase < 1:
                    color = QtGui.QColor(COLORS[effect])
                    color.setAlpha(round(190 * (1 - phase)))
                    painter.setBrush(QtCore.Qt.NoBrush)
                    painter.setPen(QtGui.QPen(color, 2))
                    painter.drawEllipse(point, 12 + 78 * phase, 4 + 17 * phase)
        for i in range(14):
            phase = elapsed / (1.6 + i % 4 * .22)
            if not 0 <= phase < 1:
                continue
            angle = i * 2.399
            color = QtGui.QColor(COLORS[effect])
            color.setAlpha(round(225 * (1 - phase)))
            q = point + QtCore.QPointF(math.cos(angle) * (15 + 68 * phase),
                                       -math.sin(math.pi * phase) * (25 + i % 5 * 10) + math.sin(angle) * 12)
            painter.setPen(QtGui.QPen(color, 2))
            if effect in ("straw", "leaf"):
                painter.drawLine(q, q + QtCore.QPointF(5, -3))
            elif effect in ("glow", "ice", "pearl"):
                painter.drawLine(q + QtCore.QPointF(-3, 0), q + QtCore.QPointF(3, 0))
                painter.drawLine(q + QtCore.QPointF(0, -3), q + QtCore.QPointF(0, 3))
            else:
                if effect == "bubble":
                    q -= QtCore.QPointF(0, 36 * phase)
                painter.setBrush(QtCore.Qt.NoBrush if effect == "bubble" else color)
                painter.drawEllipse(q, 3, 3)
