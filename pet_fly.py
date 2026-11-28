"""Bay (cú): cất cánh, bay tới đích, hạ cánh."""
from common import *  # noqa: F401,F403


class FlyMixin:
    def start_fly(self, goal):
        """Cất cánh bay tới goal: dict(x, y=None|toạ độ trên không, key=bề mặt hạ cánh, tol, until, finished, done)."""
        if self.on is not None and goal.get("y") is None:
            goal["takeoff"] = (time.time() + goal.get("takeoff_time", 0.30), self.y - 32 * self.u)
        if self.on is not None and self.species == "owl":
            self.takeoff_until = time.time() + 0.56                      # xoè cánh dần (anim "takeoff") rồi mới vỗ cánh
        self.goto = None
        self.climb_goal = None
        self.follow_until = 0.0
        self.fly_goal = goal
        self.on = None
        self.drop_key = None
        self.vx = 0.0
        self.vy = -120 * self.u
        self.squash = -0.3
        self._set("fly", 99)

    def land(self):
        g, self.fly_goal = self.fly_goal, None
        if g is not None:
            g["finished"] = True
        if self.state == "fly":
            self.vx = self.vy = 0.0
            self._set("fall", 99)

    def _fly(self, dt):
        g = self.fly_goal
        u = self.u
        if g is None:
            self.land()
            return
        now = time.time()
        hover = g.get("y") is not None
        seg = None
        if hover:
            ty = g["y"]
        else:
            seg = next((q for q in self.segs if q.key == g.get("key") and
                        q.x0 - 40 <= g["x"] + q.left - g.get("left", q.left) <= q.x1 + 40), None)
            if seg is None:                                   # bề mặt đã biến mất: hạ xuống sàn
                seg, x = self.landing_near(g["x"], self.y, ground_only=True)
                if seg is None:
                    self.land()
                    return
                g.update(key=seg.key, x=x, left=seg.left)
            g["x"] += seg.left - g.get("left", seg.left)
            g["left"] = seg.left
            ty = seg.y
        dx = g["x"] - self.px
        dist = abs(dx)
        cruise = ty if hover else ty - min(dist * 0.4, 150 * u)     # xa thì bay cao, gần thì hạ dần
        lift_until, lift_y = g.get("takeoff", (0, cruise))
        taking_off = now < lift_until
        if taking_off:
            cruise = min(cruise, lift_y)
        V = g.get("speed", 340) * u
        steering = g.get("steering", 2.6)
        self.vx = clamp(dx * steering, -V, V)
        self.vy = clamp((cruise - self.y) * (steering + 0.6), -V * 0.8, V * 0.8)
        self.px += self.vx * dt
        self.y += self.vy * dt
        if abs(self.vx) > 30 * u:
            self.dir = self.face = 1 if self.vx > 0 else -1
        if not taking_off and dist <= g.get("tol", 16) and abs(self.y - ty) <= 8 * u:
            g["finished"] = True
            g["done"] = True
            if not hover:                                     # hạ cánh
                self.fly_goal = None
                self.px = clamp(self.px, seg.x0 + 2, seg.x1 - 2)
                self.on, self.on_left = seg.key, seg.left
                self.y = seg.y
                self.vx = self.vy = 0.0
                self.squash = 0.35
                self.emit("puff", 1 if self.focus_quiet else 2)
                if not self.focus_quiet and self.cfg["sound"]:
                    beep_async(self.SOUNDS["click"])
                self._set("idle", 0.8)
                if self.species == "owl" and "landing" in self.frames:   # hạ cánh: cánh xoè hết cỡ thu dần rồi khép lại
                    self.quirk = ("landing", time.time() + 0.52)
                return
        if now > g["until"]:
            g["finished"] = True
            self.land()

    # ---- tập tính riêng của cú lười: ngủ gật, lượn xuống khi bị thả
    def do_nod(self, auto=False):
        self._wake_for()
        if self.on is None or self.state in ("climb", "drag", "fly"):
            return
        self._quirk("nod", "sit", 4.6)
        self.emit("z", 2)
        if not auto:
            self.habits.record("nod")
        if not auto or random.random() < 0.5:
            self.say(random.choice(self.MSG.get("nod", ["Zzz..."])), 3, priority=not auto)

    def do_spread(self, auto=False):
        """Dang cánh: xoè cánh ra, giữ một nhịp rồi khép lại (kèm vạch gió, lá và chấm sáng)."""
        self._wake_for()
        if self.on is None or self.state in ("climb", "drag", "fly"):
            return
        self._quirk("spread", "idle", 1.5)
        if not auto:
            self.say(random.choice(self.MSG.get("spread", ["Dang cánh nào!"])), 2.5, priority=True)

    def glide_down(self):
        """Bị thả giữa không trung: cú xoè cánh lượn xuống bề mặt gần nhất bên dưới thay vì rơi tự do như heo và cánh cụt.
        Trả về True nếu đã bay đi (không có chỗ nào bên dưới thì rơi bình thường)."""
        if not self.can_fly:
            return False
        below = [s for s in self.segs if s.y >= self.y + 40 * self.u and s.x0 - 40 <= self.px <= s.x1 + 40
                 and s.x1 - s.x0 >= self.sw * 0.5]
        if not below:
            return False
        seg = min(below, key=lambda s: s.y)
        x = clamp(self.px, seg.x0 + 30, seg.x1 - 30)
        self.start_fly(dict(x=x, key=seg.key, left=seg.left, y=None, tol=12, until=time.time() + 8, finished=False,
                            done=False, speed=260, steering=3.2))
        self.say(random.choice(self.MSG.get("glide", ["Ú u~ xoè cánh!", "Hự... bay thì bay."])), 2.5, priority=True, ambient=True)
        return True

    def _owl_click(self, now):
        """Bấm vào cú lười: không nhảy cẫng lên như bạn khác, chỉ gật gù buồn ngủ (bấm dồn dập thì để
        phản ứng chung xử lý: cú bực)."""
        if len([t for t in self.click_times if now - t < 3.5]) >= 5:
            return False
        self.st["happy"] = clamp(self.st["happy"] + 1, 0, 100)
        self.emit("heart", 1)
        self.say(random.choice(self.MSG["click"]), 2.5, priority=True, sound="click")
        if self.on is not None:
            self.do_nod(auto=True)
        return True

    def _owl_petted(self):
        """Được vuốt ve: cú ngồi xuống thư giãn, vuốt lâu thì thiếp đi (lười)."""
        self.pet_streak = getattr(self, "pet_streak", 0) + 1
        if self.pet_streak >= 4:
            self.pet_streak = 0
            self.auto_sleep = False
            self._set("sleep", 9999)
            self.say(random.choice(self.MSG["pet_sleep"]), 3, priority=True, sound="yawn")
        else:
            self._set("sit", 2.0)
        return True

    def do_fly(self):
        self._wake_for()
        if not self.can_fly:
            self.say(random.choice(self.MSG["cant_fly"]), 3, priority=True, sound="click")
            if self.on is not None and self.state not in ("climb", "drag"):
                self.vy = -620 * self.u
                self.vx = 0
                self.on = None
                self.squash = -0.2
                self._set("jump", 3)
            return
        if self.on is None or self.state in ("climb", "drag", "fly"):
            return
        cands = [q for q in self.segs if q.key != self.on and q.x1 - q.x0 > self.sw * 0.5]
        seg = random.choice(cands) if cands else self._seg_here()
        if seg is None:
            return
        span = seg.x1 - seg.x0
        x = random.uniform(seg.x0 + 0.2 * span, seg.x1 - 0.2 * span)
        self.say(random.choice(self.MSG["fly"]), 2.5, priority=True, sound="click")
        self.start_fly(dict(x=x, key=seg.key, y=None, tol=16, until=time.time() + 14, finished=False, done=False))
