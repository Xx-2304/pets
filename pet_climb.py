"""Leo trèo tường và cửa sổ."""
from common import *  # noqa: F401,F403


class ClimbMixin:
    def climb_off(self):
        """Khoảng cách từ tâm pet tới mép tường khi bám (mép thân chạm tường)."""
        return (17 + self.fat_extra) * self.n

    def _wall_ahead(self):
        """Tường đang chắn đường (pet đi tới sát mép khối từ bên ngoài)."""
        u, off = self.u, self.climb_off()
        for w in self.walls:
            if w.hwnd is not None and w.hwnd == self.on:
                continue
            if not (w.y0 + 8 * u < self.y <= w.y1 + 260 * u):
                continue
            delta = (w.x + w.side * off - self.px) * self.dir
            if self.dir == -w.side and -2 * u <= delta <= 10 * u:
                return w
        return None

    def _climbable_walls(self):
        if self.on is None:
            return []
        seg, u, off = self._seg_here(), self.u, self.climb_off()
        out = []
        for w in self.walls:
            if w.hwnd is not None and w.hwnd == self.on:
                continue
            if not (w.y0 + 8 * u < self.y <= w.y1 + 260 * u):
                continue
            if seg is not None and not (seg.x0 <= w.x + w.side * off <= seg.x1):
                continue
            out.append(w)
        return out

    def _start_climb(self, w, up):
        u = self.u
        self.climb_goal = None
        self.wall_key = w.key
        self.climb_side = w.side
        self.climb_dir = -1 if up else 1
        self.climb_pause = 0.0
        self.on = None
        self.vx = self.vy = 0.0
        self.px = w.x + w.side * self.climb_off()
        if not up:
            self.y = w.y0
        self.face = -w.side
        spd = 85 * u * self.cfg["speed"]
        if up and w.hwnd is None:                       # cạnh màn hình: leo một đoạn rồi thả
            life = random.uniform(4, 11)
        else:
            dist = (self.y - w.y0) if up else (w.y1 - self.y)
            life = max(dist, 0) / spd + 9
        self._set("climb", life)
        if self.fat_lv >= 2 and up and random.random() < 0.6:
            self.say(random.choice(self.MSG["pant"]), 3)
        elif random.random() < 0.4:
            self.say(random.choice(self.MSG["climb" if up else "climbdown"]), 2.5)

    def _climb(self, dt):
        u = self.u
        self.state_t -= dt
        w = next((x for x in self.walls if x.key == self.wall_key), None)
        if w is None or not self.cfg["climb"]:
            self._let_go()
            return
        self.px = w.x + w.side * self.climb_off()       # bám theo khi cửa sổ bị kéo đi
        if self.y > w.y1 + 2:                           # còn dưới chân tường: bật nhanh lên nắm lấy mép
            self.y -= 320 * u * dt
            return
        if self.climb_pause > 0:
            self.climb_pause -= dt
        else:
            if random.random() < dt * 0.18:             # thỉnh thoảng bám yên nghỉ một chút
                self.climb_pause = random.uniform(0.8, 1.8)
            self.y += self.climb_dir * 85 * u * self.cfg["speed"] * (1 - 0.1 * self.fat_lv) * dt
            self.st["weight"] = clamp(self.st["weight"] - dt * 0.03, 0, 100)
        self.y = clamp(self.y, w.y0, w.y1)
        if self.climb_dir < 0 and self.y <= w.y0 + 0.5:
            if w.has_top:
                self._mantle(w)
            else:
                self._let_go()
        elif self.climb_dir > 0 and self.y >= w.y1 - 0.5:
            self._let_go(down=True)
        elif self.state_t <= 0:
            self._let_go()

    def _mantle(self, w):
        """Tới đỉnh: chống tay trèo lên đứng trên mặt cửa sổ."""
        segs = [sg for sg in self.segs if sg.key == w.hwnd]
        if not segs:
            self._let_go()
            return
        target = w.x - w.side * self.sw * 0.4
        sg = min(segs, key=lambda q: 0 if q.x0 <= target <= q.x1 else min(abs(target - q.x0), abs(target - q.x1)))
        self.px = clamp(target, sg.x0 + 6, sg.x1 - 6)
        self.on, self.on_left, self.y = sg.key, sg.left, sg.y
        self.vx = self.vy = 0.0
        self.squash = 0.3
        self._set("idle", 1.8)
        if random.random() < 0.5:
            self.say(random.choice(self.MSG["mantle"]), 3, sound="click")

    def _let_go(self, down=False):
        u = self.u
        self.vx = self.climb_side * (40 if down else 130) * u
        self.vy = 0.0 if down else -180 * u
        self.on = None
        self.squash = -0.15
        self._set("fall", 99)
        if not down and random.random() < 0.3:
            self.say(random.choice(self.MSG["letgo"]), 2.5)

    def go_climb(self):
        self._wake_for()
        if self.can_fly:                      # cú không leo: bay lên luôn
            self.do_fly()
            return
        cw = self._climbable_walls()
        if not cw:
            self.say(random.choice(self.MSG["noclimb"]), 3, priority=True)
            return
        w = min(cw, key=lambda q: abs(q.x + q.side * self.climb_off() - self.px))
        self.climb_goal = w
        self.dir = 1 if w.x + w.side * self.climb_off() > self.px else -1
        self.follow_until = 0
        self._set("run", 25)
        self.say(random.choice(self.MSG["climb"]), 2.5, priority=True, sound="click")
