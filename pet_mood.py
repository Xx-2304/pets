"""Tính cách: nóng nảy (cánh cụt) và tham lam / xu (bạch tuộc)."""
from common import *  # noqa: F401,F403

class MoodMixin:
    def _greed_tick(self, dt):
        now = time.time()
        if (not self.focus_quiet and now >= self.coin_next and self.on is not None and self.isVisible() and not self.hidden_by_user
                and not self.auto_hidden and len(self.foods) < 2 and not self.focus_until
                and self.state in ("idle", "walk", "sit", "look", "wave", "think", "stretch")):
            self.coin_next = now + random.uniform(45, 100)
            seg = self._seg_here()
            if seg is not None:
                x = clamp(self.px + random.choice((-1, 1)) * random.uniform(160, 420) * self.u, seg.x0 + 30, seg.x1 - 30)
                self.drop_food("coin", at=(x, self.y - 240 * self.u))

    def do_count(self, auto=False):
        """Ngồi đếm lại kho báu: mắt thành đồng xu, hai tay xoa xoa, đếm đúng số xu đang có (hết xu thì than)."""
        self._wake_for()
        if self.on is None or self.state in ("climb", "drag", "fly", "dive_in", "swim", "dive_out", "surf"):
            return
        total = self.st.get("coins", 0)
        self._set("greedy", 2.8)
        self.emit("star", 2)
        lines = self.MSG.get("count" if total else "count_zero", ["Xu... xu..."])
        self.say(random.choice(lines).format(total=total), 3.2, priority=not auto, sound="ding", ambient=auto)
        if not auto:
            self.habits.record("count")

    def _octopus_click(self, now):
        """Bấm vào bạch tuộc tham lam: đòi xu (mắt xu, xoa tay). Bị chọc dồn dập thì phun mực rồi lặn trốn (như cánh cụt nổi cơn)."""
        if len([t for t in self.click_times if now - t < 3.0]) >= 3:
            self.click_times.clear()
            self.say(random.choice(self.MSG["ink_escape"]), 3, priority=True, sound="alert")
            self.emit("ink", 4)
            seg = self._seg_here()
            if seg is not None and self.on is not None and self.state not in ("dive_in", "swim", "dive_out", "surf"):
                x = clamp(self.px + random.choice((-1, 1)) * random.uniform(160, 420) * self.u, seg.x0 + 40, seg.x1 - 40)
                self.dive_to(x, hold=False, max_t=8, ink=True, quiet=True)
            return True
        self.emit("star", 2)
        self.say(random.choice(self.MSG["click_fee"]), 2.5, priority=True, sound="ding")
        if self.on is not None:
            self._set("greedy", 1.6)
        return True

    def _octopus_petted(self):
        """Được vuốt ve: bạch tuộc vẫn tính phí (mắt xu, xoa tay) chứ không chỉ vui vẻ."""
        self._set("greedy", 1.2)
        self.emit("star", 1)
        if random.random() < 0.6:
            self.say(random.choice(self.MSG["pet_fee"]), 2.5, sound="ding")
        return True

    def earn_coin(self, n=1):
        """Thưởng xu cho kho báu (dùng cho các việc trợ thủ về sau)."""
        self.st["coins"] = self.st.get("coins", 0) + n

    def _grab_coin(self, n):
        before = self.st.get("coins", 0)
        self.earn_coin(n)
        total = self.st["coins"]
        self.emit("star", 3)
        self._set("greedy", 1.6)
        if total // 50 > before // 50:
            line = random.choice(self.MSG.get("coin_milestone", ["{total} xu!"]))
        else:
            line = random.choice(self.MSG.get("coin", ["+{n} xu!"]))
        self.say(line.format(n=n, total=total), 4, priority=True, sound="ding", ambient=True)

    def tell_coins(self):
        self._wake_for()
        c = self.st.get("coins", 0)
        self.say(f"Kho báu của mình: {c} xu!" + (" Đừng có nhìn trộm!" if c else " Còn trống... đi kiếm thôi!"), 5,
                 priority=True, sound="ding")

    @property
    def anger(self):
        return self.st.get("anger", 0.0)

    def bump_anger(self, d):
        if self.sp["temper"]:
            self.st["anger"] = clamp(self.st.get("anger", 35.0) + d, 0, 100)

    def _temper_tick(self, dt, sleeping):
        """Cơn giận tự lắng dần (nhanh hơn khi ngủ), đói thì giận thêm; giận nhiều thì bốc khói và thỉnh thoảng nổi cơn."""
        now = time.time()
        a = self.st.get("anger", 35.0)
        if a > 20:
            a -= dt * (0.25 if sleeping else 0.06)
        if self.st["hunger"] < 30:
            a += dt * 0.12
        self.st["anger"] = clamp(a, 0, 100)
        if sleeping or self.hidden_by_user or self.auto_hidden:
            return
        if a >= 75 and now - self.last_steam > 1.8 and self.isVisible():
            self.last_steam = now
            self.emit("puff", 1)                                    # giận quá: bốc khói trên đầu
        free = self.state in ("idle", "walk", "run", "sit", "look", "wave", "stretch", "think", "peck")
        if (a >= 55 and free and self.on is not None and now >= self.next_outburst
                and not self.hub.owner_play.guide.controls(self)):
            self.next_outburst = now + random.uniform(45, 120) * (1.5 - a / 100.0)
            self.tantrum(ambient=True)

    def tantrum(self, *, ambient=False):
        """Nổi cơn thịnh nộ: run bần bật, khói bốc lên, la hét một tràng. Xả xong thì bớt giận một chút."""
        self._wake_for()
        if self.on is None or self.state in ("climb", "drag", "fly"):
            return
        self.goto = None
        self.vx = 0.0
        self.squash = 0.4
        self._set("angry", 3.4)
        self.emit("puff", 4)
        self.emit("star", 2)
        self.tantrum_at = time.time()
        self.say(random.choice(self.MSG["rant"]), 4.5, priority=True, sound="alert", ambient=ambient)
        self.st["anger"] = clamp(self.st.get("anger", 35.0) - 15, 10, 100)       # xả giận nên bớt, nhưng vẫn còn hầm hầm

    def calm_down(self):
        """Xoa dịu: hít thở sâu, giảm nhiều cơn giận."""
        self._wake_for()
        self.bump_anger(-35)
        if self.on is not None and self.state not in ("climb", "drag", "fly"):
            self._set("sit", 2.5)
        self.emit("heart", 1)
        self.say(random.choice(self.MSG.get("calm", ["Ừ, mình bình tĩnh rồi."])), 4, priority=True, sound="click")

    def _tinted(self, pm):
        key = pm.cacheKey()
        t = self.tinted.get(key)
        if t is None:
            t = QtGui.QPixmap(pm)
            p = QtGui.QPainter(t)
            p.setCompositionMode(QtGui.QPainter.CompositionMode_SourceAtop)
            p.fillRect(t.rect(), QtGui.QColor(255, 40, 30, 70))
            p.end()
            if len(self.tinted) > 400:
                self.tinted.clear()
            self.tinted[key] = t
        return t

    # đốm sắc tố trên da bạch tuộc (vị trí và cỡ theo tỉ lệ của khung): lần lượt sáng lên rồi mờ đi, lệch pha nhau
    CHROMATOPHORES = ((.50, .30, .030), (.38, .40, .026), (.62, .40, .026), (.44, .52, .022), (.56, .52, .022),
                      (.31, .55, .024), (.69, .55, .024), (.50, .20, .022))

    def _dream_tint(self, pm):
        """Bạch tuộc ngủ: da đổi sắc liên tục, rất chậm như đang mơ (loài này đổi màu da theo trạng thái). Không có nấc rời rạc:
        một dải màu mềm trôi chéo qua thân (các màu trong dải tím - hồng - lam, mỗi điểm dừng một nhịp riêng) cộng vài đốm sắc tố
        sáng lên rồi mờ đi lệch pha nhau, giống các tế bào sắc tố trên da bạch tuộc thật."""
        cache = getattr(self, "_dream_tint_cache", None)
        if cache is None:
            cache = self._dream_tint_cache = {}
        key = (pm.cacheKey(), round(self.t, 3))
        cached = cache.get(key)
        if cached is not None:
            return cached
        t = QtGui.QPixmap(pm)
        w, h = t.width(), t.height()
        ph = self.t * 0.32
        p = QtGui.QPainter(t)
        p.setRenderHint(QtGui.QPainter.Antialiasing, True)
        p.setCompositionMode(QtGui.QPainter.CompositionMode_SourceAtop)
        band = QtGui.QLinearGradient(w * 0.1, h * 0.15, w * 0.9, h * 0.85)
        for k, pos in enumerate((0.0, 0.34, 0.68, 1.0)):
            hue = (298 + 36 * math.sin(ph + k * 1.7)) % 360
            sat = 0.42 + 0.12 * math.sin(ph * 0.7 + k * 1.3)
            band.setColorAt(pos, QtGui.QColor.fromHsvF(hue / 360.0, sat, 1.0, 0.24))
        p.fillRect(t.rect(), QtGui.QBrush(band))
        p.setPen(QtCore.Qt.NoPen)
        for i, (fx, fy, fr) in enumerate(self.CHROMATOPHORES):
            glow = 0.5 + 0.5 * math.sin(ph * 1.6 + i * 2.1)
            hue = (320 + 35 * math.sin(i + ph)) % 360
            p.setBrush(QtGui.QColor.fromHsvF(hue / 360.0, 0.38, 1.0, 0.24 * glow))
            p.drawEllipse(QtCore.QPointF(fx * w, fy * h), fr * w, fr * w * 0.8)
        p.end()
        if len(cache) >= 8:
            cache.clear()
        cache[key] = t
        return t

    def do_angry(self):
        self._wake_for()
        if self.on is not None:
            self._set("angry", 2.2)
        self.say(random.choice(self.MSG["angry"]), 3, priority=True, sound="alert")

