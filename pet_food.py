"""Ăn uống, đói, béo lên và tập thể dục."""
import hashlib
import io
import zipfile

import numpy as np
from PIL import Image

from common import *  # noqa: F401,F403

CORE_ANIMS = frozenset({"idle", "walk", "run", "sit", "sleep", "fall", "jump", "look_l", "look_r", "fly", "surf"})
SPRITE_CACHE_VER = 1


class LazyFrames(dict):
    """Lưu danh sách animation dưới dạng dict: chỉ giữ QPixmap của các động tác hay dùng,
    các động tác ít dùng giữ dạng PNG nén trong RAM và tự giải phóng sau thời gian nhàn rỗi."""

    def __init__(self, specs, blobs=None, core=CORE_ANIMS, prebuilt=None):
        super().__init__()
        self._specs = specs
        self._blobs = blobs or {}
        self._core = set(core)
        self._last_used = {}
        now = time.monotonic()
        prebuilt = prebuilt or {}
        for name in specs:
            if name in prebuilt and (name in self._core or name not in self._blobs):
                super().__setitem__(name, prebuilt[name])
                self._last_used[name] = now
            else:
                super().__setitem__(name, None)

    def _decode(self, name):
        info = self._specs[name]
        w, h = info["w"], info["h"]
        sheet = QtGui.QImage.fromData(self._blobs[name], "PNG")
        if sheet.isNull() or w <= 0 or h <= 0:
            raise ValueError(f"Invalid cached sprite strip: {name}")
        n_uniq = max(1, sheet.width() // w)
        pixs = [QtGui.QPixmap.fromImage(sheet.copy(i * w, 0, w, h)) for i in range(n_uniq)]
        return [(pixs[oi], pixs[bi], dur) for oi, bi, dur in info["frames"]]

    def __getitem__(self, name):
        val = super().__getitem__(name)
        if val is None:
            val = self._decode(name)
            super().__setitem__(name, val)
        self._last_used[name] = time.monotonic()
        return val

    def get(self, name, default=None):
        if name not in self:
            return default
        return self[name]

    def items(self):
        return [(k, self[k]) for k in self.keys()]

    def values(self):
        return [self[k] for k in self.keys()]

    def cleanup_idle(self, cutoff_mono):
        if not self._blobs:
            return
        for name in list(self.keys()):
            if (name not in self._core and name in self._blobs
                    and super().__getitem__(name) is not None
                    and self._last_used.get(name, 0.0) < cutoff_mono):
                super().__setitem__(name, None)


def _pixmap_to_rgba(pm):
    im = pm.toImage().convertToFormat(QtGui.QImage.Format_RGBA8888)
    w, h, bpl = im.width(), im.height(), im.bytesPerLine()
    raw = im.constBits().asstring(h * bpl)
    return np.frombuffer(raw, np.uint8).reshape(h, bpl)[:, :w * 4].reshape(h, w, 4).copy()


def _pack_frames(built):
    specs = {}
    blobs = {}
    for name, fr_list in built.items():
        uniq_pms = []
        idx_by_key = {}
        entries = []
        for pm_o, pm_b, dur in fr_list:
            ko = pm_o.cacheKey()
            if ko not in idx_by_key:
                idx_by_key[ko] = len(uniq_pms)
                uniq_pms.append(pm_o)
            kb = pm_b.cacheKey()
            if kb not in idx_by_key:
                idx_by_key[kb] = len(uniq_pms)
                uniq_pms.append(pm_b)
            entries.append([idx_by_key[ko], idx_by_key[kb], dur])
        arrays = [_pixmap_to_rgba(pm) for pm in uniq_pms]
        h, w, _ = arrays[0].shape
        strip = np.hstack(arrays) if len(arrays) > 1 else arrays[0]
        bio = io.BytesIO()
        Image.fromarray(strip, "RGBA").save(bio, "PNG", compress_level=1)
        specs[name] = {"w": w, "h": h, "frames": entries}
        blobs[name] = bio.getvalue()
    return specs, blobs


def _sprite_cache_sig(species, n, fat_lv, default_eyes, spr):
    h = hashlib.sha256()
    h.update(f"v{SPRITE_CACHE_VER}:{species}:{n}:{fat_lv}:{default_eyes or 'soft'}:{FROZEN}".encode())
    files = [Path(__file__), Path(spr.__file__)]
    if FROZEN:
        files.append(Path(sys.executable))
    if getattr(spr, "IDLE_REFERENCE", None):
        for fname in ("pet_rig.py", "rig_poses.py", "rig_build.py"):
            p = Path(__file__).resolve().parent / fname
            if p.exists():
                files.append(p)
        rig_dir = ASSETS / "rig" / species
        if rig_dir.exists():
            files.extend(sorted(p for p in rig_dir.iterdir() if p.is_file()))
    for p in files:
        try:
            st = p.stat()
            h.update(f"|{p.name}:{st.st_size}:{st.st_mtime_ns}".encode())
        except OSError:
            pass
    return h.hexdigest()[:16]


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
        eyes_key = default_eyes or "soft"
        cache_dir = DATA / "cache"
        cache_path = cache_dir / f"{self.species}_n{n}_f{self.fat_lv}_{eyes_key}.zip"
        sig = None
        if not TEST_MODE:
            sig = _sprite_cache_sig(self.species, n, self.fat_lv, default_eyes, self.spr)
            try:
                if cache_path.exists():
                    with zipfile.ZipFile(cache_path, "r") as zf:
                        meta = json.loads(zf.read("meta.json").decode("utf-8"))
                        if meta.get("sig") == sig:
                            metrics = meta["metrics"]
                            self.sprite_logic_h = metrics["sprite_logic_h"]
                            self.sprite_baseline = metrics["sprite_baseline"]
                            self.sprite_margin = metrics["sprite_margin"]
                            self.sprite_ride_heights = tuple(metrics["sprite_ride_heights"])
                            if "sprite_canvas_w" in metrics:
                                self.sprite_canvas_w = metrics["sprite_canvas_w"]
                            specs = meta["anims"]
                            blobs = {name: zf.read(f"{name}.png") for name in specs}
                            return LazyFrames(specs, blobs)
            except Exception:
                pass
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
            built = build_reference_frames(ASSETS / idle_reference, self.species, self.spr.ANIMS,
                                           frames, (canvas_width, canvas_height), baseline,
                                           idle_height * n, self.fat_extra)
        else:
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

            built = {}
            for name, fr in frames.items():
                lst = []
                for a, b, d in fr:
                    pa = to_pix(a, name)
                    pb = pa if (b is a or np.array_equal(a, b)) else to_pix(b, name)
                    lst.append((pa, pb, d))
                built[name] = lst

        if TEST_MODE:
            specs = {name: {"w": 0, "h": 0, "frames": []} for name in built}
            return LazyFrames(specs, prebuilt=built)

        specs, blobs = _pack_frames(built)
        try:
            cache_dir.mkdir(parents=True, exist_ok=True)
            metrics = {
                "sprite_logic_h": self.sprite_logic_h,
                "sprite_baseline": self.sprite_baseline,
                "sprite_margin": self.sprite_margin,
                "sprite_ride_heights": list(self.sprite_ride_heights),
            }
            if hasattr(self, "sprite_canvas_w"):
                metrics["sprite_canvas_w"] = self.sprite_canvas_w
            tmp = cache_path.with_suffix(".zip.tmp")
            with zipfile.ZipFile(tmp, "w", compression=zipfile.ZIP_STORED) as zf:
                zf.writestr("meta.json", json.dumps({"sig": sig, "metrics": metrics, "anims": specs}))
                for name, blob in blobs.items():
                    zf.writestr(f"{name}.png", blob)
            tmp.replace(cache_path)
            zips = sorted(cache_dir.glob("*.zip"), key=lambda p: p.stat().st_mtime)
            for old in zips[:-16]:
                old.unlink(missing_ok=True)
        except Exception:
            pass
        return LazyFrames(specs, blobs, prebuilt=built)

    def _set_fat_level(self, lv):
        self.fat_lv = lv
        self.fat_extra = FAT_EXTRA[lv]
        self.frames = self._build_frames(self.sp.get("eyes"))      # vẽ lại toàn bộ hình pet với thân to/nhỏ hơn
        self.frames_soft = None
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
