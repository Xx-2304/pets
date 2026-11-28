"""Nước (bạch tuộc): ngụp lặn, teleport qua nước, lướt nửa người, bị gắp bay cùng, hiệu ứng nước."""
from common import *  # noqa: F401,F403
from desktop_weather import DesktopWeather


class WaterMixin:
    def emit_ripple(self):
        self.particles.append(dict(kind="ripple", x=self.W / 2, y=self.H - self.pad,
                                   vx=0.0, vy=0.0, life=0.0, max=0.62))

    def emit_splash(self, n=10):
        u = self.u
        for _ in range(n):
            self.particles.append(dict(kind="drop", x=self.W / 2 + random.uniform(-0.38, 0.38) * self.sw,
                                       y=self.H - self.pad - 2 * self.n, vx=random.uniform(-150, 150) * u,
                                       vy=random.uniform(-360, -170) * u, life=0.0, max=random.uniform(0.6, 1.0)))

    def emit_bubble(self, n=1):
        u = self.u
        for _ in range(n):
            self.particles.append(dict(kind="bubble", x=self.W / 2 + random.uniform(-0.28, 0.28) * self.sw,
                                       y=self.H - self.pad - random.uniform(0.0, 0.5) * self.n * 6,
                                       vx=random.uniform(-16, 16) * u, vy=random.uniform(-120, -60) * u,
                                       life=0.0, max=random.uniform(1.0, 1.6)))

    @property
    def half_sink(self):
        """Độ chìm khi lặn / lướt "nửa người": chìm 30% chiều cao HÌNH THẬT của con vật (không phải chiều cao logic `sh`, vốn cao hơn),
        nên mặt nước nằm sát dưới miệng (đã nâng cao); mắt, miệng và đầu mút hai tay đều hở trên mặt nước, phần giữa tay chìm."""
        return 0.30 * self.spr.IDLE_HEIGHT * self.n / (0.92 * self.sh)

    def _draw_ripples(self, p, fx, fy, back):
        """Các vòng gợn sóng lan ra từ thân Bạch Tuộc ở mặt nước. Nửa vòng phía sau vẽ trước con vật (bị thân che), nửa vòng phía
        trước vẽ sau con vật, nên nhìn có chiều sâu. Lướt nhanh thì sóng dồn dập hơn."""
        n, t, lv = self.n, self.t, self.pool_lv
        half = self.sw * .43 * lv
        if half < 2 * n or self.sink <= 0.05:
            return
        flow = self.water_flow if self.state in ("surf", "swim") else 0.0
        strength = max(clamp(abs(flow) / (160 * self.u), 0, 1), .5)
        p.save()
        try:
            p.setRenderHint(QtGui.QPainter.Antialiasing, True)
            p.setBrush(Qt.NoBrush)
            for i in range(5):                                       # sóng dồn dập nhưng chỉ lan quanh thân (tối đa ~1,4 lần nửa vũng), không loang ra xa
                ph = (t * (0.85 + 0.8 * strength) + i / 5) % 1
                rx, ry = half * (0.70 + 0.75 * ph), n * (0.9 + 1.9 * ph)
                alpha = int(235 * (1 - ph) ** 1.1 * min(1.0, lv * 1.4))
                if alpha < 8:
                    continue
                rect = QtCore.QRectF(fx - rx, fy - n * .2 - ry, 2 * rx, 2 * ry)
                start = 0 if back else 180 * 16                      # nửa trên (phía sau) hoặc nửa dưới (phía trước) của vòng
                for color, width in ((QtGui.QColor(62, 122, 152, alpha // 2), n * 1.5), (QtGui.QColor(226, 246, 255, alpha), max(1.0, n * .85))):
                    p.setPen(QtGui.QPen(color, width))
                    p.drawArc(rect, start, 180 * 16)
        finally:
            p.restore()

    def _draw_pool(self, p, fx, fy, back):
        """Vẽ vũng theo bảng màu nước mưa, với gợn nhẹ khi Bạch Tuộc lướt."""
        if self.species == "octopus":
            self._draw_ripples(p, fx, fy, back)
        if back:
            return
        n, lv, t = self.n, self.pool_lv, self.t
        flow = self.water_flow if self.state in ("surf", "swim") else 0.0
        strength = clamp(abs(flow) / (160 * self.u), 0, 1)
        half = int(self.sw * .43 * lv)
        if half < n:
            return
        if self.state in ("dive_in", "dive_out"):
            strength = max(strength, .5)
        if self.species == "octopus" and self.sink > 0.05:
            strength = max(strength, .5)             # bạch tuộc trong nước luôn khuấy mạnh: sóng bọt, mào sóng, vệt nước dữ dội hơn
        depth = n * (1.4 + 1.1 * lv + strength * (2.6 + .7 * math.sin(t * 9)))
        if self.sink > 0.05:
            depth = min(depth, n * 2.9)              # khối nước trong suốt phủ lên thân không được cao tới miệng và má
        p.save()
        try:
            p.setOpacity(p.opacity() * min(1.0, lv * 1.6))
            direction = 1 if flow > 0 else -1 if flow < 0 else self.face
            p.save()
            p.translate(fx, fy)
            p.shear(-direction * strength * 1.2, 0)
            p.translate(-fx, -fy)
            DesktopWeather._water(p, fx, fy, half, depth, 1.0)
            for index in range(3):
                phase = (t * (1.2 + strength) + index / 3) % 1
                width = half * (.14 + .25 * phase)
                x = fx - direction * half * (.14 + .6 * phase)
                y = fy - n * (.35 + .55 * phase)
                wave = QtGui.QPainterPath(QtCore.QPointF(x - width, y))
                wave.quadTo(x, y - depth * (.18 + .16 * strength), x + width, y)
                alpha = int((95 + 130 * strength) * math.sin(math.pi * phase))
                p.strokePath(wave, QtGui.QPen(QtGui.QColor(204, 236, 247, alpha), max(1, n * .45)))
            p.restore()

            if self.species == "octopus" and self.sink > 0.05:
                # giọt nước tung lên hai bên thân rồi rơi xuống (parabol), nhiều và cao hơn khi lướt nhanh
                p.setPen(Qt.NoPen)
                for index in range(16):
                    phase = (t * (1.3 + .9 * strength) + index * 0.137) % 1
                    side = -1 if index % 2 else 1
                    spread = (.05 + .13 * ((index * 37) % 10) / 10) * self.sw
                    x = fx + side * (half * .88 + spread * phase)
                    y = fy - n * (4.0 + 7.0 * (1 + strength)) * 4 * phase * (1 - phase) * (.55 + .45 * ((index * 53) % 10) / 10)
                    a = int(250 * math.sin(math.pi * phase))
                    r = n * (1.15 - .4 * phase)
                    p.setBrush(QtGui.QColor(86, 150, 178, a // 2))
                    p.drawEllipse(QtCore.QPointF(x, y), r * 1.25, r * 1.5)
                    p.setBrush(QtGui.QColor(240, 252, 255, a))
                    p.drawEllipse(QtCore.QPointF(x, y), r, r * 1.25)

            if strength > .12:
                for index in range(4):
                    phase = (t * (1.6 + strength * 1.7) + index / 4) % 1
                    span = n * (3 + strength * 3 + index % 2)
                    head = fx + direction * half * (1.6 * phase - .65)
                    y = fy - n * (1.35 + .85 * (index % 3))
                    streak = QtGui.QPainterPath(QtCore.QPointF(head - direction * span, y + n * .42))
                    streak.quadTo(head - direction * span * .35, y + n * .08, head, y)
                    alpha = int(220 * math.sin(math.pi * phase) * (.45 + .55 * strength))
                    p.strokePath(streak, QtGui.QPen(QtGui.QColor(65, 120, 148, alpha // 2), n * 1.15))
                    p.strokePath(streak, QtGui.QPen(QtGui.QColor(212, 244, 255, alpha), max(1, n * .65)))
                visibility = .55 + .45 * strength
                for side in (-1, 1):
                    edge = fx + side * (half - n * .5)
                    crest = QtGui.QPainterPath(QtCore.QPointF(edge - side * 4 * n, fy - n))
                    crest.quadTo(edge - side * n, fy - 3.2 * n,
                                 edge + side * n, fy - n * .5)
                    p.strokePath(crest, QtGui.QPen(QtGui.QColor(94, 148, 174, int(155 * visibility)), n * 1.9))
                    p.strokePath(crest, QtGui.QPen(QtGui.QColor(250, 254, 255, int(252 * visibility)), n * 1.2))
                    p.setPen(Qt.NoPen)
                    for index in range(3):
                        phase = (t * (1.9 + strength) + index / 3 + side * .13) % 1
                        foam = math.sin(math.pi * phase)
                        x = edge + side * n * (index - 1 + 2 * phase)
                        y = fy - n * (1 + 1.6 * foam)
                        p.setBrush(QtGui.QColor(252, 254, 255, int(245 * foam * visibility)))
                        p.drawEllipse(QtCore.QPointF(x, y), n * (.65 + .85 * foam), n * (.45 + .35 * foam))
                p.translate(fx, fy)
                p.scale(direction, 1)
                front = half * .95
                height = n * (3 + 4 * strength + .65 * math.sin(t * 12))
                curl = QtGui.QPainterPath(QtCore.QPointF(front - 3 * n, 0))
                curl.cubicTo(front + n, -height * .16, front - n, -height, front + 2 * n, -height)
                curl.quadTo(front + 4 * n, -height, front + 4 * n, -height * .55)
                curl.cubicTo(front + n, -height * .92, front + 4 * n, -n, front + 5 * n, 0)
                curl.closeSubpath()
                tint = QtGui.QLinearGradient(0, -height, 0, 0)
                tint.setColorAt(0, QtGui.QColor(233, 250, 255, 235))
                tint.setColorAt(.33, QtGui.QColor(113, 183, 213, 210))
                tint.setColorAt(1, QtGui.QColor(46, 100, 128, 115))
                p.fillPath(curl, QtGui.QBrush(tint))
                p.setPen(Qt.NoPen)
                for index in range(5):
                    phase = (t * 2.8 + index / 5) % 1
                    p.setBrush(QtGui.QColor(225, 248, 255, int(215 * (1 - phase) * strength)))
                    tip = QtCore.QPointF(front + (2 + 5 * phase) * n, -height - 13 * n * phase * (1 - phase))
                    p.drawEllipse(tip, n * (.65 - .35 * phase), n * (.49 - .28 * phase))
                for index in range(3):
                    phase = (t * 2 + index / 3) % 1
                    x = -half - phase * self.sw * .16
                    span = n * (2 + 2 * phase)
                    wake = QtGui.QPainterPath(QtCore.QPointF(x - span, n * .3))
                    wake.quadTo(x, -n * (2 + phase), x + span, -n * .3)
                    p.strokePath(wake, QtGui.QPen(QtGui.QColor(179, 223, 240, int(195 * (1 - phase))),
                                                  max(1, n * .6)))
        finally:
            p.restore()

    def dive_to(self, goal_x=None, hold=False, max_t=8.0, ink=False, quiet=False, mode=None, target=None):
        """Ngụp xuống vũng nước, bơi ngầm tới goal_x rồi trồi lên. hold=True: bơi tới nơi thì ở yên dưới nước đến khi
        có người đặt dive['release']=True (dùng cho trò trốn tìm dưới nước)."""
        self._wake_for()
        if not self.sp.get("swim"):
            self.say(random.choice(self.MSG["cant_swim"]), 3, priority=True, sound="click")
            return None
        if self.on is None or self.state in ("climb", "drag", "fly", "dive_in", "swim", "dive_out"):
            return None
        seg = self._seg_here()
        if goal_x is None:
            lo, hi = (seg.x0 + 40, seg.x1 - 40) if seg else (self.px - 200, self.px + 200)
            goal_x = clamp(self.px + random.choice((-1, 1)) * random.uniform(300, 1000) * self.u, lo, hi)
        if target is not None:                                      # chui sang bề mặt khác: luôn là teleport
            goal_x = clamp(goal_x, target.x0 + 8, target.x1 - 8)
            mode = "teleport"
        elif seg is not None:
            goal_x = clamp(goal_x, seg.x0 + 8, seg.x1 - 8)          # không bơi ra ngoài mép bề mặt đang đứng
        if mode is None:                                    # gần: bơi ngầm cho vũng nước đi theo; xa: chui qua nước (teleport)
            mode = "teleport" if abs(goal_x - self.px) > 520 * self.u else "swim"
        self.goto = None
        self.vx = 0.0
        self.dive = dict(goal_x=float(goal_x), t=0.0, hold=hold, max=max_t, ink=ink, arrived=False, release=False,
                         bub=0.0, splashed=False, splashed2=False, mode=mode, target=target)
        self.squash = -0.2
        self._set("dive_in", 99)
        if not quiet:
            self.say(random.choice(self.MSG.get("dive", ["Lặn thôi!"])), 2.0, priority=True, sound="click")
        return self.dive

    def _chain_step(self):
        """Một bước của chuỗi di chuyển xen kẽ: đi bộ vài giây, rồi chui xuống nước trồi lên xa hơn, rồi lại đi bộ..."""
        u = self.u
        seg = self._seg_here()
        if seg is None or self.on is None:
            self.chain = 0
            return
        d = self.chain_dir
        if (d > 0 and self.px > seg.x1 - 160 * u) or (d < 0 and self.px < seg.x0 + 160 * u):
            d = self.chain_dir = -d                                 # sát mép thì quay đầu
        if random.random() < 0.15 and self.hop_surface():             # thỉnh thoảng sang hẳn app khác
            self.chain = 0
            return
        if self.chain_mode == "walk":
            self.chain_mode = "dive"
            self.dir = self.face = d
            self._set("walk", random.uniform(2.2, 3.6))
        else:
            self.chain_mode = "walk"
            goal = clamp(self.px + d * random.uniform(320, 700) * u, seg.x0 + 60, seg.x1 - 60)
            if self.dive_to(goal, hold=False, max_t=8, quiet=True) is None:
                self.dir = self.face = d
                self._set("walk", random.uniform(2.0, 3.0))

    def hop_surface(self, force_teleport=False):
        """Lên một cửa sổ / biểu tượng khác: nếu với tới thì nhảy như các pet khác, không thì chui xuống nước và
        trồi lên ở đó (teleport). True nếu đã bắt đầu di chuyển."""
        if self.on is None or self.state in ("climb", "drag", "fly", "dive_in", "swim", "dive_out"):
            return False
        here = self._seg_here()
        cands = [q for q in self.segs if q.key != self.on and q.x1 - q.x0 > self.sw * 0.5]
        if not cands:
            return False
        reach = [q for q in (self._reachable(here) if here else []) if q in cands]
        if reach and not force_teleport and random.random() < 0.5:
            self._jump_to(random.choice(reach))                      # di chuyển bình thường: nhảy sang
            return True
        apps = [q for q in cands if isinstance(q.key, int) or (isinstance(q.key, tuple) and q.key[0] == "i")]
        seg = random.choice(apps or cands)                           # ưu tiên cửa sổ / biểu tượng (app)
        span = seg.x1 - seg.x0
        x = random.uniform(seg.x0 + 0.2 * span, seg.x1 - 0.2 * span)
        return self.dive_to(x, target=seg, quiet=True) is not None

    def do_hop_surface(self):
        if not self.hop_surface(force_teleport=False):
            self.say("Chưa có app nào để mình ghé!", 3, priority=True)

    def do_dive(self):
        self.dive_to(quiet=random.random() < 0.7)               # đi lại thường xuyên nên chỉ thỉnh thoảng mới hô "Lặn thôi!"

    def _dive(self, dt):
        """Ngụp xuống nước -> nước khép lại ở chỗ cũ -> (chui ngầm) -> nước mở ra ở chỗ mới -> trồi lên.
        d['phase'] khi đang ở state "swim": close / travel / open / hold."""
        d = self.dive
        u = self.u
        if d is None:
            self.sink = 0.0
            self._set("idle", 0.5)
            return
        d["t"] += dt
        st = self.state
        depth = 1.0 if d["mode"] == "teleport" else self.half_sink
        self.vx = 0.0
        self.water_flow = 0.0
        if st == "dive_in":
            self.pool_lv = min(1.0, d["t"] / 0.4)
            self.sink = depth * clamp((d["t"] - 0.15) / 0.85, 0.0, 1.0)
            if not d["splashed"] and d["t"] > 0.2:
                d["splashed"] = True
                self.emit_splash(12)
                self.emit_bubble(3)
            if d["t"] >= 1.05:
                self.sink = depth
                d["t"] = 0.0
                d["phase"] = "slide" if d.get("mode") == "swim" else "close"
                self._set("swim", 99)
        elif st == "swim":
            self.sink = depth
            ph = d.get("phase", "close")
            if ph == "slide":                                   # bơi ngầm dọc mặt ngang: vũng nước đi theo bạch tuộc
                self.pool_lv = 1.0
                dx = d["goal_x"] - self.px
                d["bub"] += dt
                if d["bub"] > 0.18:
                    d["bub"] = 0.0
                    self.emit_bubble(1)
                if abs(dx) <= 14 * u or d["t"] > d["max"] + 6:
                    d["arrived"] = True
                    d["phase"], d["t"] = "hold", 0.0
                else:
                    self.dir = self.face = 1 if dx > 0 else -1
                    seg = self._seg_here()
                    previous_x = self.px
                    self.px += self.dir * 170 * u * dt
                    if seg is not None:
                        self.px = clamp(self.px, seg.x0 + 8, seg.x1 - 8)
                    self.water_flow = (self.px - previous_x) / max(dt, .001)
            elif ph == "close":                                 # (teleport) vũng nước ở chỗ cũ khép lại
                self.pool_lv = max(0.0, 1.0 - d["t"] / 0.35)
                if d["t"] >= 0.35:
                    self.pool_lv = 0.0
                    dist = abs(d["goal_x"] - self.px)
                    self.px = d["goal_x"]                       # chui ngầm sang chỗ mới
                    tg = d.get("target")
                    if tg is not None:                          # ...và trồi lên ở một cửa sổ / biểu tượng khác
                        self.on, self.on_left, self.y = tg.key, tg.left, tg.y
                    d["travel"] = clamp(0.35 + dist / 1800.0, 0.35, 0.9)
                    d["phase"], d["t"] = "travel", 0.0
            elif ph == "travel":                                # đang ở dưới nước, không thấy gì
                self.pool_lv = 0.0
                if d["t"] >= d["travel"]:
                    d["phase"], d["t"] = "open", 0.0
                    self.emit_splash(5)
            elif ph == "open":                                  # nước mới xuất hiện ở chỗ mới
                self.pool_lv = min(1.0, d["t"] / 0.45)
                d["bub"] += dt
                if d["bub"] > 0.16:
                    d["bub"] = 0.0
                    self.emit_bubble(1)
                if d["t"] >= 0.55:
                    d["arrived"] = True
                    d["phase"], d["t"] = "hold", 0.0
            else:                                               # hold: chờ trồi lên (hoặc nấp dưới nước khi trốn tìm)
                self.pool_lv = 1.0
                d["bub"] += dt
                if d["bub"] > 0.3:
                    d["bub"] = 0.0
                    self.emit_bubble(1)
                if (not d["hold"] and d["t"] >= 0.25) or d["release"] or d["t"] > d["max"] + 40:
                    d["t"] = 0.0
                    self._set("dive_out", 99)
        elif st == "dive_out":
            self.pool_lv = 1.0
            if not d["splashed2"]:
                d["splashed2"] = True
                self.emit_splash(18)
                self.emit_bubble(4)
                if d["ink"]:
                    self.emit("ink", 3)
            self.sink = depth * clamp(1.0 - d["t"] / 0.9, 0.0, 1.0)
            if d["t"] >= 0.95:
                self.sink = 0.0
                link = d.get("link")
                if link is not None:
                    link["finished"] = True
                    link["done"] = abs(link["x"] - self.px) <= max(30.0, link["tol"] + 16)
                self.dive = None
                self.squash = 0.3
                self._set("happy", 1.2)
                self.emit("star", 2)
                if d.get("target") is not None:                 # đáp xuống app mới: bình luận / làm điệu bộ như các pet khác
                    key = self.on
                    if isinstance(key, tuple) and key[0] == "i":
                        self._on_icon(key[1])
                    elif isinstance(key, int):
                        self._on_window_land(key)

    def _hang_follow(self, dt):
        """Đang bị cú gắp: treo dưới chân cú, bay theo."""
        r = self.hang_on
        self.px = r.px
        self.y = r.y + 35.4 * r.n                           # đầu mình ngay dưới móng vuốt cú
        self.vx = self.vy = 0.0
        self.face = r.face
        self.on = None

    def start_surf(self, goals, *, dive_time=0.7, stop_distance=14):
        """Lặn nửa người xuống nước rồi lướt lần lượt qua các toạ độ trong `goals` (px); xong thì trồi lên."""
        if self.on is None or self.state in ("climb", "drag", "fly", "dive_in", "swim", "dive_out", "surf"):
            return False
        self.goto = None
        self.vx = 0.0
        self.surf = dict(goals=list(goals), phase="in", t=0.0, bub=0.0, splash=False,
                         dive_time=dive_time, stop_distance=stop_distance, depth=self.half_sink)
        self._set("surf", 99)
        return True

    def _surf(self, dt):
        sf = self.surf
        u = self.u
        if sf is None:
            self.sink = 0.0
            self._set("idle", 0.5)
            return
        support = self._seg_here()
        if support is None:
            self.surf = None
            self.sink = 0.0
            self.on = None
            self._set("fall", 99)
            return
        shift = self._follow_support(support)
        if shift:
            sf["goals"] = [x + shift for x in sf["goals"]]
        sf["t"] += dt
        ph = sf["phase"]
        self.vx = 0.0
        self.water_flow = 0.0
        if ph == "in":
            self.pool_lv = min(1.0, sf["t"] / 0.4)
            self.sink = clamp(sf["t"] / sf["dive_time"], 0.0, 1.0) * sf["depth"]
            if not sf["splash"] and sf["t"] > 0.15:
                sf["splash"] = True
                self.emit_splash(10)
            if sf["t"] >= sf["dive_time"] + 0.1:
                sf["phase"], sf["t"] = "glide", 0.0
        elif ph == "glide":
            self.pool_lv, self.sink = 1.0, sf["depth"]
            sf["bub"] += dt
            if not sf["goals"]:
                sf["phase"], sf["t"] = "out", 0.0
                return
            dx = sf["goals"][0] - self.px
            if abs(dx) <= sf["stop_distance"] * u:
                sf["goals"].pop(0)
                return
            self.dir = self.face = 1 if dx > 0 else -1
            strength = clamp(sf["t"] / 0.35, 0.48, 1) * clamp(abs(dx) / (85 * u), 0.48, 1)
            if sf["bub"] > (0.34 - 0.16 * strength) * (1.5 if self.focus_quiet else 1):
                sf["bub"] = 0.0
                self.emit_bubble(1)
                self.emit_splash(2 if strength > 0.7 and not self.focus_quiet else 1)
            previous_x = self.px
            self.px += self.dir * 190 * u * dt * strength
            self.px = clamp(self.px, support.x0 + 8, support.x1 - 8)
            self.water_flow = (self.px - previous_x) / max(dt, .001)
            if self.px <= support.x0 + 9 or self.px >= support.x1 - 9:
                sf["goals"].pop(0)
        else:                                                    # out: trồi lên
            self.pool_lv = 1.0
            self.sink = sf["depth"] * max(0.0, 1.0 - sf["t"] / 0.7)
            if sf["t"] >= 0.8:
                self.sink = 0.0
                self.surf = None
                self.squash = 0.3
                self._set("happy", 1.0)
                self.emit_splash(10)
                self.emit("star", 2)

    def do_ink(self):
        self._wake_for()
        if self.on is None:
            return
        self.emit("ink", 4)
        self._set("surprised", 0.9)
        self.say(random.choice(self.MSG.get("ink", ["Phụt!"])), 2.5, priority=True, sound="click")

    def get_wet(self):
        """Bị nước tạt: ướt sũng, nhỏ giọt một lúc."""
        self.wet_until = time.time() + 8.0
        self.emit_splash(8)
        if self.on is not None and self.state not in ("sleep", "climb", "drag", "fly"):
            self._set("surprised", 1.0)
        self.bump_anger(10)
        self.say(random.choice(self.MSG.get("wet", ["Brr! Ướt hết rồi!"])), 3, priority=True, sound="click")
