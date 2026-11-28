"""Ăn uống, đói, béo lên và tập thể dục."""
import numpy as np

from common import *  # noqa: F401,F403


class FoodMixin:
    def drop_food(self, key, at=None):
        """Thả một món ăn xuống (mặc định tại con trỏ chuột); pet sẽ chạy tới ăn."""
        spec = FOODS[key]
        self._wake_for()
        if len(self.foods) >= 5:
            self.say("Nhiều đồ ăn quá, để mình ăn xong đã!", 3, priority=True)
            return
        if at is None:
            pos = QtGui.QCursor.pos()
            at = (pos.x(), pos.y() - 24)
        x = clamp(at[0], self.vbounds[0] + 30, self.vbounds[2] - 30)
        win = FoodWindow(FOOD_ART[key], max(2, self.n))
        win.show()
        self.foods.append(dict(kind=key, x=float(x), y=float(at[1]), vy=0.0, rest=False, on=None, win=win,
                               t0=time.time(), wait=0.0))
        if key == "coin":
            self.say(random.choice(self.MSG.get("coin_see", ["Xu!"])), 3, priority=True, sound="ding")
        else:
            self.say(random.choice(self.MSG["food_drop"]).format(n=spec["name"]), 3, priority=True, sound="click")

    def _food_target(self):
        """Món ăn gần nhất mà pet với tới (cùng mặt phẳng, hoặc nhảy tới được)."""
        if self.on is None:
            return None
        same = [f for f in self.foods if f["rest"] and f["on"] == self.on]
        if same:
            return min(same, key=lambda f: abs(f["x"] - self.px))
        now = time.time()
        if now - self.last_jump_try > 1.2:
            seg = self._seg_here()
            for f in self.foods:
                if f["rest"]:
                    cand = [c for c in self._reachable(seg) if c.key == f["on"]]
                    if cand:
                        self.last_jump_try = now
                        self._jump_to(cand[0])
                        break
        return None

    def _food_tick(self, dt):
        if not self.foods:
            return
        u, now = self.u, time.time()
        for f in list(self.foods):
            if not f["rest"]:
                f["vy"] += 1500 * u * dt
                oy = f["y"]
                f["y"] += f["vy"] * dt
                for sg in self.segs:
                    if oy <= sg.y + 1 and f["y"] >= sg.y and sg.x0 - 10 <= f["x"] <= sg.x1 + 10:
                        f.update(y=sg.y, vy=0.0, rest=True, on=sg.key)
                        break
                if f["y"] > self.vbounds[3] + 100:
                    self._drop_remove(f)
                    continue
            elif f["on"] != self.on and self.on is not None:       # pet không với tới -> thả lại gần pet sau một lúc
                f["wait"] += dt
                if f["wait"] > 10:
                    f.update(x=clamp(self.px + random.choice((-1, 1)) * 120 * u, 40, self.vbounds[2] - 40),
                             y=self.y - 260 * u, vy=0.0, rest=False, on=None, wait=0.0)
            else:
                f["wait"] = 0.0
            if now - f["t0"] > 240:
                self._drop_remove(f)
                continue
            w = f["win"]
            w.move(int(f["x"] - w.width() / 2), int(f["y"] - w.height() + self.n * 2))

    def _drop_remove(self, f):
        if f in self.foods:
            self.foods.remove(f)
        f["win"].close()

    def _eat_food(self, f):
        if f["kind"] == "coin":                                       # đồng xu: cất vào kho báu, không phải đồ ăn
            self._drop_remove(f)
            self._grab_coin(random.choice((1, 1, 1, 2, 2, 3, 5)))
            return
        self._drop_remove(f)
        self._eat_portion(f["kind"])

    def _eat_portion(self, kind):
        spec, now = FOODS[kind], time.time()
        self.bump_anger(-20)                                        # có ăn thì đỡ giận
        foodie = self.cfg["foodie"]
        self.st["hunger"] = clamp(self.st["hunger"] + spec["hunger"], 0, 100)
        self.st["happy"] = clamp(self.st["happy"] + spec["happy"] * (1.5 if foodie else 1.0), 0, 100)
        self.st["weight"] = clamp(self.st["weight"] + FOOD_CAL.get(kind, 4) * self.sp["cal"]
                                  + (2 if self.st["hunger"] >= 99 else 0), 0, 100)   # ăn quá no béo nhanh hơn
        self.meals = [t for t in self.meals if now - t < 120] + [now]
        self._set("eat", 2.8)
        self.vx = 0.0
        self.emit("heart", 2)
        self.say(random.choice(spec["say"]), 3, priority=True, sound="eat", ambient=True)
        if foodie and (self.st["hunger"] >= 99 or len(self.meals) >= 3):
            self.after_eat = "stuffed"                          # ăn quá nhiều -> no căng bụng
        elif spec.get("after") and (foodie or spec["after"] == "spicy"):
            self.after_eat = spec["after"]
        else:
            self.after_eat = None

    def _burp(self):
        self.emit("puff", 2)
        self.say(random.choice(self.MSG["burp"]), 2.5, priority=True, sound="burp", ambient=True)
        if random.random() < 0.5 and self.on is not None:       # no quá -> ngủ gà một lát
            self.coma_until = time.time() + 40
            self.auto_sleep = False
            self._set("sleep", 9999)
            self.say("No quá... buồn ngủ...", 3)
        else:
            self._set("idle", 2.0)

    def _beg_tick(self, dt):
        if self.state == "spicy":                               # ăn cay: mồ hôi vã ra
            self.drool_t -= dt
            if self.drool_t <= 0:
                self.drool_t = 0.18
                side = random.choice((-1, 1))
                self.particles.append(dict(kind="drool", x=self.W // 2 + side * self.sw * 0.3,
                                           y=self.H - self.pad - self.sh * random.uniform(0.6, 0.85),
                                           vx=side * random.uniform(30, 90) * self.u, vy=-40 * self.u,
                                           life=0.0, max=0.8))
            return
        if self.state != "beg":
            return
        self.drool_t -= dt
        if self.drool_t <= 0:                                   # chảy nước miếng
            self.drool_t = 0.7
            self.particles.append(dict(kind="drool", x=self.W // 2 + self.n * 2, y=self.H - self.pad - self.sh * 0.5,
                                       vx=0.0, vy=20 * self.u, life=0.0, max=1.0))

    def _food_personality(self, now, d):
        """Mỗi giây: nhắc giờ ăn, xin ăn khi đói, đói quá hoá giận."""
        if not self.cfg["foodie"]:
            return
        free = self.state not in ("sleep", "drag", "climb", "hiding", "peek")
        minutes = d.hour * 60 + d.minute
        for name, start in (("breakfast", 7 * 60), ("lunch", 12 * 60), ("dinner", 18 * 60 + 30)):
            if start <= minutes < start + 2 and self.meal_slot.get(name) != d.date() and free:
                self.meal_slot[name] = d.date()
                self.say(random.choice(self.MSG["meal_" + name]), 6, priority=True, sound="alert", ambient=True)
                if self.on is not None:
                    self._set("beg", 8)
        if self.st["hunger"] < 45 and now - self.last_beg > random.uniform(200, 360) and free \
                and self.on is not None and not self.foods and self.cur_bubble is None \
                and self.state in ("idle", "sit", "look", "walk"):
            self.last_beg = now
            self._set("beg", 7)
            self.say(random.choice(self.MSG["beg"]), 5, sound="alert")
        if self.st["hunger"] < 12 and now - self.last_hangry > 150 and free:
            self.last_hangry = now
            if self.on is not None:
                self._set("angry", 2.2)
            self.say(random.choice(self.MSG["hangry"]), 4, priority=True, sound="alert", ambient=True)

    def _build_frames(self, default_eyes=None):
        n = self.n
        kw = {"default_eyes": default_eyes} if default_eyes else {}
        if getattr(self.spr, "IDLE_REFERENCE", None):
            # loài dựng từ ảnh mẫu có lớp: chỉ cần tên động tác và khung đứng yên (để đo thân), không vẽ lại mọi khung
            idle_kw = dict(self.spr.ANIMS["idle"][0][0])
            idle_kw["fat"] = idle_kw.get("fat", 0.0) + self.fat_extra
            frames = {nm: None for nm in self.spr.ANIMS if nm not in ("curl", "tuck", "slide")}
            frames["idle"] = [(self.spr.draw(**idle_kw), None, 0.0)]
        else:
            frames = self.spr.build_all(self.fat_extra, **kw)
        idle = frames["idle"][0][0]
        h, w, _ = idle.shape
        idle_pose = self.spr.ANIMS["idle"][0][0]
        body = self.spr.draw(body_only=True, **(idle_pose | {"fat": self.fat_extra + idle_pose.get("fat", 0.0)}))
        rows, cols = np.nonzero(body)
        # Lấy thân làm chuẩn. Tai, cánh, tay và chân vẫn được vẽ theo cùng tỉ lệ.
        bs = getattr(self.spr, "BODY_SCALE", 1.0)                    # hệ số riêng của loài (cú có thân nhỏ hơn)
        x_scale = 32 * n * bs / (cols.max() - cols.min() + 1)
        octopus = self.species == "octopus"
        y_scale = x_scale if octopus else 38 * n * bs / (rows.max() - rows.min() + 1)
        idle_rows = np.flatnonzero(idle[:, :, 3].any(axis=1))
        idle_height = getattr(self.spr, "IDLE_HEIGHT", None)
        if idle_height is not None:
            y_scale = idle_height * n / (idle_rows[-1] - idle_rows[0] + 1)
        width, height = round(w * x_scale), round(h * y_scale)
        center = (cols.min() + cols.max() + 1) / 2
        canvas_width = max(w * n, 2 * math.ceil(max(center, w - center) * width / w))
        idle_bottom = idle_rows[-1] + 1
        # Khung sprite có thêm hàng trống trên/dưới để các động tác không bị cắt hay chạm mép.
        # Chiều cao "logic" của pet (va chạm, bong bóng thoại...) và vị trí chân vẫn tính như khung gốc.
        h0 = h - getattr(self.spr, "PAD_T", 0) - getattr(self.spr, "PAD_B", 0)
        baseline_logic = max((h0 + int(octopus)) * n, round(h0 * y_scale) + n) - n
        feet = round(idle_bottom * height / h)                 # đáy chân trong ảnh đã co giãn
        baseline = max(baseline_logic, feet + n)               # từ mép trên canvas tới mặt đất
        margin = height - feet + n                             # từ mặt đất tới mép dưới canvas (có dư 1 hàng)
        canvas_height = baseline + margin
        left = round(canvas_width / 2 - center * width / w)
        self.sprite_logic_h = baseline_logic + n               # chiều cao logic ban đầu của pet (= self.sh)
        self.sprite_baseline, self.sprite_margin = baseline, margin
        sit_pose = self.spr.ANIMS["sit"][0][0]
        sit_body = self.spr.draw(body_only=True, **(sit_pose | {"fat": self.fat_extra + sit_pose.get("fat", 0.0)}))
        sit_top = np.flatnonzero(sit_body.any(axis=1))[0]
        # Hạ điểm tựa vài pixel vào thân để tầng trên ngồi chạm lưng theo đúng tỉ lệ mới.
        self.sprite_ride_heights = ((idle_bottom - rows.min()) * height / h - 3.5 * n,
                                    (idle_bottom - sit_top) * height / h - 3.5 * n)

        idle_reference = getattr(self.spr, "IDLE_REFERENCE", None)
        if idle_reference:
            # khung đủ rộng cho cánh/tay giang hết cỡ (CANVAS_SPAN tính theo bề cao pet; mỗi loài một hệ số)
            canvas_width = max(canvas_width, round(getattr(self.spr, "CANVAS_SPAN", 2.0) * idle_height * n))
            self.sprite_canvas_w = canvas_width
            from reference_animation import build_reference_frames
            return build_reference_frames(ASSETS / idle_reference, self.species, self.spr.ANIMS,
                                          frames, (canvas_width, canvas_height), baseline,
                                          idle_height * n, self.fat_extra)

        def to_pix(arr, name):
            img = QtGui.QImage(arr.tobytes(), w, h, w * 4, QtGui.QImage.Format_RGBA8888).copy()
            if name == "curl":   # Quả bóng dùng tâm và bán kính theo lưới pixel gốc để xoay.
                return QtGui.QPixmap.fromImage(img.scaled(w * n, h * n, Qt.IgnoreAspectRatio, Qt.FastTransformation))
            bottom = idle_bottom
            if name in ("idle", "walk", "run"):
                bottom = np.flatnonzero(arr[:, :, 3].any(axis=1))[-1] + 1
            # Bù phần trong suốt dưới chân sau khi đổi kích thước.
            top = baseline - round(bottom * height / h)
            canvas = QtGui.QImage(canvas_width, canvas_height, QtGui.QImage.Format_ARGB32_Premultiplied)
            canvas.fill(Qt.transparent)
            painter = QtGui.QPainter(canvas)
            painter.drawImage(left, top, img.scaled(width, height, Qt.IgnoreAspectRatio, Qt.FastTransformation))
            painter.end()
            return QtGui.QPixmap.fromImage(canvas)

        return {name: [(to_pix(a, name), to_pix(b, name), d) for a, b, d in fr]
                for name, fr in frames.items()}

    def _set_fat_level(self, lv):
        self.fat_lv = lv
        self.fat_extra = FAT_EXTRA[lv]
        self.frames = self._build_frames(self.sp.get("eyes"))      # vẽ lại toàn bộ hình pet với thân to/nhỏ hơn
        self.frames_soft = self._build_frames() if self.sp.get("eyes") else None
        self.tinted = {}
        self.anim_name = ""

    def _check_fat(self, now):
        lv = level_for(self.st["weight"], self.fat_lv)
        if lv != self.fat_lv:
            up = lv > self.fat_lv
            self._set_fat_level(lv)
            self.say(random.choice(self.MSG["fat_up" if up else "fat_down"]), 5, priority=True,
                     sound="yawn" if up else "happy", ambient=True)
        if self.exercise_until and now >= self.exercise_until:
            self.exercise_until = 0.0
            self.say(random.choice(self.MSG["exercise_end"]), 4, priority=True, sound="happy", ambient=True)
            if self.state == "run" and self.on is not None:
                self._set("idle", 2.0)

    def tell_weight(self):
        self._wake_for()
        lv = self.fat_lv
        tail = ("Gọn gàng lắm!", "Mũm mĩm dễ thương nhỉ?", "Hơi tròn rồi... nhưng mà đáng yêu!",
                "Béo ú rồi... cho mình đi tập thể dục nhé!")[lv]
        self.say(f"Cân nặng của mình: {FAT_LABELS[lv]} (khoảng {int(self.st['weight'])}%). {tail}", 7, priority=True)

    def do_exercise(self):
        self._wake_for()
        if self.sp["lazy"] and random.random() < 0.75:
            self.say(random.choice(self.MSG["lazy_no"]), 3, priority=True, sound="yawn")
            return
        if self.on is None:
            return
        self.exercise_until = time.time() + 25
        self.climb_goal = None
        self.follow_until = 0
        self.dir = random.choice((-1, 1))
        self._set("run", 25)
        self.say(random.choice(self.MSG["exercise_go"]), 3, priority=True, sound="click")

    def feed(self):
        if self.state == "sleep":
            self.wake()
        if self.st["hunger"] > 95:
            self.say("No rồi, không ăn nổi nữa!", 3, priority=True)
            return
        self.st["hunger"] = clamp(self.st["hunger"] + 30, 0, 100)
        self.bump_anger(-25)
        self.st["happy"] = clamp(self.st["happy"] + 5, 0, 100)
        for _ in range(3):
            self.particles.append(dict(kind="fish", x=self.W / 2 + random.uniform(-25, 25) * self.u,
                                       y=self.H - self.pad - self.sh - 20 * self.u, vx=0,
                                       vy=random.uniform(40, 120), life=0.0, max=0.9))
        if self.on is not None:
            self._set("eat", 2.8)
        self.say(random.choice(self.MSG["feed"]), 3, priority=True, sound="eat")
        self.emit("heart", 2)
