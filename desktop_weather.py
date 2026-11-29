"""Các cảnh thời tiết và vật thể bám theo bề mặt trên desktop."""
from dataclasses import dataclass, field
import math
import random
import time
import traceback

from PyQt5 import QtCore, QtGui, QtWidgets

from config import Seg, clamp
import winutil


WEATHER = {"rain": "Mưa", "snow": "Tuyết", "wind": "Gió", "sun": "Nắng"}


@dataclass
class Deposit:
    key: object
    offset: float
    kind: str
    level: float
    life: float = 40.0
    fish: float = 0.0
    next_fish: float = 0.0
    marks: list = field(default_factory=list)
    missing: float = 0.0


@dataclass
class Particle:
    x: float
    y: float
    vx: float
    vy: float
    kind: str
    life: float = 8.0


class WeatherOverlay(QtWidgets.QWidget):
    def __init__(self, scene):
        qt = QtCore.Qt
        super().__init__(None, qt.Tool | qt.FramelessWindowHint | qt.WindowStaysOnTopHint
                         | qt.WindowTransparentForInput | qt.WindowDoesNotAcceptFocus)
        self.setAttribute(qt.WA_TranslucentBackground)
        self.setAttribute(qt.WA_ShowWithoutActivating)
        self.scene = scene

    def paintEvent(self, event):
        painter = QtGui.QPainter(self)
        clip = event.rect()
        if not clip.isEmpty() and clip != self.rect():
            painter.setClipRect(clip)
        painter.translate(-self.x(), -self.y())
        self.scene.paint(painter, self.geometry())
        painter.end()


class DesktopWeather(QtCore.QObject):
    def __init__(self, hub):
        super().__init__(hub)
        self.hub = hub
        self.kind = None
        self.remaining = 0.0
        self.age = 0.0
        self.particles = []
        self.deposits = []
        self.sparks = []
        self.reactions = {}
        self.snow_builders = {}
        self.overlays = {}
        self.surfaces = []
        self.by_key = {}
        self.last = 0.0
        self.next_spawn = 0.0
        self.next_seed = 0.0
        self.wind_error = None
        self.gust = 0.0
        self.leaf = None
        self.leaf_point = None
        self.next_leaf = 0.0
        self.sunrise_at = None
        self.automatic = False
        self._deposit_cache = {}
        self._sun_glow_cache = {}
        self._last_hub_segs = None
        self._last_hub_icons = None
        self._next_surf_age = 0.0
        self._last_visual_state = None
        self._sun_tick = 0
        self.timer = QtCore.QTimer(self, interval=50, timeout=self._advance)

    def _advance(self):
        try:
            self.tick()
        except Exception:
            if self.kind != "wind":
                raise
            self._stop_failed_wind()

    def _stop_failed_wind(self):
        self.wind_error = traceback.format_exc()
        self.stop()

    def start_auto(self):
        self._start_random(self.kind)

    def _start_random(self, previous):
        self.start(random.choice([kind for kind in WEATHER if kind != previous]), automatic=True)

    def start(self, kind, *, automatic=False):
        self.automatic = automatic
        if kind != self.kind:
            self.particles.clear()
            self.sparks.clear()
        self.kind = kind
        self.wind_error = None
        self.sunrise_at = None
        if kind != "wind":
            self.leaf = self.leaf_point = None
        self.remaining = 30.0
        self.next_spawn = self.next_seed = self.age
        self._sun_tick = 0
        self._last_visual_state = None
        self.reactions.clear()
        self.snow_builders.clear()
        self.last = time.monotonic()
        self._surfaces()
        self._screens()
        self.timer.start()
        self._advance()

    def stop(self):
        self.automatic = False
        self.kind = self.leaf = None
        self.sunrise_at = None
        self.remaining = 0.0
        self.timer.stop()
        self.particles.clear()
        self.deposits.clear()
        self.sparks.clear()
        self.reactions.clear()
        self.snow_builders.clear()
        self._deposit_cache.clear()
        self._sun_glow_cache.clear()
        self._last_hub_segs = None
        self._last_hub_icons = None
        self._next_surf_age = 0.0
        self._last_visual_state = None
        for overlay in self.overlays.values():
            overlay.close()
            overlay.deleteLater()
        self.overlays.clear()

    def status(self):
        if self.kind:
            mode = "Tự động · " if self.automatic else ""
            return f"{mode}{WEATHER[self.kind]} · {math.ceil(self.remaining)} giây"
        if self.sunrise_at is not None:
            return "Mưa đã tạnh · sắp đổi thời tiết" if self.automatic else "Mưa đã tạnh · còn vũng nước"
        if self.wind_error and not self.timer.isActive():
            return "Gió đã dừng do lỗi hiệu ứng"
        return "Hiệu ứng trên desktop đang tan dần" if self.timer.isActive() else "Đang tắt"

    def _screens(self):
        screens = dict(enumerate(QtWidgets.QApplication.screens()))
        for index in list(self.overlays.keys() - screens.keys()):
            overlay = self.overlays.pop(index)
            overlay.close()
            overlay.deleteLater()
        for index, screen in screens.items():
            if index not in self.overlays:
                self.overlays[index] = WeatherOverlay(self)
            overlay = self.overlays[index]
            rect = screen.geometry()
            if overlay.geometry() != rect:
                overlay.setGeometry(rect)
            if not overlay.isVisible():
                overlay.show()
                for pet in self.pets():
                    pet.raise_()

    def pets(self):
        friends = self.hub.friends
        return [p for p in (friends.active() if friends else (self.hub,)) if p.isVisible() and not p.auto_hidden]

    def _surfaces(self):
        self.surfaces = [s for s in self.hub.segs if not self._is_icon(s.key)]
        if self.hub.icons:
            windows = winutil.visible_windows()
            for icon in self.hub.icons:
                x = (icon["ix0"] + icon["ix1"]) / 2
                y = icon["iy0"]
                if not any(left <= x < right and top <= y < bottom for _, left, top, right, bottom in windows):
                    self.surfaces.append(Seg(y, icon["ix0"], icon["ix1"], ("i", icon["name"]), x))
        self.by_key = {}
        for seg in self.surfaces:
            self.by_key.setdefault(seg.key, []).append(seg)

    @staticmethod
    def _is_icon(key):
        return isinstance(key, tuple) and key[0] == "i"

    def _locate(self, patch):
        for seg in self.by_key.get(patch.key, ()):
            x = seg.left + patch.offset
            if seg.x0 <= x <= seg.x1:
                return seg, x
        return None, None

    def _deposit(self, kind, seg, x, amount):
        width = seg.x1 - seg.x0
        icon = self._is_icon(seg.key)
        if width < (16 if icon else 48):
            return None
        margin = width / 2 if icon else 24
        offset = clamp(x, seg.x0 + margin, seg.x1 - margin) - seg.left
        for patch in self.deposits:
            if patch.kind == kind and patch.key == seg.key and abs(patch.offset - offset) < 65:
                patch.level = min(1.0, patch.level + amount)
                patch.life = 40.0
                return patch
        if len(self.deposits) >= 64:
            return None
        patch = Deposit(seg.key, offset, kind, min(1.0, amount), next_fish=self.age + 4)
        self.deposits.append(patch)
        return patch

    def _drain_shortcut(self, patch, seg, x):
        if (patch.kind != "water" or patch.level < 0.8 or not self._is_icon(patch.key)
                or self.kind != "rain" or len(self.particles) >= 300):
            return
        patch.level -= 0.31
        edge = seg.x1 - 3 if int(x) % 2 else seg.x0 + 3
        self.particles.append(Particle(edge, seg.y + 8, 9, 235, "runoff", 5.0))

    def _spawn(self, quiet):
        for overlay in self.overlays.values():
            rect = overlay.geometry()
            if self.kind == "wind":
                y = random.uniform(rect.top() + 12, rect.bottom() - 12)
                x = random.uniform(rect.left(), rect.left() + rect.width() * .55)
                if not quiet or random.random() < .38:
                    self.particles.append(Particle(x, y, 190 + self.gust * 1.4, 12, "gust", 1.0))
                if not quiet:
                    self.particles.append(Particle(x, y + 10, 150 + self.gust * 1.2,
                                                   random.uniform(12, 38), "leaf", 5.0))
            else:
                speed = 440 if self.kind == "rain" else 65
                count = 2 if quiet else (7 if self.kind == "rain" else 4)
                for _ in range(count):
                    self.particles.append(Particle(random.uniform(rect.left(), rect.right()), rect.top() - 8,
                                                   self.gust, speed * random.uniform(0.8, 1.25), self.kind, 22.0))

    def _move_particles(self, dt):
        kept = []
        for part in self.particles:
            prev_y = part.y
            part.life -= dt
            if part.life <= 0:
                continue
            part.x += part.vx * dt
            part.y += part.vy * dt
            if part.kind in ("leaf", "gust"):
                part.y += math.sin(self.age * 6 + part.x / 55) * 34 * dt
                if part.kind == "leaf":
                    for ledge in self.surfaces:
                        if not isinstance(ledge.key, int) or not ledge.x0 - 55 <= part.x <= ledge.x1 + 18:
                            continue
                        gap = part.y - ledge.y
                        if -72 < gap < 42:
                            part.vy -= 210 * dt * (1 - abs(gap) / 73)
                            break
                    part.vy = clamp(part.vy + 22 * dt, -72, 51)
                kept.append(part)
                continue
            landing = min((seg for seg in self.surfaces if prev_y <= seg.y <= part.y
                           and seg.x0 <= part.x <= seg.x1), key=lambda seg: seg.y, default=None)
            if landing is None:
                kept.append(part)
            elif part.kind in ("rain", "runoff"):
                self._deposit("water", landing, part.x, 0.14 if part.kind == "runoff" else 0.028)
                if len(self.sparks) < 40:
                    self.sparks.append((part.x, landing.y, self.age))
            elif part.kind == "snow":
                self._deposit("snow", landing, part.x, 0.06)
        self.particles = kept
        self.sparks = [spark for spark in self.sparks if self.age - spark[2] < 0.35]

    def _seed_near_pets(self, pets):
        for pet in pets:
            seg = pet._seg_here()
            if seg is None or seg.key not in self.by_key:
                continue
            if any(other.y < seg.y - 10 and other.x0 <= pet.px <= other.x1 for other in self.surfaces):
                continue
            self._deposit("water" if self.kind == "rain" else "snow", seg, pet.px + 36 * pet.face, 0.28)
        icons = [seg for seg in self.surfaces if self._is_icon(seg.key)]
        for seg in random.sample(icons, min(4, len(icons))):
            self._deposit("water" if self.kind == "rain" else "snow", seg, seg.left, 0.22)

    def _update_deposits(self, dt):
        for patch in self.deposits[:]:
            seg, x = self._locate(patch)
            melt = self.kind in ("sun", "rain") and patch.kind != "water"
            freeze = self.kind == "snow" and patch.kind == "water"
            drying = self.kind == "wind" and patch.kind == "water"
            patch.life -= dt * (3.5 if melt or freeze else 2.1 if drying or self.kind == "sun" else 1)
            patch.missing = patch.missing + dt if seg is None else 0.0
            if (seg is None and (patch.kind not in ("snow", "ice") or patch.missing > 1.4)) or patch.life <= 0:
                self.deposits.remove(patch)
                if seg is not None and (melt or freeze):
                    converted = self._deposit("ice" if freeze else "water", seg, x, max(0.2, patch.level * 0.6))
                    if converted is not None and self.kind == "sun":
                        converted.life = 12.0
                continue
            if seg is None:
                continue
            if melt or drying or self.kind == "sun":
                patch.level = max(0.14, patch.level - dt * 0.035)
            self._drain_shortcut(patch, seg, x)
            if (patch.kind == "water" and not self._is_icon(patch.key) and patch.level > 0.35
                    and self.kind not in ("sun", "snow") and self.age >= patch.next_fish):
                patch.fish = self.age
                patch.next_fish = self.age + random.uniform(5.5, 9.5)
            patch.marks = [mark for mark in patch.marks if self.age - mark[1] <= 4.5]

    def _mark_snow(self, pets):
        for pet in pets:
            if pet.state not in ("roll", "slide") or pet.on is None:
                continue
            patch, center = self._nearby(pet, pet._seg_here(), "snow")
            if patch is None or abs(pet.px - center) > 16 + 46 * patch.level:
                continue
            offset = pet.px - center
            if not patch.marks or abs(offset - patch.marks[-1][0]) >= 7:
                patch.marks.append((offset, self.age, pet.state))

    def _wind_leaf(self, pets):
        if self.leaf is not None:
            seg, x = self._locate(self.leaf)
            old_x, old_y = self.leaf_point or (x if x is not None else self.hub.px, seg.y if seg else self.hub.y)
            shifted = seg is None or math.hypot(x - old_x, seg.y - old_y) > 26
            owl = next((p for p in pets if p.can_fly and seg is not None and p.on == seg.key
                        and abs(p.px - x) <= 22 * p.u), None)
            if shifted or owl is not None:
                self.particles.append(Particle(old_x, old_y - 5, 125 + self.gust, -22, "leaf", 6.0))
                if owl is not None and self._available(owl):
                    owl.emit("leaf", 3)
                self.leaf = self.leaf_point = None
                self.next_leaf = self.age + 4
        elif self.age >= self.next_leaf:
            ledges = [s for s in self.surfaces if self._is_icon(s.key) or (isinstance(s.key, int) and s.x1 - s.x0 > 95)]
            if ledges:
                pet = next((p for p in pets if p.can_fly), self.hub)
                seg = min(ledges, key=lambda s: abs(pet.px - clamp(pet.px, s.x0, s.x1)) + abs(pet.y - s.y))
                x = seg.left if self._is_icon(seg.key) else seg.x1 - 32
                self.leaf = Deposit(seg.key, x - seg.left, "leaf", 1.0)
                self.leaf_point = (x, seg.y)
            else:
                self.next_leaf = self.age + 2

    def _shelter(self, pet, floor):
        shelters = [(clamp(pet.px, max(floor.x0, seg.x0) + 18, min(floor.x1, seg.x1) - 18), seg)
                    for seg in self.surfaces if 35 < floor.y - seg.y < 480
                    and min(floor.x1, seg.x1) - max(floor.x0, seg.x0) > 65]
        return min(shelters, key=lambda item: abs(pet.px - item[0]), default=(None, None))[0]

    def _nearby(self, pet, floor, kind, max_distance=235):
        spots = [(patch, x) for patch in self.deposits if patch.kind == kind
                 for seg, x in (self._locate(patch),) if seg == floor
                 and abs(pet.px - x) < max_distance * pet.u]
        return min(spots, key=lambda item: abs(pet.px - item[1]), default=(None, None))

    def _available(self, pet):
        return (pet.on is not None and pet.state in ("idle", "walk", "sit", "look", "wave", "happy")
                and not (pet.focus_quiet or pet.social or pet.dragging or pet.errand or pet.seek or pet.goto
                         or self.hub.owner_play.busy(pet) or pet.foods or pet.ball or pet.hang_on or pet.ride_on))

    def build_snowman(self):
        """Nặn trên chỗ tuyết dày nhất còn lộ ra ngoài."""
        patch = max((p for p in self.deposits if self._snowman_site(p)), key=lambda p: p.level, default=None)
        if patch is None:
            return False
        return self._make_snowman(patch)

    def can_build(self):
        return any(self._snowman_site(p) for p in self.deposits)

    def _snowman_site(self, patch):
        return (patch.kind == "snow" and patch.level >= 0.3 and not self._is_icon(patch.key)
                and self._locate(patch)[0] is not None)

    def _make_snowman(self, patch):
        seg, x = self._locate(patch)
        if seg is not None:
            man = self._deposit("snowman", seg, x, 1.0)
            if man is not None:
                patch.level *= 0.45
                return True
        return False

    def _visit_shortcut(self, pet, floor):
        deposits = {patch.key: patch for patch in self.deposits if self._is_icon(patch.key) and patch.level >= 0.16}
        patch = deposits.get(pet.on)
        if patch is not None:
            seg, x = self._locate(patch)
            if seg is not None and abs(pet.px - x) <= 36 * pet.u:
                self.deposits.remove(patch)
                pet._set({"owl": "wave", "penguin": "peck", "pig": "stretch", "octopus": "wave"}[pet.species], 1.1)
                pet.emit("flake" if patch.kind == "snow" else "drop", 3)
                return True
        targets = [seg for seg in pet.segs if seg.key in deposits and seg.key != pet.on and seg.key in self.by_key
                   and abs(pet.px - seg.left) < 220 * pet.u and abs(pet.y - seg.y) < 160 * pet.u]
        if not targets:
            return False
        if not pet.can_fly and not pet.sp.get("swim"):
            reachable = pet._reachable(floor)
            targets = [seg for seg in targets if seg in reachable]
            if not targets:
                return False
        seg = min(targets, key=lambda s: abs(s.left - pet.px) + abs(s.y - pet.y))
        if pet.can_fly:
            pet.start_fly(dict(x=seg.left, key=seg.key, left=seg.left, y=None, tol=12,
                               until=time.time() + 6, finished=False, done=False))
        elif pet.sp.get("swim"):
            return pet.dive_to(seg.left, target=seg, quiet=True) is not None
        else:
            pet._jump_to(seg)
        return True

    def _react(self, pet, floor, friends):
        species = pet.species
        if self.kind != "wind" and self._visit_shortcut(pet, floor):
            return
        if self.kind == "rain":
            cover = self._shelter(pet, floor)
            if species == "pig" and cover is not None and 25 < abs(cover - pet.px) < 420:
                pet.start_goto(cover, run=True, timeout=5)
                return
            if cover is None or abs(cover - pet.px) > 25:
                pet.get_wet()
            patch, x = self._nearby(pet, floor, "water", floor.x1 - floor.x0)
            if patch is not None and species == "octopus":
                pet.start_surf((x, clamp(x + 48 * pet.face, floor.x0 + 12, floor.x1 - 12)))
            elif patch is not None and species == "penguin":
                goal = dict(x=x, tol=12 * pet.u, until=time.time() + 8, finished=False, done=False)
                duration = clamp(abs(x - pet.px) / (250 * pet.u) + 0.55, 0.9, 4.2)
                pet.start_slide(direction=1 if x > pet.px else -1, dur=duration, goto=goal, quiet=True)
            elif species == "owl":
                pet._set("wave", 2.1)
                for friend in friends:
                    if friend is not pet and friend.on == pet.on and abs(friend.px - pet.px) < 95 * pet.u:
                        friend.wet_until = 0.0
            else:
                pet._set("stretch", 1.3)
        elif self.kind == "snow":
            patch, x = self._nearby(pet, floor, "snow")
            if patch is not None and species == "pig" and patch.level >= 0.3:
                if abs(pet.px - x) < 16 * pet.u:
                    self._make_snowman(patch)
                    pet._set("happy", 1.4)
                else:
                    goal = dict(x=x, tol=12 * pet.u, run=False, until=time.time() + 5, finished=False, done=False)
                    pet.roll(dur=4.8, direction=1 if x > pet.px else -1, goto=goal, quiet=True)
                    self.snow_builders[pet] = (patch, goal)
            elif species == "penguin":
                direction = (1 if x > pet.px else -1) if x is not None else pet._runway_direction()
                if direction is not None:
                    pet.start_slide(direction=direction, dur=1.25, quiet=True)
            else:
                pet._set("wave" if species == "owl" else "happy", 1.5)
                pet.emit("flake", 2)
        elif self.kind == "wind":
            if species == "owl" and self.leaf is not None:
                seg, x = self._locate(self.leaf)
                if (seg is not None and any(s.key == seg.key for s in pet.segs)
                        and abs(pet.px - x) < 560 * pet.u):
                    pet.start_fly(dict(x=x, key=seg.key, left=seg.left, y=None, tol=14,
                                       until=time.time() + 6, finished=False, done=False))
                    return
            pet._set("look" if species == "penguin" else "stretch", 1.5)
        else:
            pet.wet_until = 0.0
            pet._set("sit", 2.8)
            pet.emit("star", 1)

    def _react_after_rain(self, pet, floor):
        """Let pets play at existing puddles while the post-rain sun is pending."""
        patch, x = self._nearby(pet, floor, "water")
        if patch is None:
            return
        species = pet.species
        if species == "octopus":
            pet.start_surf((x, clamp(x + 48 * pet.face, floor.x0 + 12, floor.x1 - 12)))
        elif species == "penguin":
            goal = dict(x=x, tol=12 * pet.u, until=time.time() + 8, finished=False, done=False)
            duration = clamp(abs(x - pet.px) / (250 * pet.u) + 0.55, 0.9, 4.2)
            pet.start_slide(direction=1 if x > pet.px else -1, dur=duration, goto=goal, quiet=True)
        elif species == "pig" and abs(x - pet.px) > 24 * pet.u:
            goal = dict(x=x, tol=14 * pet.u, until=time.time() + 8, finished=False, done=False)
            pet.roll(dur=4.2, direction=1 if x > pet.px else -1, goto=goal, quiet=True)
        else:
            pet._set("wave" if species == "owl" else "happy", 1.2)
            pet.emit("drop", 2)

    def _needs_redraw(self):
        if self.particles or self.sparks:
            return True
        if self.kind == "sun":
            self._sun_tick += 1
            return self._sun_tick % 2 == 1
        if self.kind in ("rain", "snow", "wind"):
            return True
        # Không có thời tiết đang rơi: chỉ vẽ lại khi vũng nước/tuyết thay đổi, mờ dần, cá nhảy, hoặc dấu tuyết
        dep_state = []
        for patch in self.deposits:
            seg, x = self._locate(patch)
            fading = patch.life <= 5.2
            fish_active = bool(patch.fish and self.kind != "snow" and 0 <= self.age - patch.fish < 1.65)
            if fading or fish_active or patch.marks:
                return True
            dep_state.append((patch.kind, round(patch.level * 20), int(x) if x is not None else None,
                              int(seg.y) if seg is not None else None))
        leaf_state = None
        if self.leaf is not None:
            seg, x = self._locate(self.leaf)
            leaf_state = (int(x) if x is not None else None, int(seg.y) if seg is not None else None)
        state = (self.kind, tuple(dep_state), leaf_state)
        if state != self._last_visual_state:
            self._last_visual_state = state
            return True
        return False

    def tick(self):
        now = time.monotonic()
        dt = clamp(now - self.last, 0.0, 0.12)
        self.last = now
        self.age += dt
        self.remaining = max(0.0, self.remaining - dt)
        if not self.remaining:
            if self.kind == "rain":
                self.sunrise_at = self.age + 10
            elif self.kind and self.automatic:
                self._start_random(self.kind)
                return
            self.kind = self.leaf = None
        if self.sunrise_at is not None and self.age >= self.sunrise_at:
            self.sunrise_at = None
            if self.automatic:
                self._start_random("rain")
                return
        self.gust = 48 + 38 * math.sin(self.age * 1.1)
        if (self.hub.segs is not self._last_hub_segs or self.hub.icons is not self._last_hub_icons
                or self.age >= self._next_surf_age):
            self._last_hub_segs = self.hub.segs
            self._last_hub_icons = self.hub.icons
            self._next_surf_age = self.age + 0.25
            self._surfaces()
        pets = self.pets()
        if self.kind and self.age >= self.next_seed:
            self._screens()
            self.next_seed = self.age + 1.4
            if self.kind in ("rain", "snow"):
                self._seed_near_pets(pets)
        if self.kind in ("rain", "snow", "wind") and self.age >= self.next_spawn:
            self._spawn(self.hub.focus_quiet)
            self.next_spawn = self.age + {"rain": 0.11, "snow": 0.3, "wind": 0.42}[self.kind]
        self._move_particles(dt)
        self._update_deposits(dt)
        self._mark_snow(pets)
        if self.kind == "wind":
            self._wind_leaf(pets)
        for pet, (patch, goal) in list(self.snow_builders.items()):
            if goal["finished"] or pet.goto is not goal:
                self.snow_builders.pop(pet)
                if goal["done"] and patch in self.deposits:
                    self._make_snowman(patch)
                    if self._available(pet):
                        pet._set("happy", 1.4)
        if (self.kind or self.sunrise_at is not None) and not self.hub.focus_quiet:
            for pet in pets:
                if self.age >= self.reactions.get(pet, 0) and self._available(pet):
                    floor = pet._seg_here()
                    if floor is not None:
                        self.reactions[pet] = self.age + random.uniform(4.0, 6.2)
                        if self.kind:
                            self._react(pet, floor, pets)
                        else:
                            self._react_after_rain(pet, floor)
        if self._needs_redraw():
            for overlay in self.overlays.values():
                overlay.update()
        if not (self.kind or self.particles or self.deposits or self.sparks or self.sunrise_at is not None):
            self.stop()

    def paint(self, painter, rect):
        painter.setRenderHint(QtGui.QPainter.Antialiasing, False)
        fill = painter.fillRect
        if self.kind == "sun":
            self._sunbeam(painter, rect, self.age)
        for part in self.particles:
            if not rect.adjusted(-20, -30, 20, 20).contains(int(part.x), int(part.y)):
                continue
            x, y = int(part.x), int(part.y)
            if part.kind in ("rain", "runoff"):
                painter.setPen(QtGui.QColor(124, 192, 246, 150))
                if part.kind == "runoff":
                    painter.setBrush(QtGui.QColor(163, 222, 246, 190))
                    painter.drawEllipse(x - 1, y - 5, 3, 7)
                else:
                    painter.drawLine(x, y, x - 2, y - 11)
            elif part.kind == "snow":
                fill(x - 1, y - 2, 2, 5, QtGui.QColor(227, 244, 255, 205))
                fill(x - 3, y, 6, 1, QtGui.QColor(227, 244, 255, 205))
            elif part.kind == "gust":
                opacity = int(145 * min(part.life * 3, (1 - part.life) * 5, 1))
                painter.setPen(QtGui.QColor(209, 232, 245, max(0, opacity)))
                painter.drawLine(x - 35, y + 2, x + 14, y)
            else:
                self._leaf_sprite(painter, x, y, math.sin(self.age * 7 + x / 28))
        for patch in self.deposits:
            seg, x = self._locate(patch)
            if seg is None or not rect.adjusted(-130, -4, 130, 8).contains(int(x), int(seg.y)):
                continue
            self._draw_deposit(painter, patch, seg, int(x), int(seg.y))
        if self.leaf is not None:
            seg, x = self._locate(self.leaf)
            if seg is not None:
                self._leaf_sprite(painter, int(x), int(seg.y) - 3, 0)
        for x, y, started in self.sparks:
            t = self.age - started
            fill(int(x - t * 22), int(y - 24 * t * (1 - t)), 2, 2, QtGui.QColor(168, 224, 255, 170))

    def _deposit_pixmap(self, kind, icon, radius, level_q, parity):
        key = (kind, icon, radius, level_q, parity if (icon and kind == "water") else 0)
        cached = self._deposit_cache.get(key)
        if cached is not None:
            return cached
        level = level_q / 20.0
        if kind == "snowman":
            ox, oy, w, h = -22, -52, 44, 56
        elif icon and kind == "water":
            ox, oy, w, h = -radius - 6, -20, 2 * radius + 12, 40
        elif kind == "ice":
            ox, oy, w, h = -radius - 6, -16, 2 * radius + 12, 28
        elif kind == "snow":
            ox, oy, w, h = -radius - 4, -16, 2 * radius + 8, 22
        else:
            ox, oy, w, h = -radius - 4, -16, 2 * radius + 8, 20
        pm = QtGui.QPixmap(max(1, w), max(1, h))
        pm.fill(QtCore.Qt.transparent)
        dp = QtGui.QPainter(pm)
        dp.translate(-ox, -oy)
        if icon and kind == "water":
            self._water(dp, 0, 3, radius, 4 + 9 * level, 1)
            direction = 1 if parity else -1
            if level > 0.25:
                edge = direction * max(0, radius - 2)
                length = 2 + 8 * level
                dp.setPen(QtGui.QPen(QtGui.QColor(148, 214, 240, 160), 1.2))
                dp.drawLine(QtCore.QPointF(edge, 2), QtCore.QPointF(edge, length))
                dp.setPen(QtCore.Qt.NoPen)
                dp.setBrush(QtGui.QColor(183, 229, 249, 180))
                dp.drawEllipse(QtCore.QPointF(edge, length), 1.4, 2.0)
        elif kind == "ice":
            self._frost(dp, 0, 0, radius, level, False)
        elif kind == "water":
            self._water(dp, 0, 0, radius, 2.5 + 8 * level, 1)
        elif kind == "snow" and icon:
            dp.setRenderHint(QtGui.QPainter.Antialiasing, True)
            dp.setPen(QtCore.Qt.NoPen)
            depth = 3 + 9 * level
            dp.setBrush(QtGui.QColor("#9ebfd7"))
            dp.drawEllipse(QtCore.QRectF(-radius, -depth * .45, radius * 2, depth * .65 + 3))
            for offset, scale in ((-.59, .58), (.45, .69), (-.16, 1)):
                half = radius * .4
                height = depth * scale
                dp.setBrush(QtGui.QColor("#eef8ff"))
                dp.drawEllipse(QtCore.QRectF(radius * offset - half, -height, half * 2, height + 1))
                dp.setBrush(QtGui.QColor("#ffffff"))
                dp.drawEllipse(QtCore.QRectF(radius * offset - half * .75, -height, half * 1.5, height * .55))
        elif kind == "snow":
            width = radius * 2
            dp.fillRect(-radius, -4, width, 4, QtGui.QColor("#a7c9e2"))
            dp.fillRect(-radius + 3, -7, width - 6, 4, QtGui.QColor("#ebf7ff"))
            for offset in range(-radius + 3, radius - 4, 5):
                dp.fillRect(offset, -8 - (offset * offset % 3), 5, 3, QtGui.QColor("#f8fcff"))
        elif kind == "snowman":
            self._snowman(dp, 0, 0, level)
        dp.end()
        if len(self._deposit_cache) >= 160:
            self._deposit_cache.clear()
        entry = (ox, oy, pm)
        self._deposit_cache[key] = entry
        return entry

    def _draw_deposit(self, p, patch, seg, x, y):
        icon = self._is_icon(patch.key)
        capacity = min(x - seg.x0, seg.x1 - x)
        spread = (0.9 * capacity if icon else 62) * math.sqrt(patch.level)
        radius = max(0, int(min(capacity, 2 + spread)))
        if not ((icon and patch.kind == "water") or patch.kind in ("ice", "snowman")
                or (patch.kind == "water" and radius > 6) or (patch.kind == "snow" and radius >= 4)):
            return
        p.save()
        p.setOpacity(clamp(patch.life / 5, 0, 1))
        level_q = max(1, round(patch.level * 20))
        ox, oy, pm = self._deposit_pixmap(patch.kind, icon, radius, level_q, x % 2)
        p.drawPixmap(x + ox, y + oy, pm)
        if patch.kind == "water" and not icon and radius > 6:
            t = self.age - patch.fish
            if patch.fish and self.kind != "snow" and 0 <= t < 1.6:
                reach = min(radius * 0.62, 30)
                for center, elapsed in ((x - reach, t), (x + reach, t - 1)):
                    if 0 <= elapsed < 0.6:
                        ripple = 2 + elapsed * 23
                        p.setBrush(QtCore.Qt.NoBrush)
                        p.setPen(QtGui.QColor(204, 239, 250, int(200 * (1 - elapsed / 0.6))))
                        p.drawEllipse(QtCore.QPointF(center, y - 2), ripple, ripple * 0.25)
                if t < 1:
                    p.save()
                    p.setClipRect(QtCore.QRectF(x - radius - 14, y - 46, radius * 2 + 28, 44))
                    p.translate(x + (2 * t - 1) * reach, y - 2 - 122 * t * (1 - t))
                    p.rotate((t - 0.5) * 100)
                    self._fish(p, 0, 0)
                    p.restore()
        elif patch.kind == "snow" and not icon and patch.marks:
            for offset, started, action in patch.marks:
                if abs(offset) < radius - 4:
                    color = QtGui.QColor(120, 174, 205, int(190 * (1 - (self.age - started) / 4.5)))
                    p.fillRect(x + int(offset) - 3, y - 6, 7, 3 if action == "roll" else 1, color)
        p.restore()

    @staticmethod
    def _water(p, x, y, radius, depth, strength):
        p.setRenderHint(QtGui.QPainter.Antialiasing, True)
        path = QtGui.QPainterPath(QtCore.QPointF(x - radius, y - 1))
        path.cubicTo(x - radius * .75, y - depth, x - radius * .16, y - depth, x + radius * .2, y - depth * .86)
        path.cubicTo(x + radius * .65, y - depth * .65, x + radius, y - depth * .7, x + radius, y - 1)
        path.cubicTo(x + radius * .7, y + 1, x - radius * .7, y + 1, x - radius, y - 1)
        gradient = QtGui.QLinearGradient(x, y - depth, x, y + 1)
        gradient.setColorAt(0, QtGui.QColor(204, 236, 247, int(169 * strength)))
        gradient.setColorAt(.36, QtGui.QColor(96, 169, 202, int(123 * strength)))
        gradient.setColorAt(1, QtGui.QColor(29, 66, 92, int(175 * strength)))
        p.fillPath(path, QtGui.QBrush(gradient))
        p.strokePath(path, QtGui.QPen(QtGui.QColor(179, 221, 240, 110), .75))
        highlight = QtGui.QPainterPath(QtCore.QPointF(x - radius * .77, y - depth * .42))
        highlight.quadTo(x - radius * .35, y - depth * .94, x + radius * .23, y - depth * .63)
        p.strokePath(highlight, QtGui.QPen(QtGui.QColor(237, 252, 255, 155), .95))

    @staticmethod
    def _frost(p, x, y, radius, level, snow):
        p.setRenderHint(QtGui.QPainter.Antialiasing, True)
        p.setPen(QtCore.Qt.NoPen)
        p.setBrush(QtGui.QColor(155, 200, 225, 165))
        p.drawEllipse(QtCore.QRectF(x - radius, y - 3, radius * 2, 4))
        for dx in range(-radius + 2, radius - 1, 3):
            grain = (dx * dx + dx * 7) % 5
            height = (1 - abs(dx) / max(radius, 1)) * (2 + level * 5) + grain * .45
            p.setBrush(QtGui.QColor(237, 248, 254, 225 if snow else 140))
            p.drawEllipse(QtCore.QRectF(x + dx - 2, y - height, 5, height))
            if level > .45 and grain >= 3:
                p.setPen(QtGui.QColor(188, 221, 239, 175))
                p.drawLine(QtCore.QPointF(x + dx, y - 1), QtCore.QPointF(x + dx + 1, y + grain * level))
                p.setPen(QtCore.Qt.NoPen)

    @staticmethod
    def _fish(p, x, y):
        p.setPen(QtCore.Qt.NoPen)
        p.setBrush(QtGui.QColor("#c97b58"))
        p.drawPolygon(QtGui.QPolygonF([QtCore.QPointF(x - 4, y), QtCore.QPointF(x - 12, y - 4),
                                       QtCore.QPointF(x - 10, y), QtCore.QPointF(x - 12, y + 4)]))
        p.setBrush(QtGui.QColor("#edaa74"))
        p.drawEllipse(QtCore.QRectF(x - 7, y - 4, 14, 8))
        p.setBrush(QtGui.QColor("#ffe0b1"))
        p.drawEllipse(QtCore.QRectF(x - 4, y, 9, 3))
        p.fillRect(x + 2, y - 4, 2, 2, QtGui.QColor("#272333"))

    @staticmethod
    def _leaf_sprite(p, x, y, tilt):
        p.save()
        p.translate(x, y)
        p.rotate(32 * tilt)
        p.fillRect(-6, -2, 12, 5, QtGui.QColor("#c27a39"))
        p.fillRect(-4, -4, 8, 2, QtGui.QColor("#f7bd62"))
        p.fillRect(-1, 0, 8, 1, QtGui.QColor("#ffe1a1"))
        p.restore()

    @staticmethod
    def _snowman(p, x, y, level):
        p.save()
        p.translate(x, y)
        p.scale(0.55 + level * 0.45, 0.35 + level * 0.65)
        p.setPen(QtGui.QColor("#a1bdd5"))
        p.setBrush(QtGui.QColor("#edf7ff"))
        p.drawEllipse(QtCore.QRect(-18, -25, 36, 25))
        p.drawEllipse(QtCore.QRect(-13, -43, 26, 24))
        p.fillRect(-14, -23, 27, 5, QtGui.QColor("#dc5a68"))
        p.fillRect(7, -22, 5, 11, QtGui.QColor("#dc5a68"))
        p.fillRect(-6, -35, 3, 3, QtGui.QColor("#283744"))
        p.fillRect(3, -35, 3, 3, QtGui.QColor("#283744"))
        p.fillRect(0, -30, 9, 3, QtGui.QColor("#f39442"))
        p.fillRect(-10, -48, 19, 7, QtGui.QColor("#304959"))
        p.fillRect(-14, -42, 27, 3, QtGui.QColor("#304959"))
        p.restore()

    def _sunbeam(self, p, rect, age):
        width, height = rect.width(), rect.height()
        left, top = rect.left(), rect.top()
        glow_pm = self._sun_glow_cache.get((width, height))
        if glow_pm is None:
            glow_pm = QtGui.QPixmap(max(1, width), max(1, height))
            glow_pm.fill(QtCore.Qt.transparent)
            gp = QtGui.QPainter(glow_pm)
            glow = QtGui.QRadialGradient(QtCore.QPointF(width * .20, 0), max(width, height) * .77)
            glow.setColorAt(0, QtGui.QColor(255, 223, 157, 43))
            glow.setColorAt(1, QtGui.QColor(255, 224, 180, 0))
            gp.fillRect(0, 0, width, height, QtGui.QBrush(glow))
            gp.end()
            if len(self._sun_glow_cache) >= 4:
                self._sun_glow_cache.clear()
            self._sun_glow_cache[(width, height)] = glow_pm
        p.drawPixmap(left, top, glow_pm)
        p.setPen(QtCore.Qt.NoPen)
        spacing = width * .34
        shift = (age * 44) % spacing
        for index in range(-2, 4):
            x = left + spacing * index + shift
            drift = width * .45
            half = width * (.063 + .025 * (index % 3))
            slope = drift / height
            normal = half / (1 + slope * slope)
            gradient = QtGui.QLinearGradient(x - normal, top + normal * slope,
                                             x + normal, top - normal * slope)
            for stop, alpha in ((0, 0), (.24, 12), (.48, 39), (.72, 17), (1, 0)):
                gradient.setColorAt(stop, QtGui.QColor(255, 230, 178, alpha))
            p.setBrush(QtGui.QBrush(gradient))
            p.drawPolygon(QtGui.QPolygonF([QtCore.QPointF(x - half, top),
                                          QtCore.QPointF(x + half, top),
                                          QtCore.QPointF(x + drift + half, top + height),
                                          QtCore.QPointF(x + drift - half, top + height)]))
