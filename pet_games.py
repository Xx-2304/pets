"""Trò chơi: bóng, trốn tìm, câu cá, gõ cửa, ló đầu, lăn, nhảy múa..."""
from common import *  # noqa: F401,F403


class GamesMixin:
    def toggle_ball(self, *, learn=True):
        if self.ball is not None:
            self.ball_close()
            self.say("Cất bóng nha!", 2, priority=True)
            return
        self._wake_for()
        u = self.u
        r = max(8, int(5.2 * self.n))
        d = self.face if self.face else 1
        self.ball = dict(x=clamp(self.px + d * 170 * u, 40, self.vbounds[2] - 40), y=self.y - 260 * u, vx=0.0, vy=0.0,
                         r=r, ang=0.0, cd=0.0, t0=time.time(), life=60.0, stuck=0.0)
        self.ballwin = BallWindow(r)
        self.ballwin.show()
        if learn and self.species == "pig":
            self.habits.record("ball")
        self.say(random.choice(self.MSG["ballgo"]), 3.5, priority=learn, sound="happy", ambient=not learn)

    def coop_spawn_ball(self, x):
        """Thả quả bóng ở toạ độ x (dùng cho cảnh hai bạn chơi bóng chung)."""
        u = self.u
        r = max(8, int(5.2 * self.n))
        self.ball = dict(x=x, y=self.y - 260 * u, vx=0.0, vy=0.0, r=r, ang=0.0, cd=0.0, t0=time.time(), life=75.0,
                         stuck=0.0, kicks=0)
        self.ballwin = BallWindow(r)
        self.ballwin.show()
        self.say(random.choice(self.MSG["ballgo"]), 3.5, priority=True, sound="happy")

    def ball_close(self):
        if self.ballwin is not None:
            self.ballwin.close()
        self.ball = self.ballwin = None
        if self.state == "run" and self.on is not None:
            self._set("idle", 1.0)

    def _ball_tick(self, dt):
        b = self.ball
        if b is None:
            return
        if self.ball_owner is not None:                          # bóng chung: bạn quản lý bóng, mình chỉ đá
            if self.ball_owner.ball is not b:
                self.ball = self.ball_owner = None
                if self.state == "run" and self.on is not None:
                    self._set("idle", 1.0)
                return
            self._ball_kick(b, time.time())
            return
        u, r, now = self.u, self.ball["r"], time.time()
        b["vy"] += 1500 * u * dt
        oy = b["y"]
        b["x"] += b["vx"] * dt
        b["y"] += b["vy"] * dt
        resting = False
        if b["vy"] > 0:
            for sg in self.segs:                                  # nảy trên mọi bề mặt: cửa sổ, biểu tượng, sàn
                if oy + r <= sg.y + 1 and b["y"] + r >= sg.y and sg.x0 - r * 0.5 <= b["x"] <= sg.x1 + r * 0.5:
                    b["y"] = sg.y - r
                    if abs(b["vy"]) > 160 * u:
                        b["vy"] = -b["vy"] * 0.7
                    else:
                        b["vy"] = 0.0
                        resting = True
                    b["vx"] *= 0.94
                    break
        if resting:
            b["vx"] *= max(0.0, 1 - 1.5 * dt)                      # lăn chậm dần
        vleft, vtop, vright, vbottom = self.vbounds
        if b["x"] < vleft + r:
            b["x"], b["vx"] = vleft + r, abs(b["vx"]) * 0.8
        elif b["x"] > vright - r:
            b["x"], b["vx"] = vright - r, -abs(b["vx"]) * 0.8
        if b["y"] > vbottom + 200:
            b["x"], b["y"], b["vx"], b["vy"] = self.px, self.y - 260 * u, 0.0, 0.0
        b["ang"] += b["vx"] * dt / r

        self._ball_kick(b, now)

        # chuột quét mạnh qua bóng cũng làm bóng bay
        cx, cy = winutil.cursor_pos()
        if self.ball_cursor is not None:
            vx_, vy_ = (cx - self.ball_cursor[0]) / max(dt, 0.001), (cy - self.ball_cursor[1]) / max(dt, 0.001)
            if math.hypot(cx - b["x"], cy - b["y"]) < r + 14 and math.hypot(vx_, vy_) > 600 and now - b["cd"] > 0.25:
                b["vx"], b["vy"], b["cd"] = clamp(vx_ * 0.6, -900, 900), clamp(vy_ * 0.6, -900, 400) - 100 * u, now
        self.ball_cursor = (cx, cy)

        # bóng kẹt ở chỗ pet không với tới quá lâu -> thả lại gần pet
        if resting and abs(b["y"] - self.y) > 260 * u and abs(b["vx"]) < 30:
            b["stuck"] += dt
            if b["stuck"] > 6:
                b.update(x=clamp(self.px + random.choice((-1, 1)) * 120 * u, 40, vright - 40), y=self.y - 280 * u,
                         vx=0.0, vy=0.0, stuck=0.0)
        else:
            b["stuck"] = 0.0
        if now - b["t0"] > b["life"]:
            self.say(random.choice(self.MSG["ballend"]), 3, priority=True, sound="happy")
            self.ball_close()
            return
        self.ballwin.set_state(b["x"], b["y"], b["ang"])

    def _ball_kick(self, b, now):
        """Đá/húc bóng khi bóng chạm người. Chơi chung thì đá về phía bạn."""
        if self.state in ("sleep", "drag", "climb", "hiding") or not self.isVisible() or now - b["cd"] <= 0.3:
            return
        u, r = self.u, b["r"]
        half = self.sw * 0.4
        if abs(b["x"] - self.px) < half + r * 0.8 and b["y"] + r > self.y - self.sh * 0.95 and b["y"] - r < self.y:
            d = 1 if b["x"] >= self.px else -1
            sx = self.px + d * (half + r + 2)
            fr = self.friend if (self.friends is not None and self.friends.coop_ball) else None
            if fr is not None and fr.isVisible():
                vy0 = -random.uniform(500, 600) * u
                T = 2 * abs(vy0) / (1500 * u)
                b["vx"] = clamp((fr.px - sx) / T * random.uniform(0.85, 1.05), -1100 * u, 1100 * u)
                b["vy"] = vy0
                d = 1 if fr.px >= self.px else -1
            else:
                b["vx"] = d * random.uniform(300, 460) * u + self.vx * 0.5
                b["vy"] = -random.uniform(450, 640) * u
            b["x"] = sx
            b["cd"] = now
            b["kicks"] = b.get("kicks", 0) + 1
            self.st["happy"] = clamp(self.st["happy"] + 0.5, 0, 100)
            self.emit("star", 1)
            if self.on is not None and self.state in ("idle", "walk", "run", "sit", "look", "wave", "happy"):
                self.face = d
                self._set("kick", 0.3)
            if random.random() < 0.25:
                self.say(random.choice(self.MSG["kick"]), 1.8, sound="click")

    def start_hide_seek(self):
        self._wake_for()
        if self.seek:
            return
        self.seek = dict(phase="count", until=time.time() + 3.2)
        self.say("Mình đi trốn nha! Bạn nhắm mắt đếm đến 5 đi!", 3.5, priority=True, sound="happy")
        if self.on is not None:
            self._set("wave", 3.0)

    def _seek_tick(self):
        sk = self.seek
        if not sk:
            return
        now = time.time()
        if sk["phase"] == "count" and now >= sk["until"]:
            self._set("hiding", 9999)
            self.hide()
            sk.update(phase="hidden", until=now + random.uniform(6, 16))
        elif sk["phase"] == "hidden" and now >= sk["until"]:
            wide = [g for g in self.segs if isinstance(g.key, int) and g.x1 - g.x0 > self.sw * 0.9]
            sp = random.choice(wide or [g for g in self.segs if isinstance(g.key, tuple) and g.key[0] == "g"])
            span = sp.x1 - sp.x0
            self.px = random.uniform(sp.x0 + 0.15 * span, sp.x1 - 0.15 * span)
            self.y, self.on, self.on_left, self.vx, self.vy = sp.y, sp.key, sp.left, 0.0, 0.0
            self._set("peek", 9999)
            self._place()
            if not self.hidden_by_user:
                self.show()
            sk.update(phase="peek", until=now + 28, hint=now + 7)
        elif sk["phase"] == "peek":
            if now >= sk["until"]:
                self.seek = None
                self._set("happy", 2.5)
                self.say("Hú! Mình ở đây nè! Bạn thua rồi nha~", 4, priority=True, sound="happy")
            elif now >= sk["hint"]:
                sk["hint"] = now + 7
                self.say(random.choice(["Mình ở đây nè~", "Hi hi hi...", "Bạn tìm thấy chưa?"]), 2)

    def do_peek(self, quiet=False):
        self._wake_for()
        if self.on is None:
            return
        self._set("peek", random.uniform(3, 5))
        if not quiet or random.random() < 0.3:
            self.say(random.choice(["Cu cu~", "Mình ló đầu nè!", "Ai thấy mình không?"]), 2.5)

    def do_knock(self, quiet=False):
        self._wake_for()
        if self.on is None:
            return
        self._set("knock", 2.0)
        self.say(random.choice(self.MSG["knock"]), 3, priority=not quiet, sound="knock")

    def do_roll(self):
        if self.species != "pig":                                # chỉ heo biết cuộn tròn: nhờ heo làm thay
            members = self.friends.members if self.friends is not None else []
            pig = next((q for q in members if q.species == "pig" and q.isVisible()), None)
            if pig is None:
                self.say("Chỉ heo mới biết cuộn tròn rồi lăn thôi!", 3, priority=True)
            else:
                pig.roll()
            return
        self.roll()

    def roll(self, dur=None, direction=None, goto=None, quiet=False):
        """Heo cuộn tròn lại thành quả bóng rồi lăn đi: một cách di chuyển có hạn giờ (nảy theo địa hình, để lại khói).
        goto: dict của start_goto nếu lăn để tới một toạ độ; quiet: không nói khi bắt đầu."""
        if self.species != "pig":
            return
        self._wake_for()
        if self.on is None or self.state in ("climb", "drag"):
            return
        self.dir = direction or random.choice((-1, 1))
        self.face = self.dir
        self.roll_dur = dur or random.uniform(3.5, 6.0)
        self.roll_ang = 0.0
        self.squash = 0.45
        self.goto = goto
        self.roll_quiet = quiet
        self._set("curl", 0.5)
        if not quiet:
            self.say(random.choice(self.MSG["roll"]), 2.5, priority=True, sound="click")
        elif random.random() < 0.2:
            self.say(random.choice(self.MSG["roll"]), 2.5, sound="click")

    def do_dance(self):
        self._wake_for()
        if self.on is not None:
            self._set("dance", 4.5)
        self.emit("note", 4)
        self.say(random.choice(self.MSG["dance"]), 3, priority=True, sound="happy")

    def do_twirl(self):
        self._wake_for()
        if self.on is not None:
            self.vy, self.vx, self.on = -520 * self.u, 0.0, None
            self._set("twirl", 1.1)
        self.emit("star", 5)
        self.say(random.choice(self.MSG["twirl"]), 2.5, priority=True, sound="happy")

    def do_wave(self):
        self._wake_for()
        if self.on is not None:
            self._set("wave", 2.6)
        self.say("Xin chào!", 2.5, priority=True, sound="click")

    def do_stretch(self):
        self._wake_for()
        if self.on is not None:
            self._set("stretch", 1.0)
        self.say(random.choice(self.MSG["stretch"]), 2.5, priority=True, sound="yawn")

    def do_laugh(self):
        self._wake_for()
        if self.on is not None:
            self._set("laugh", 2.6)
        self.say(random.choice(self.MSG["laugh"]), 2.5, priority=True, sound="happy")

    def play(self):
        if self.state == "sleep":
            self.wake()
        if self.cfg["foodie"] and self.st["hunger"] < 20:
            self.say(random.choice(self.MSG["play_refuse"]), 3, priority=True, sound="alert")
            return
        if self.st["energy"] < 10:
            self.say("Mệt quá, để mình ngủ đã...", 3, priority=True)
            return
        if self.sp["lazy"] and random.random() < 0.5:
            self.say(random.choice(self.MSG["lazy_no"]), 3, priority=True, sound="yawn")
            return
        self.st["happy"] = clamp(self.st["happy"] + 20, 0, 100)
        self.st["energy"] = clamp(self.st["energy"] - 8, 0, 100)
        if self.on is not None:
            self._set("play", 3.5)
        self.emit("star", 4)
        self.emit("note", 2)
        self.say(random.choice(self.MSG["play"]), 3, priority=True, sound="happy")
