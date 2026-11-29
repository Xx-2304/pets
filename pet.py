"""Chim cánh cụt desktop pet và các bạn: lớp Pet (vòng lặp, vật lý, AI, vẽ) và hàm main().

Các nhóm tính năng nằm trong các module pet_*.py dưới dạng mixin."""
from common import *  # noqa: F401,F403
from owner_play import OwnerPlay
from desktop_weather import DesktopWeather
from pet_life import DREAM_COUNT, Habits, paint_dream
from reading_list import ReadingList
from pet_fly import FlyMixin
from pet_water import WaterMixin
from pet_ledger import LedgerMixin
from pet_mood import MoodMixin
from pet_food import FoodMixin
from pet_games import GamesMixin
from pet_apps import AppsMixin
from pet_climb import ClimbMixin
from pet_assist import AssistMixin
from pet_menu import MenuMixin


class Pet(FlyMixin, WaterMixin, LedgerMixin, MoodMixin, FoodMixin, GamesMixin, AppsMixin, ClimbMixin, AssistMixin, MenuMixin, QtWidgets.QWidget):
    def __init__(self, app, species="penguin", main=None):
        super().__init__()
        self.app = app
        self.species = species
        self.sp = SPECIES[species]
        self.main = main                     # pet chính (chỉ có ở bạn đồng hành)
        self.companion = main is not None
        self.spr = SPRITES[species]
        self.MSG = MSGS[species]
        self.SOUNDS = SOUNDSETS[species]
        self.settings_file = SETTING_FILES[species]
        self.state_file = STATE_FILES[species]
        self.cfg = load_json(self.settings_file, COMP_SETTINGS.get(species, DEFAULT_SETTINGS))
        self.st = load_json(self.state_file, COMP_STATES.get(species, DEFAULT_STATE))
        self.habits = Habits(self.st)
        self.next_habit = time.monotonic() + 90
        self.wait_after_slide = False
        self.dream_at = None
        self.dream_image = random.randrange(DREAM_COUNT)
        self.dream_touch_at = None
        self.can_fly = self.sp["fly"]
        self.fly_goal = None
        self.hub = main if main is not None else self        # pet chính: giữ dữ liệu dùng chung (nhắc việc, thông báo)
        self.reminders = assistant.Reminders(DATA / "reminders.json") if main is None else None
        self.notice_hist = deque(maxlen=30)
        self.notice_queue = deque(maxlen=20)
        self.notice_mute_until = 0.0
        self.last_notice_say = 0.0
        self.nag = []
        self.anger_soft = False
        self.frames_soft = None
        self.tinted = {}
        self.tantrum_at = 0.0
        self.next_outburst = time.time() + 60
        self.last_steam = 0.0
        self.sink = 0.0            # độ chìm của thân khi ngụp lặn (0 nổi, 1 chìm hẳn)
        self.pool_lv = 0.0         # độ lớn của vũng nước dưới chân (0..1)
        self.water_flow = 0.0
        self.dive = None           # trạng thái đang lặn: dict(goal_x, t, hold, ink...)
        self.wet_until = 0.0
        self.last_drip = 0.0
        self.coin_next = time.time() + random.uniform(30, 60)
        self.chain = 0             # số bước di chuyển xen kẽ (đi bộ -> ngụp lặn -> đi bộ ...) còn lại
        self.chain_dir = 1
        self.chain_mode = "walk"
        self.hang_on = None        # đang bị cú gắp bay cùng (bám dưới chân cú)
        self.surf = None           # bạch tuộc đang lướt nửa người trên mặt nước
        self.last_app = None       # ứng dụng / trang web đang dùng (để phản ứng khi vừa chuyển sang)
        self.ledger = ledger.Ledger(DATA / "expenses.json") if main is None else None     # sổ chi tiêu (do bạch tuộc giữ)
        self._apply_offline_decay()

        self.setWindowFlags(Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint | Qt.Tool
                            | Qt.WindowDoesNotAcceptFocus | Qt.NoDropShadowWindowHint)
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setAttribute(Qt.WA_ShowWithoutActivating)

        # trạng thái vật lý / hành vi
        self.segs = []
        self.walls = []
        self.wall_key = None
        self.drop_key = None
        self.climb_side = -1
        self.climb_dir = -1
        self.climb_pause = 0.0
        self.climb_goal = None
        self.on = None          # key của bề mặt đang đứng (None = đang trên không)
        self.on_left = 0
        self.vx = self.vy = 0.0
        self.dir = 1
        self.state = "fall"
        self.state_t = 0.0
        self.squash = 0.0
        self.support_lean = 0.0
        self.t = 0.0
        self.blink_next = time.time() + random.uniform(2, 5)
        self.blink_until = 0.0
        self.follow_until = 0.0
        self.last_jump_try = 0.0
        self.auto_sleep = False
        self.hidden_by_user = False
        self.auto_hidden = False
        self.anim_name = "idle"
        self.anim_t = 0.0
        self.face = 1           # hướng mặt: 1 phải, -1 trái
        self.look_dir = 1
        self.thrown = False
        self.shaken = False
        self.hover = False
        self.hover_t = 0.0
        self.pet_cd = 0.0
        self.cursor_prev = None
        self.startle_cd = 0.0
        self.click_times = deque(maxlen=8)
        self.shake_dir = 0
        self.shake_lastx = 0
        self.shake_revs = deque(maxlen=12)
        self.known_wins = None
        self.win_keys = set()
        self.pending_jump = None
        self.last_newwin = 0.0
        self.last_winlost = 0.0
        self.last_winmove = 0.0
        self.last_wincount = 0.0
        self.last_copy = 0.0
        self.last_late = 0.0
        self.prev_idle = 0.0
        self.next_chat = time.time() + random.uniform(60, 120)
        self.joke_pending = None
        self.icons = []
        self.errand = None
        self.ball = None
        self.ballwin = None
        self.foods = []
        self.meals = []
        self.exercise_until = 0.0
        self.after_eat = None
        self.hyper_until = 0.0
        self.coma_until = 0.0
        self.focus_until = 0.0
        self.drool_t = 0.0
        self.last_beg = time.time()
        self.last_hangry = 0.0
        self.meal_slot = {}
        self.ball_cursor = None
        self.seek = None
        self.last_bye = 0.0
        self.win_labels = {}
        self.fx = []
        self.last_icon_talk = 0.0
        self.last_perch_talk = 0.0
        self.roll_ang = 0.0         # góc xoay khi đang lăn (độ)
        self.roll_dur = 4.0
        self.roll_quiet = False     # lăn để di chuyển (không nói gì khi bắt đầu)
        self.roll_cd = 0.0         # chống nảy liên tục: mốc thời gian được phép nảy tiếp
        self.roll_puff_t = 0.0      # nhịp nhả khói khi lăn
        self.slide_v = 0.0          # vận tốc đầu khi trượt băng (cánh cụt)
        self.slide_total = 2.0
        self.slide_fx_t = 0.0
        self.slide_elapsed = 0.0
        self.wing_fx_t = 0.0        # nhịp rắc lá / mây nhỏ khi cú vỗ cánh
        self.takeoff_until = 0.0    # cú đang trong pha cất cánh (xoè cánh dần) tới lúc này thì chuyển sang vỗ cánh bay
        self.burst_t = 0.0          # nhịp vạch gió / lá / chấm sáng khi cất cánh, hạ cánh, dang cánh
        self.roll_plat = None      # (x0, x1) của mặt phẳng đang lăn, để khi nảy trên không không văng khỏi mép
        self.ball_owner = None      # bóng chung: pet kia quản lý quả bóng, mình chỉ đá
        self.goto = None            # đi tới toạ độ x do cảnh 'hai bạn chơi' điều khiển
        self.social = False         # đang diễn cảnh với bạn: không tự chọn việc khác
        self.ride_on = None         # đang ngồi trên đầu bạn
        self.ride_dx = 0.0
        self.tower_compression = 0.0
        self.tower_balance = None
        self.friends = None
        self.friend = None

        # hiệu ứng
        self.particles = []
        self.bubbles = deque()
        self.cur_bubble = None
        self.cur_bubble_t = 0.0
        self.zzz_t = 0.0

        # kéo thả
        self.dragging = False
        self.guide_pressed = False
        self.drag_off = (0, 0)
        self.drag_start = (0, 0)
        self.drag_hist = deque(maxlen=6)

        # công cụ
        self.timers = []          # (end_ts, label)
        self.pomo = None
        if not self.companion:
            self.command_history = deque(maxlen=20)
            self.owner_play = OwnerPlay(self)
            self.desktop_weather = DesktopWeather(self)
            self.reading_list = ReadingList(DATA / "reading_list.json")
            self.last_browser_window = None
        self.sw_start = None
        self.next_remind = {}
        self._schedule_reminders()
        self.last_alert = {}
        self.cpu_hi = 0
        self.last_plugged = None
        self.net_ok = True
        self.last_net_ok = True
        self.temp_c = None
        self.last_cat = None
        self.last_react = 0.0
        self.last_chime_hour = datetime.now().hour
        self.last_hint = time.time()
        self.slow_n = 0

        self.fat_lv = level_for(self.st.get("weight", 0.0))
        self.fat_extra = FAT_EXTRA[self.fat_lv]
        self._last_pos = None
        self._last_visual_key = None
        self._tick_cursor = None
        self._main_ms = 33
        self._surf_ms = 250
        self._user_idle_s = 0.0
        self.load_sprites()
        self.refresh_icons()
        self.refresh_segments()
        g = QtWidgets.QApplication.primaryScreen().availableGeometry()
        self.px = g.center().x() + START_DX[self.species]
        self.y = g.top() - self.sh  # thả từ trên xuống
        self.last = time.time()

        self.t_main = QtCore.QTimer(self, timeout=self.tick, interval=33)
        self.t_surf = QtCore.QTimer(self, timeout=self._refresh_segments_if_visible, interval=250)
        self.t_slow = QtCore.QTimer(self, timeout=self.slow_tick, interval=1000)
        self.t_main.start()
        self.t_surf.start()
        self.t_slow.start()

        self.tray = None
        self.hk = None
        self.watcher = None
        if not self.companion and not TEST_MODE:
            self._setup_tray()
            self.hk = HotkeyThread({1: self.cfg["hotkey"], 2: self.cfg["ask_hotkey"], 3: self.cfg.get("panel_hotkey", "ctrl+alt+m")}, self)
            self.hk.pressed.connect(self.on_hotkey)
            self.hk.failed.connect(self.on_hotkey_failed)
            self.hk.start()
            self.app.clipboard().dataChanged.connect(self.on_copy)
            self.watcher = assistant.NoticeWatcher()
            self.watcher.notice.connect(self._route_notice)
            self.watcher.status.connect(self._notice_status)
            self.watcher.start()
            threading.Thread(target=self._net_thread, daemon=True).start()
            threading.Thread(target=self._temp_thread, daemon=True).start()
        self._place()
        self.show()
        if not self.companion:
            self.greet()

    # ------------------------------------------------------------------ sprite / kích thước
    def load_sprites(self):
        scr = QtWidgets.QApplication.primaryScreen()
        self.dpi = max(1.0, scr.logicalDotsPerInch() / 96.0)
        want = BASE_H * self.cfg["size"] * self.dpi
        logic_h = self.spr.H - getattr(self.spr, "PAD_T", 0) - getattr(self.spr, "PAD_B", 0)   # bỏ phần hàng trống đệm thêm
        self.n = max(2, round(want / logic_h))   # hệ số phóng to nguyên -> pixel luôn sắc nét
        n = self.n
        # sw = bề rộng "logic" của pet (dùng cho va chạm, tường, bóng...). Khung vẽ rộng hơn để chừa chỗ cho pet béo.
        self.sw = 48 * n
        self.u = n / 3.0

        self.frames = self._build_frames(self.sp.get("eyes"))
        self.frames_soft = None       # dựng lười khi hết giận (anger < 22) để giảm RAM và thời gian mở app
        self.sh = self.sprite_logic_h               # chiều cao logic của pet (không tính hàng trống đệm quanh khung)
        self.tinted = {}
        self._last_pos = None
        self._last_visual_key = None
        self.pad = int(16 * self.dpi)
        self.W = int(max(self.sw + 90 * self.dpi, 340 * self.dpi, self.spr.W * n * 1.2,
                         getattr(self, "sprite_canvas_w", 0) + 4 * n))      # cửa sổ không hẹp hơn khung vẽ (tay giang rộng)
        self.bubble_room = int(140 * self.dpi)
        self.H = self.sh + self.bubble_room + self.pad
        self.resize(self.W, self.H)

    def _active_frames(self):
        if self.sp.get("eyes") and self.anger < 22:
            if self.frames_soft is None:
                self.frames_soft = self._build_frames()
            return self.frames_soft
        return self.frames

    def _place(self):
        pos = (int(self.px - self.W / 2), int(self.y - (self.H - self.pad)))
        if pos != self._last_pos:
            self._last_pos = pos
            self.move(*pos)

    def _refresh_segments_if_visible(self):
        if self.hidden_by_user or self.auto_hidden:
            return
        self.refresh_segments()

    # ------------------------------------------------------------------ bề mặt (cửa sổ + sàn)
    def refresh_segments(self):
        scr = QtWidgets.QApplication.screens()
        vleft = min(s.geometry().left() for s in scr)
        vright = max(s.geometry().right() for s in scr) + 1
        vtop = min(s.geometry().top() for s in scr)
        vbottom = max(s.geometry().bottom() for s in scr) + 1
        self.vbounds = (vleft, vtop, vright, vbottom)

        segs = []
        walls = []
        u_ = self.u
        screens = [s.geometry() for s in scr]
        for i, s in enumerate(scr):
            g = s.availableGeometry()
            segs.append(Seg(g.bottom() + 1, g.left(), g.right() + 1, ("g", i), 0))
            top_lim = g.top() + self.sh + 20 * u_
            if g.left() == vleft:
                walls.append(Wall(g.left(), top_lim, g.bottom() + 1, +1, ("s", "L", i), None, False))
            if g.right() + 1 == vright:
                walls.append(Wall(g.right() + 1, top_lim, g.bottom() + 1, -1, ("s", "R", i), None, False))

        wins = None
        if self.cfg["walk_on_windows"]:
            wins = winutil.visible_windows()
            self._note_windows(wins)
            for idx, (hwnd, l, t, r, b) in enumerate(wins):
                if t < vtop + self.sh * 0.9:
                    continue
                free = [(l, r)]
                for (_, l2, t2, r2, b2) in wins[:idx]:
                    if t2 <= t < b2:
                        nf = []
                        for a, c in free:
                            if r2 <= a or l2 >= c:
                                nf.append((a, c))
                            else:
                                if l2 > a:
                                    nf.append((a, l2))
                                if r2 < c:
                                    nf.append((r2, c))
                        free = nf
                for a, c in free:
                    spans = sorted((max(a, g.left()), min(c, g.right() + 1)) for g in screens
                                   if g.top() + self.sh * 0.9 <= t <= g.bottom() and max(a, g.left()) < min(c, g.right() + 1))
                    merged = []
                    for left, right in spans:
                        if merged and left <= merged[-1][1]:
                            merged[-1] = (merged[-1][0], max(right, merged[-1][1]))
                        else:
                            merged.append((left, right))
                    for left, right in merged:
                        if right - left >= self.sw * 0.6:
                            segs.append(Seg(t, left + 8, right - 8, hwnd, l))
                if self.cfg["climb"]:
                    for side, wx in ((-1, l), (+1, r)):
                        freey = [(t, b)]
                        for (_, l2, t2, r2, b2) in wins[:idx]:     # phần bị cửa sổ khác che thì không bám được
                            if l2 <= wx < r2:
                                freey = subtract_interval(freey, t2, b2)
                        # đáy tường không thấp hơn mặt sàn (taskbar) của màn hình chứa mép này
                        gy = next((sc.availableGeometry().bottom() + 1 for sc in scr
                                   if sc.availableGeometry().left() <= wx <= sc.availableGeometry().right() + 1),
                                  vbottom)
                        for ya, yb in freey:
                            yb = min(yb, gy)
                            if yb - ya >= 60 * u_ and vleft + 6 < wx < vright - 6:
                                walls.append(Wall(wx, ya, yb, side, (hwnd, side), hwnd, ya == t))
        if self.cfg["desktop_icons"] and self.icons:
            if wins is None:
                wins = winutil.visible_windows()
            half = self.sw * 0.3
            for ic in self.icons:
                cx = (ic["bx0"] + ic["bx1"]) / 2
                cy = (ic["iy0"] + ic["iy1"]) / 2
                if ic["iy0"] < vtop + self.sh * 0.9:
                    continue
                if any(l <= cx <= r and t <= cy <= b for (_, l, t, r, b) in wins):   # biểu tượng bị cửa sổ che
                    continue
                bite = getattr(self.hub, "shortcut_bite_effects", {}).get(ic["name"])
                top = ic["iy0"]
                if bite is not None and not bite.break_pending:
                    top += bite.depth_at(self.px if cx - half <= self.px <= cx + half else cx)
                segs.append(Seg(top, cx - half, cx + half, ("i", ic["name"]), cx))
        self.walls = walls if self.cfg["climb"] else []
        self.segs = segs
        if self.pending_jump is not None:
            hw, self.pending_jump = self.pending_jump, None
            if self.state in ("idle", "walk", "sit", "look") and self.on is not None:
                cand = [c for c in self._reachable(self._seg_here()) if c.key == hw]
                if cand:
                    self._jump_to(cand[0])
                elif self.sp.get("swim"):                           # cửa sổ mới ở xa: lặn tới xem
                    tg = next((q for q in self.segs if q.key == hw), None)
                    if tg is not None:
                        self.dive_to((tg.x0 + tg.x1) / 2, target=tg, quiet=True)
                elif self.can_fly:                                  # cú: bay tới cửa sổ đó
                    tg = next((q for q in self.segs if q.key == hw), None)
                    if tg is not None:
                        self.start_fly(dict(x=(tg.x0 + tg.x1) / 2, key=hw, y=None, tol=16, until=time.time() + 14,
                                            finished=False, done=False))

    def _seg_here(self):
        if self.on is None:
            return None
        for s in self.segs:
            if s.key == self.on:
                x = self.px + self._support_shift(s)
                if s.x0 - 2 <= x <= s.x1 + 2:
                    return s
        return None

    def _support_shift(self, seg):
        moving = isinstance(seg.key, int) or (isinstance(seg.key, tuple) and seg.key[0] == "i")
        return seg.left - self.on_left if moving else 0

    def landing_near(self, x, y, *, ground_only=False):
        places = []
        for seg in self.segs:
            ground = isinstance(seg.key, tuple) and seg.key[0] == "g"
            if (ground_only and not ground) or seg.x1 - seg.x0 < 2 * self.sw / 3:
                continue
            margin = min(self.sw * 0.4 + 3, (seg.x1 - seg.x0) / 2)
            tx = clamp(x, seg.x0 + margin, seg.x1 - margin)
            places.append((abs(x - tx) + abs(y - seg.y) * 0.65, seg, tx))
        return min(places, key=lambda place: place[0])[1:] if places else (None, x)

    def _follow_support(self, seg):
        dx = self._support_shift(seg)
        if isinstance(seg.key, int) and not self.dragging and not self.social:
            displacement = dx + (seg.y - self.y) * .18
            if abs(displacement) > 2:
                self.support_lean = clamp(displacement / max(self.u, .1) * .18, -12, 12)
        self.px += dx
        self.on_left = seg.left
        self.y = seg.y
        return dx

    def _step_blink(self, now):
        if now >= self.blink_next:
            self.blink_until = now + 0.14
            self.blink_next = now + random.uniform(2.5, 6)

    def _visual_key(self, now):
        if self.particles:
            return None
        if self.state in ("happy", "play", "fly", "roll", "dive_in", "swim", "dive_out", "surf"):
            return None
        if (self.tower_balance is not None or abs(self.support_lean) > 0.15
                or self.tower_compression > 0.001 or self.squash > 0.01):
            return None
        if self.pool_lv > 0 or self.sink > 0:
            return None
        if self.state == "sleep" and self.dream_at is not None and self.cur_bubble is None and not self.focus_quiet:
            if 0 <= self.t - self.dream_at < 8.1:
                return None
        guide = self.hub.owner_play.guide
        if guide.hold_progress(self) is not None:
            return None
        snack = getattr(self, "shortcut_snack", None)
        if snack and self.on == ("i", snack.get("name")):
            return None
        recoil = now - getattr(self, "shortcut_recoil_at", 0)
        chew = now - getattr(self, "shortcut_chew_at", 0)
        if (-0.35 < recoil < 0.35) or (self.state == "eat" and 0 <= chew < 2.85):
            return None
        name = self.cur_anim()
        frames = self._active_frames()[name]
        total = sum(f[2] for f in frames)
        tt = (0.0 if name != self.anim_name else self.anim_t) % total
        frame_idx = len(frames) - 1
        for idx, f in enumerate(frames):
            if tt < f[2]:
                frame_idx = idx
                break
            tt -= f[2]
        blink = name != "surf" and now < self.blink_until
        hot = bool(self.sp["temper"] and self.anger >= 75)
        dream_step = int(self.t * 5) if (self.species == "octopus" and self.state == "sleep") else -1
        soft = self.sp.get("eyes") is not None and self.anger < 22
        return (
            name, frame_idx, blink, soft, hot, dream_step,
            self.face, self.state == "peek", self.cfg["opacity"],
            self.cur_bubble, guide.pet is self,
            getattr(self, "meetup_mark_until", 0) > now,
        )

    def _set_tick_rates(self, main_ms, surf_ms):
        if TEST_MODE or not hasattr(self, "t_main"):
            return
        if main_ms != self._main_ms:
            self._main_ms = main_ms
            self.t_main.setInterval(main_ms)
        if surf_ms != self._surf_ms:
            self._surf_ms = surf_ms
            self.t_surf.setInterval(surf_ms)

    def _is_resting(self):
        return (
            self.on is not None
            and self.state in ("sleep", "idle", "sit", "look", "think")
            and not self.particles
            and not self.dragging
            and not self.hover
            and not self.foods
            and self.ball is None
            and not self.errand
            and not self.goto
            and self.hang_on is None
            and self.ride_on is None
            and not self.social
            and self.tower_balance is None
            and abs(self.support_lean) <= 0.15
            and self.tower_compression <= 0.001
            and self.squash <= 0.01
            and self.pool_lv <= 0
            and self.sink <= 0
            and not self.hub.owner_play.guide.controls(self)
            and not (self.state == "sleep" and self.dream_at is not None and self.cur_bubble is None
                     and not self.focus_quiet and 0 <= self.t - self.dream_at < 8.1)
            and not getattr(self, "shortcut_snack", None)
        )

    # ------------------------------------------------------------------ vòng lặp chính
    def tick(self):
        now = time.time()
        hidden = self.hidden_by_user or self.auto_hidden
        resting = self._is_resting()
        dt = clamp(now - self.last, 0.001, 0.30 if (hidden or resting) else 0.05)
        self.last = now
        self.t += dt
        self.anim_t += dt
        self._tick_cursor = None
        if self.state not in ("dive_in", "swim", "dive_out", "surf"):       # hết lặn thì vũng nước tan dần
            self.sink = 0.0
            if self.pool_lv > 0:
                self.pool_lv = max(0.0, self.pool_lv - 2.5 * dt)
        if not hidden and self.wet_until:                                    # người đang ướt: nhỏ giọt
            if now > self.wet_until:
                self.wet_until = 0.0
            elif now - self.last_drip > 0.32:
                self.last_drip = now
                self.particles.append(dict(kind="drop", x=self.W / 2 + random.uniform(-0.3, 0.3) * self.sw,
                                           y=self.H - self.pad - self.sh * random.uniform(0.5, 0.9),
                                           vx=random.uniform(-12, 12) * self.u, vy=random.uniform(10, 50) * self.u,
                                           life=0.0, max=random.uniform(0.5, 0.8)))
        if self.state == "climb":
            self._climb(dt)
        elif self.state == "fly":
            self._fly(dt)
        elif self.state in ("dive_in", "swim", "dive_out"):
            self._dive(dt)
        elif self.state == "surf":
            self._surf(dt)
        elif self.hang_on is not None and self.state != "drag":
            self._hang_follow(dt)
        elif self.ride_on is not None and self.state != "drag":
            self._ride_follow(dt)
        elif self.state != "drag":
            if not hidden:
                self._mouse_ai(dt)
            self._ai(dt)
            self._physics(dt)
        self.squash *= max(0.0, 1.0 - 9.0 * dt)
        self.support_lean *= max(0.0, 1.0 - 6.0 * dt)
        self.tower_compression = max(0.0, self.tower_compression - 0.42 * dt)
        self._errand_tick()
        self._ball_tick(dt)
        self._shortcut_snack_tick(now)
        if self is self.hub:
            self._shortcut_rescue_tick()
        self._food_tick(dt)
        self._beg_tick(dt)
        self._seek_tick()
        if hidden:
            self._update_bubble(dt)
            self._last_visual_key = None
            self._set_tick_rates(250, 1000)
            return
        self._wing_fx(dt)
        self._burst_fx(dt)
        self._update_particles(dt)
        self._update_bubble(dt)
        if self.state == "sleep":
            self.zzz_t -= dt
            if self.zzz_t <= 0:
                self.emit("z")
                self.zzz_t = 1.4
        self._step_blink(now)
        self._place()
        vkey = self._visual_key(now)
        if vkey is None or vkey != self._last_visual_key:
            self._last_visual_key = vkey
            self.update()
        if resting and self._is_resting():
            if self.state == "sleep" or self._user_idle_s > 20:
                self._set_tick_rates(100, 750)
            else:
                self._set_tick_rates(66, 250)
        else:
            self._set_tick_rates(33, 250)
        self._tick_cursor = None

    # ------------------------------------------------------------------ bay (cú)

    def start_goto(self, x, run=False, tol=14.0, timeout=14.0):
        """Đi/chạy tới toạ độ x (px). Trả về dict theo dõi: g['finished'], g['done']; g['x'] sửa được khi đang đi."""
        g = dict(x=float(x), run=run, tol=float(tol), until=time.time() + timeout, finished=False, done=False)
        if self.can_fly and self.on is not None and abs(x - self.px) > 300 * self.u:     # xa thì cú bay tới
            g["key"] = self.on
            g["y"] = None
            g["until"] = time.time() + 16
            self.start_fly(g)
            return g
        if (self.sp.get("swim") and self.on is not None and abs(x - self.px) > 300 * self.u and random.random() < 0.5
                and self.state not in ("dive_in", "swim", "dive_out")):        # đi xa: một nửa số lần chui qua nước
            d = self.dive_to(x, hold=False, max_t=12, quiet=True)
            if d is not None:
                d["link"] = g
                g["until"] = time.time() + 20
                return g
        if (self.species == "penguin" and self.on is not None and self.cfg.get("slide", True)
                and self.state not in ("slide", "climb", "drag") and abs(x - self.px) > 220 * self.u
                and random.random() < 0.5):
            self.start_slide(dur=min(6.0, abs(x - self.px) / (200 * self.u * self.cfg["speed"]) + 1.2),
                             v0=300 * self.cfg["speed"], direction=1 if x > self.px else -1, goto=g, quiet=True)
            if self.state == "slide":
                return g                                           # đi xa thì cánh cụt nằm sấp trượt tới
        if (self.species == "pig" and self.on is not None and self.state not in ("curl", "roll", "climb", "drag")
                and abs(x - self.px) > 220 * self.u and random.random() < 0.5):
            self.roll(dur=min(7.0, abs(x - self.px) / (190 * self.u * self.cfg["speed"]) + 1.5),
                      direction=1 if x > self.px else -1, goto=g, quiet=True)      # đi xa thì heo lăn tới
            if self.state in ("curl", "roll"):
                return g
        self.goto = g
        self.dir = self.face = 1 if x > self.px else -1
        if self.on is not None:
            self._set("run" if run else "walk", 6.0)
        return g

    _EDGE = {}

    @staticmethod
    def _edge_profile(owner, anim, top, flip):
        """Đường viền trên (top=True) hoặc dưới của sprite theo từng cột, đơn vị pixel sprite, so với đáy khung (âm = lên trên)."""
        key = (owner.species, anim, top, flip, owner.n, owner.fat_lv)
        prof = Pet._EDGE.get(key)
        if prof is None:
            img = owner.frames[anim][0][0].toImage()
            n = owner.n
            w = img.width() // n
            h = (img.height() - (owner.sprite_margin - n)) // n      # đo từ mặt đất (không tính phần dư dưới chân)
            prof = {}
            for x in range(w):
                ys = [y for y in range(h) if (img.pixel(x * n + n // 2, y * n + n // 2) >> 24) & 255 > 40]
                if ys:
                    cx = x - w // 2
                    prof[-cx if flip else cx] = (min(ys) - h) if top else (max(ys) + 1 - h)
            Pet._EDGE[key] = prof
        return prof

    def _back_fit(self, r, ox):
        """Độ dời dọc (đơn vị sprite, âm = lên) để mình ngồi tựa đúng lên lưng `r` mà không đè lên hình của r và không lơ lửng:
        đáy của mình chạm đúng chỗ cao nhất của r bên dưới."""
        try:
            flip = r.face < 0 and r.cur_anim() == "slide"
            tc = Pet._edge_profile(r, r.cur_anim(), True, flip)
            br = Pet._edge_profile(self, "sit", False, False)
        except Exception:
            return None
        best = None
        for x, t in tc.items():
            b = br.get(x - ox)
            if b is not None:
                v = t - b
                best = v if best is None else min(best, v)
        return best

    def _ride_height(self):
        low = self.state in ("sit", "sleep", "beg", "stuffed")
        standing, sitting = self.sprite_ride_heights
        return (sitting if low else standing) * (1 - self.tower_compression)

    def _tower_lean(self):
        if self.tower_balance is None:
            return 0.0
        started, duration, degrees = self.tower_balance
        progress = clamp((time.monotonic() - started) / duration, 0.0, 1.0)
        for start, end, before, after in ((0.0, 0.36, 0.0, 1.0), (0.36, 0.72, 1.0, -0.26), (0.72, 1.0, -0.26, 0.0)):
            if progress <= end:
                phase = (progress - start) / (end - start)
                eased = (1 - math.cos(math.pi * phase)) * 0.5
                return degrees * (before + (after - before) * eased)

    def _ride_follow(self, dt):
        """Đang ngồi trên đầu bạn: bám theo vị trí của bạn."""
        r = self.ride_on
        self.px = r.px + self.ride_dx
        fit = None
        if r.state in ("slide", "curl", "roll"):                # cõng trên lưng cánh cụt trượt / quả bóng heo: khớp theo hình thật
            ox = -r.face * 6 if r.state == "slide" else 0
            fit = self._back_fit(r, ox)
        if fit is not None:
            self.px = r.px + ox * r.n
            self.y = r.y + (fit + (1 if r.state == "slide" else 2)) * r.n     # lún nhẹ vào lưng để chân chạm thật, không hở
        else:
            height = r._ride_height()
            angle = math.radians(r._tower_lean())
            self.px += height * math.sin(angle)
            self.y = r.y - height * math.cos(angle) + r.sink * r.sh * 0.92
        self.on, self.on_left = r.on, r.on_left
        self.vx = self.vy = 0.0
        self.face = r.face
        self.state_t -= dt
        if self.state_t <= 0:
            self._set("sit", 3.0)

    def save_cfg(self):
        save_json(self.settings_file, self.cfg)

    def save_all(self):
        self.st["last_seen"] = time.time()
        save_json(self.state_file, self.st)
        save_json(self.settings_file, self.cfg)

    def _set(self, state, dur=0.0):
        if state != self.state:
            if state == "sleep":
                self.dream_image = (self.dream_image + random.randrange(1, DREAM_COUNT)) % DREAM_COUNT
                self.dream_at = self.t + 5
                self.dream_touch_at = None
            elif self.state == "sleep":
                self.dream_at = None
        self.state = state
        self.state_t = dur
        self.quirk = None                                           # đổi trạng thái thì thôi biến thể động tác (xem _quirk)
        if state not in ("sleep", "idle", "sit", "look", "think"):
            self._set_tick_rates(33, 250)

    def _quirk(self, anim, state, dur):
        """Vào trạng thái `state` nhưng vẽ bằng động tác riêng `anim` (ngủ gật, đếm xu...): các trạng thái
        vẫn là trạng thái cũ nên mọi chỗ khác (cảnh chung, thời tiết, đồ ăn...) xử lý như đang rảnh."""
        self._set(state, dur)
        self.quirk = (anim, time.time() + dur)

    # ------------------------------------------------------------------ vật lý
    def _physics(self, dt):
        u = self.u
        G = 1800 * u
        seg = self._seg_here()
        if self.on is not None:
            if seg is None:
                if isinstance(self.on, int) and self.on not in self.win_keys and not self.dragging \
                        and time.time() - self.last_winlost > 8 and self.cfg["react_windows"]:
                    self.last_winlost = time.time()
                    self.say(random.choice(self.MSG["winlost"]), 3.5, priority=True, sound="click", ambient=True)
                if self.can_fly and not self.social and isinstance(self.on, int):
                    landing, x = self.landing_near(self.px, self.y + 45 * u)
                    if landing is not None:
                        self.start_fly(dict(x=x, key=landing.key, y=None, tol=12, until=time.time() + 16,
                                            finished=False, done=False))
                        return
                if isinstance(self.on, int) and not (self.social or self.dragging or self.goto or self.focus_quiet):
                    ledges = [s for s in self._reachable(None) if isinstance(s.key, int) and
                              12 * u < s.y - self.y < 170 * u and
                              s.x0 - 100 * u <= self.px <= s.x1 + 100 * u]
                    if ledges and self.state not in ("roll", "slide", "surf"):
                        self._jump_to(min(ledges, key=lambda s: s.y - self.y + abs(self.px - clamp(self.px, s.x0, s.x1))))
                        return
                self.on = None
                if self.state not in ("roll", "slide"):
                    self._set("fall", 99)
            else:
                dxw = self._follow_support(seg)
                if isinstance(seg.key, int):
                    if abs(dxw) / max(dt, 0.001) > 1100 * u and time.time() - self.last_winmove > 6 \
                            and self.cfg["react_mouse"]:
                        self.last_winmove = time.time()
                        self.auto_sleep = False
                        self.say(random.choice(self.MSG["winmove"]), 3, priority=True, sound="click", ambient=True)
                        self._set("startle", 0.9)
                self.px += self.vx * dt
        if self.on is None:
            oy = self.y
            self.vy += G * dt
            self.px += self.vx * dt
            self.y += self.vy * dt
            if self.vy >= 0:
                best = None
                for s in self.segs:
                    if s.key == self.drop_key:
                        continue
                    if oy <= s.y + 1 and self.y >= s.y and s.x0 <= self.px <= s.x1:
                        if best is None or s.y < best.y:
                            best = s
                if best is not None and self.state == "roll" and self.vy > 180 * u:
                    self.y = best.y                                 # quả bóng chạm đất: nảy lại thấp hơn, khói bụi toả ra
                    self.vy = -self.vy * 0.55
                    self.squash = 0.3
                    self._roll_puff(5)
                elif best is not None:
                    keep_vx = self.vx if self.state in ("roll", "slide") else 0.0
                    self.on = best.key
                    self.drop_key = None
                    self.on_left = best.left
                    self.y = best.y
                    impact = clamp(self.vy / (900 * u), 0.2, 1.0)
                    self.vy = 0
                    self.vx = keep_vx
                    self.squash = 0.35 * impact
                    if impact > 0.4:
                        self.emit("puff", 1 if self.focus_quiet else 3)
                        if not self.focus_quiet and self.cfg["sound"]:
                            beep_async(self.SOUNDS["click"])
                    if self.state == "slide":
                        # Cho cánh cụt lướt thêm một đoạn và tung tuyết khi chạm bề mặt mới.
                        self.state_t = max(self.state_t, 0.55)
                        self.slide_fx_t = 0.0
                    if self.state in ("fall", "jump"):
                        if self.thrown and impact > 0.45:   # bị ném mạnh -> choáng
                            self.thrown = False
                            self._set("dizzy", 2.2)
                            self.emit("star", 4)
                            self.say(random.choice(self.MSG["shake" if self.shaken else "dizzy"]), 3, sound="yawn")
                            self.shaken = False
                        else:
                            self.thrown = False
                            self._set("idle", random.uniform(1, 2.5))
                    if getattr(self, "shortcut_chew_on_land", False):
                        self.shortcut_chew_on_land = False
                        self.shortcut_chew_at = time.time()
                        self._set("eat", 2.8)
                    if self.state == "idle":
                        if isinstance(best.key, tuple) and best.key[0] == "i":
                            self._on_icon(best.key[1])
                        elif isinstance(best.key, int):
                            self._on_window_land(best.key)
            vleft, vtop, vright, vbottom = self.vbounds
            if self.y > vbottom + 400 * u:  # rơi mất tích -> thả lại từ trên
                self.px = clamp(self.px, vleft + 50, vright - 50)
                self.y = vtop - self.sh
                self.vy = 0
        vleft, vtop, vright, vbottom = self.vbounds
        self.px = clamp(self.px, vleft + self.sw * 0.4, vright - self.sw * 0.4)

    # ------------------------------------------------------------------ trượt băng (cánh cụt)
    def start_slide(self, v0=None, direction=None, dur=None, goto=None, quiet=False):
        """Nằm sấp trượt băng: một cách di chuyển của cánh cụt (bên cạnh đi bộ), có hạn giờ, trượt nhanh rồi chậm dần.
        goto: dict của start_goto nếu trượt để tới một toạ độ."""
        if self.species != "penguin":
            return
        self._wake_for()
        if self.on is None or self.state in ("climb", "drag"):
            return
        self.dir = direction or random.choice((-1, 1))
        self.face = self.dir
        self.slide_v = (v0 or random.uniform(250, 330)) * self.u
        self.slide_total = dur if dur is not None else random.uniform(0.9, 4.2)
        self.slide_fx_t = 0.0
        self.slide_elapsed = 0.0
        self.wait_after_slide = False
        self.goto = goto
        self.squash = 0.3
        self._set("slide", self.slide_total)
        if not quiet or random.random() < 0.2:
            self.say(random.choice(self.MSG["slide"]), 2.5, sound="click")

    def _slide_fx(self, dt):
        self.slide_fx_t -= dt
        if self.slide_fx_t > 0:
            return
        strength = clamp(abs(self.vx) / (290 * self.u), 0, 1)
        self.slide_fx_t = (0.13 - 0.06 * strength) * (1.5 if self.focus_quiet else 1)
        u, n, d = self.u, self.n, self.dir
        gy = self.H - self.pad
        bx = self.W / 2 - d * self.sw * 0.38
        self.particles.append(dict(kind="spray", x=bx, y=gy - random.uniform(2, 10) * n,
                                   vx=-d * random.uniform(55, 115) * u * (0.6 + 0.4 * strength),
                                   vy=-random.uniform(105, 190) * u * (0.55 + 0.45 * strength),
                                   life=0.0, max=0.55))
        self.particles.append(dict(kind="track", x=self.W / 2 - d * self.sw * 0.18, y=gy - 2 * n,
                                   vx=0.0, vy=0.0, life=0.0, max=0.55))
        if not self.focus_quiet and random.random() < 0.36 * strength:
            self.particles.append(dict(kind="flake", x=bx, y=gy - 8 * n, vx=-d * 28 * u,
                                       vy=-38 * u, life=0.0, max=0.68))

    def _slide_step(self, dt):
        """Trượt bụng qua mép cửa sổ; dừng khi gặp tường hoặc rìa màn hình."""
        u = self.u
        self.slide_elapsed += dt
        support = self._seg_here()
        if support is None:
            self.state_t += dt
            return
        f = clamp(self.state_t / max(self.slide_total, 0.1), 0.0, 1.0)
        launch = clamp(self.slide_elapsed / 0.25, 0, 1)
        edge_distance = self.px - support.x0 if self.dir < 0 else support.x1 - self.px
        if edge_distance < 18 * u:
            launch = 1.0  # Giữ đủ đà để rời mép và tiếp đất ở bề mặt kế tiếp.
        g = self.goto
        if g is not None:                                           # trượt tới một toạ độ: lái về phía đích, tới nơi thì dừng
            dxg = g["x"] - self.px
            tolerance = g["tol"] + g.get("stop_slack", 6) * u
            if abs(dxg) <= tolerance or time.time() > g["until"]:
                ok = abs(dxg) <= tolerance
                g["finished"], g["done"] = True, ok
                self.goto = None
                self.vx = 0.0
                self.squash = 0.25
                if ok:
                    self.habits.slide_reward_until = time.monotonic() + 6
                    self.slide_fx_t = 0.0
                    self._slide_fx(dt)
                self._set("idle", 0.6)
                return
            self.dir = 1 if dxg > 0 else -1
            brake = clamp(abs(dxg) / (g.get("brake_distance", 95) * u), 0.35, 1.0)
            self.vx = self.dir * self.slide_v * (0.48 + 0.52 * launch) * brake
        else:
            self.vx = self.dir * self.slide_v * (0.22 + 0.78 * f ** 0.7) * (0.48 + 0.52 * launch)
        self.face = self.dir
        self._slide_fx(dt)
        vl, _vt, vr, _vb = self.vbounds
        lim = self.sw * 0.4 + 2
        if self._wall_ahead() is not None or (self.dir < 0 and self.px <= vl + lim) \
                or (self.dir > 0 and self.px >= vr - lim):
            self.vx = 0.0
            self.squash = 0.4
            if self.goto is not None:                               # bị chặn giữa đường: bỏ cuộc đi tới đích này
                self.goto["finished"], self.goto["done"] = True, False
                self.goto = None
            for _ in range(3):
                self.slide_fx_t = 0.0
                self._slide_fx(dt)
            self._set("dizzy", 0.9)
            return
        if self.state_t <= 0:
            self.vx = 0.0
            self.squash = 0.25
            if self.goto is not None:                               # hết giờ trượt mà chưa tới nơi: đi bộ nốt
                self.dir = self.face = 1 if self.goto["x"] > self.px else -1
                self._set("walk", 8.0)
                return
            self.habits.slide_reward_until = time.monotonic() + 6
            if self.wait_after_slide:
                self.wait_after_slide = False
                self._set("look", 3.5)
            else:
                self._set("idle", 0.8)

    # ------------------------------------------------------------------ lăn như quả bóng (heo)
    def _roll_puff(self, n=1):
        """Nhả khói bụi ở chân: ít hạt khi đang lăn, nhiều hạt toả ra khi nảy hoặc chạm đất."""
        u = self.u
        for _ in range(n):
            burst = n >= 4
            self.particles.append(dict(
                kind="smoke",
                x=self.W / 2 - self.dir * self.sw * random.uniform(0.05, 0.38) + random.uniform(-5, 5) * u,
                y=self.H - self.pad - self.sh * random.uniform(0.03, 0.2),
                vx=(random.uniform(-130, 130) if burst else -self.dir * random.uniform(10, 50)) * u,
                vy=random.uniform(-70, -20) * u, life=0.0, max=random.uniform(0.55, 0.95)))

    def _roll_finish_goto(self, ok):
        g = self.goto
        g["finished"] = True
        g["done"] = ok
        self.goto = None
        self.vx = 0.0
        self.roll_ang = 0.0
        self.roll_plat = None
        self._set("idle", 0.6)

    def _roll_step(self, dt):
        """Heo lăn như một cách di chuyển: cuộn tròn lăn tới nơi, tự nảy qua mép / khe hở và rơi xuống địa hình thấp hơn,
        chạm tường / bạn / biên màn hình thì nảy ngược lại. Lăn có hạn giờ; hết giờ thì đi bộ tiếp hoặc chóng mặt."""
        u, now = self.u, time.time()
        air = self.on is None
        g = self.goto
        if g is not None:                                           # đang lăn tới một toạ độ (kịch bản hai bạn / di chuyển)
            dxg = g["x"] - self.px
            if (abs(dxg) <= g["tol"] and not air) or now > g["until"]:
                self._roll_finish_goto(abs(dxg) <= g["tol"])
                return
            if now >= self.roll_cd:
                self.dir = 1 if dxg > 0 else -1
        spd = 235 * u * self.cfg["speed"] * self.sp["speed"] * (1 - 0.08 * self.fat_lv) * (0.85 if air else 1.0)
        if not air:
            launch = clamp((self.roll_dur - self.state_t) / 0.35, 0, 1)
            brake = (clamp(abs(g["x"] - self.px) / (g.get("brake_distance", 85) * u), 0.5, 1)
                     if g is not None else clamp(self.state_t / 0.55, 0.45, 1))
            spd *= (0.52 + 0.48 * launch) * brake
        self.vx = self.dir * spd
        self.face = self.dir
        self.roll_ang += self.dir * spd * dt / max(1.0, self.spr.curl_radius(self.fat_extra) * self.n) * 57.2958
        if not air:
            seg = self._seg_here()
            self.roll_plat = (seg.x0, seg.x1) if seg is not None else None
            self.roll_puff_t -= dt
            if self.roll_puff_t <= 0:
                rate = clamp(spd / (235 * u), 0.2, 1)
                self.roll_puff_t = (0.14 - 0.07 * rate) * (1.6 if self.focus_quiet else 1)
                self._roll_puff(1)
                if not self.focus_quiet and random.random() < 0.6 * rate:  # vạch gió phía sau
                    self.particles.append(dict(
                        kind="wind", d=self.dir, x=self.W / 2 - self.dir * self.sw * random.uniform(0.5, 0.7),
                        y=self.H - self.pad - self.sh * random.uniform(0.2, 0.75), vx=0.0, vy=0.0, life=0.0,
                        max=random.uniform(0.25, 0.4)))
        if now >= self.roll_cd:
            bounce = False
            if not air and self._wall_ahead() is not None:
                bounce = True                                       # va vào tường / cạnh cửa sổ (app)
            vl, _vt, vr, _vb = self.vbounds
            lim = self.sw * 0.4 + 2
            if (self.dir < 0 and self.px <= vl + lim) or (self.dir > 0 and self.px >= vr - lim):
                bounce = True                                       # va vào biên màn hình
            if bounce:
                self.dir = -self.dir
                self.face = self.dir
                self.vx = self.dir * spd
                self.roll_cd = now + 0.35
                self.vy = -520 * u if not air else min(self.vy, -260 * u)
                self.on = None
                self.squash = 0.3
                self._roll_puff(6)
                self.emit("star", 1)
        if self.state_t <= 0 and self.on is not None:               # hết giờ lăn
            self.vx = 0.0
            self.roll_ang = 0.0
            self.roll_plat = None
            if self.goto is not None:                               # chưa tới nơi: đi bộ nốt quãng còn lại
                self.dir = self.face = 1 if self.goto["x"] > self.px else -1
                self._set("walk", 8.0)
                return
            self._set("dizzy", 1.0)
            self.emit("star", 3)
            if not self.roll_quiet or random.random() < 0.4:
                self.say(random.choice(self.MSG["roll_end"]), 3, priority=True, sound="yawn", ambient=True)
    # ------------------------------------------------------------------ hành vi
    def _ai(self, dt):
        cfg = self.cfg
        u = self.u
        self.state_t -= dt
        st = self.state
        now = time.time()

        # thống kê
        sleeping = st == "sleep"
        self.st["hunger"] = clamp(self.st["hunger"] - dt * (1.0 / 60) * (1.8 if cfg["foodie"] else 1.0)
                                  * self.sp["hunger"], 0, 100)
        self.st["happy"] = clamp(self.st["happy"] - dt * (0.7 / 60), 0, 100)
        self.st["energy"] = clamp(self.st["energy"] + dt * ((4.0 if sleeping else -0.4 * self.sp["tire"]) / 60), 0, 100)
        burn = 0.004                                                # đốt mỡ: nghỉ < đi bộ < chạy nhảy < tập thể dục
        if st in ("run", "jump", "dance", "play", "kick", "happy", "spicy", "roll", "slide"):
            burn += 0.03
        elif st == "walk":
            burn += 0.012
        if now < self.exercise_until:
            burn += 0.06
        self.st["weight"] = clamp(self.st["weight"] - dt * burn * self.sp["burn"], 0, 100)
        if self.sp["temper"]:
            self._temper_tick(dt, sleeping)
        if self.sp.get("greedy"):
            self._greed_tick(dt)

        if self.on is None:
            if st == "roll":                                        # đang nảy như quả bóng giữa không trung
                self._roll_step(dt)
                return
            if st == "slide":
                self.state_t += dt  # Chỉ tính thời gian trượt khi có bề mặt.
                return
            if st not in ("jump", "fall", "startle", "twirl"):
                self._set("fall", 99)
            return

        if st == "sleep":
            self.vx = 0
            if self.focus_until:
                if now >= self.focus_until:
                    self.wake("Hết giờ ngủ rồi, mình dậy đây!", sound="yawn", force=True)
                return
            if self.coma_until and now >= self.coma_until:      # ngủ gà sau bữa no
                self.coma_until = 0.0
                self.wake(random.choice(self.MSG["wake"]), sound="yawn")
                return
            idle = winutil.idle_seconds()
            if self.auto_sleep:
                if idle < 3:
                    self.wake("Chào mừng quay lại!", sound="yawn")
            elif self.st["energy"] >= 95:
                self.wake(random.choice(self.MSG["wake"]), sound="yawn")
            return

        speed_mult = cfg["speed"] * self.sp["speed"] * (0.7 if self.st["happy"] < 25 else 1.0)
        if now < self.hyper_until:                                  # uống trà sữa -> hăng hái
            speed_mult *= 1.6
        speed_mult *= 1 - 0.08 * self.fat_lv                          # béo thì chậm hơn
        if self.foods and self.on is not None and not self.hub.owner_play.guide.controls(self) and st in ("idle", "sit", "look", "wave", "think", "happy", "beg",
                                                          "dance", "peck", "laugh"):
            fd0 = self._food_target()
            if fd0 is not None:                                     # có đồ ăn: chạy tới ngay (bạch tuộc thì lặn tới)
                if self.sp.get("swim") and abs(fd0["x"] - self.px) > 400 * self.u and random.random() < 0.5 and self.dive_to(
                        fd0["x"], hold=False, max_t=10, quiet=True) is not None:
                    return
                self._set("run", 8)
                return

        if st == "slide":
            self._slide_step(dt)
            return
        if st == "curl":                                            # đang cuộn tròn lại, sắp lăn
            self.vx = 0.0
            if self.state_t <= 0:
                self._set("roll", self.roll_dur)
                self._roll_puff(4)
            return
        if st == "roll":
            self._roll_step(dt)
            return
        if st in ("idle", "sit", "happy", "eat", "play", "wave", "stretch", "look", "dizzy", "tower_flap",
                  "startle", "angry", "dance", "peck", "twirl", "laugh", "think", "peek", "knock", "kick",
                  "hiding", "beg", "stuffed", "spicy", "greedy"):
            self.vx = 0
            if self.state_t <= 0 and st == "eat" and self.after_eat:
                eff, self.after_eat = self.after_eat, None
                if eff == "stuffed":
                    self._set("stuffed", 6.0)
                    self.say(random.choice(self.MSG["stuffed"]), 4, priority=True, sound="happy", ambient=True)
                elif eff == "freeze":
                    self._set("dizzy", 1.8)
                    self.say("Ối! Buốt óc quá!", 2.5, priority=True, sound="yawn", ambient=True)
                elif eff == "spicy":
                    self._set("spicy", 3.6)
                    self.say(random.choice(["Cay quá! Hù hù! Cho mình nước!", "Cay xé lưỡi! Nhưng mà ghiền!",
                                            "Hự hự... cay xè... mà ngon!"]), 3.5, priority=True, sound="alert", ambient=True)
                elif eff == "hyper":
                    self.hyper_until = now + 30
                    self._set("dance", 4.0)
                    self.emit("note", 4)
                    self.say("Phê quá! Mình chạy quanh nhà đây!", 3, priority=True, sound="happy", ambient=True)
                return
            if self.state_t <= 0 and st == "stuffed":
                self._burp()
                return
            if self.state_t <= 0:
                if st == "think" and self.joke_pending:
                    self.say(self.joke_pending, 7, priority=True, sound="happy", ambient=True)
                    self.joke_pending = None
                    self._set("laugh", 2.6)
                else:
                    self._pick()
            return

        if st in ("walk", "run"):
            seg = self._seg_here()
            base = (150 if st == "run" else 55) * u * speed_mult
            following = now < self.follow_until
            if self.goto is not None:                               # cảnh hai bạn chơi: đi thẳng tới toạ độ x
                g = self.goto
                dxg = g["x"] - self.px
                if abs(dxg) <= g["tol"] or now > g["until"]:
                    g["finished"] = True
                    g["done"] = abs(dxg) <= g["tol"]
                    self.goto = None
                    self.vx = 0.0
                    self._set("idle", 0.6)
                    return
                self.dir = self.face = 1 if dxg > 0 else -1
                self.vx = self.dir * (150 if g["run"] else 60) * u * speed_mult
                self.state_t = max(self.state_t, 0.5)
                return
            if following:
                cx, cy = winutil.cursor_pos()
                dx = cx - self.px
                if abs(dx) < 45 * u:
                    self.vx = 0
                    self.follow_until = 0
                    self._set("peck", 2.0)
                    if random.random() < 0.6:
                        self.say(random.choice(self.MSG["caught_hungry" if cfg["foodie"] and self.st["hunger"] < 35
                                               else "caught"]), 3, sound="click")
                    return
                self.dir = 1 if dx > 0 else -1
                base = 120 * u * speed_mult
                if cy < self.y - 110 * u and now - self.last_jump_try > 1.2:
                    self.last_jump_try = now
                    cand = [s for s in self._reachable(seg) if abs((s.x0 + s.x1) / 2 - cx) < 600 * u]
                    if cand:
                        cand.sort(key=lambda s: abs(clamp(cx, s.x0, s.x1) - cx))
                        self._jump_to(cand[0])
                        return
            if self.climb_goal is not None:                     # đang đi tới chỗ định leo
                gw = next((w for w in self.walls if w.key == self.climb_goal.key), None)
                if gw is None or following:
                    self.climb_goal = None
                else:
                    self.climb_goal = gw
                    self.dir = 1 if gw.x + gw.side * self.climb_off() > self.px else -1
                    base = 95 * u * speed_mult
            if self.foods and not following:                     # có đồ ăn: chạy tới ăn
                fd = self._food_target()
                if fd is not None:
                    dxf = fd["x"] - self.px
                    self.dir = 1 if dxf > 0 else -1
                    base = 150 * u * speed_mult
                    self.state_t = max(self.state_t, 0.5)
                    if abs(dxf) < 38 * u:
                        self._eat_food(fd)
                        return
            if self.ball is not None and not following:        # đang chơi bóng: chạy theo bóng
                bx = self.ball["x"] + self.ball["vx"] * 0.2
                dxb = bx - self.px
                if abs(dxb) > 18 * u:
                    self.dir = 1 if dxb > 0 else -1
                base = 140 * u * speed_mult
                self.state_t = max(self.state_t, 0.5)
                if abs(dxb) < 60 * u and self.ball["y"] < self.y - self.sh * 1.0 and now - self.last_jump_try > 0.9:
                    self.last_jump_try = now                    # bóng ở trên đầu: nhảy lên húc
                    self.vy = -700 * u
                    self.on = None
                    self.squash = -0.2
                    self._set("jump", 1.2)
                    return
            wl = self._wall_ahead()
            if wl is not None:
                if following or (self.climb_goal is not None and wl.key == self.climb_goal.key) \
                        or random.random() < 0.5:
                    self._start_climb(wl, True)
                    return
                self.dir = -self.dir                            # không leo thì quay đầu, không đi xuyên khối
            self.vx = self.dir * base
            self.face = self.dir
            if seg is not None:
                if (self.dir > 0 and self.px >= seg.x1 - 8 * u) or (self.dir < 0 and self.px <= seg.x0 + 8 * u):
                    self._edge(seg)
                    return
            if self.state_t <= 0 and not following:
                self._pick()

    def _reachable(self, here):
        u = self.u
        out = []
        for s in self.segs:
            if here is not None and s.key == here.key:
                continue
            h = self.y - s.y
            if not (-450 * u <= h <= 170 * u):
                continue
            dist = 0 if s.x0 <= self.px <= s.x1 else min(abs(self.px - s.x0), abs(self.px - s.x1))
            if dist <= 260 * u:
                out.append(s)
        return out

    def _runway_direction(self):
        seg = self._seg_here()
        if seg is None:
            return None
        left, right = self.px - seg.x0, seg.x1 - self.px
        if max(left, right) < 95 * self.u:
            return None
        return -1 if left > right else 1

    def _edge(self, seg):
        if isinstance(seg.key, int) and self.cfg["climb"] and random.random() < 0.25:
            side = 1 if self.dir > 0 else -1
            w = next((w for w in self.walls if w.key == (seg.key, side) and w.has_top), None)
            if w is not None:
                self._start_climb(w, False)
                return
        cand = self._reachable(seg)
        if cand and random.random() < 0.75:
            self._jump_to(random.choice(cand))
            return
        if isinstance(seg.key, int) and random.random() < 0.2:
            return  # cứ đi tiếp -> nhảy xuống khỏi cửa sổ
        self.dir = -self.dir
        self.vx = self.dir * abs(self.vx)

    def _jump_to(self, seg, target_x=None):
        u = self.u
        G = 1800 * u
        margin = min(12, (seg.x1 - seg.x0) / 2)
        tx = clamp(self.px + self.dir * 40 * u if target_x is None else target_x,
                   seg.x0 + margin, seg.x1 - margin)
        h = self.y - seg.y  # >0: lên cao
        if h > 0:
            vy0 = -math.sqrt(2 * G * (h + 45 * u))
            t_up = -vy0 / G
            t_down = math.sqrt(2 * 45 * u / G)
        else:
            vy0 = -math.sqrt(2 * G * 40 * u)
            t_up = -vy0 / G
            t_down = math.sqrt(2 * (40 * u - h) / G)
        T = t_up + t_down
        self.vx = clamp((tx - self.px) / T, -700 * u, 700 * u)
        self.vy = vy0
        self.drop_key = self.on if h <= 0 else None    # nhảy xuống: bỏ qua bề mặt đang đứng (xuyên qua nó)
        self.on = None
        self.squash = -0.25
        self._set("jump", T + 1)
        self.dir = 1 if self.vx >= 0 else -1

    def _pick(self):
        if self.social or self.hub.owner_play.guide.controls(self):
            self._set("idle", 0.8)
            return
        cfg, u = self.cfg, self.u
        now = time.time()
        self.climb_goal = None
        if self.ball is not None and self.on is not None:      # đang chơi bóng thì cứ đuổi theo bóng
            self.dir = 1 if self.ball["x"] > self.px else -1
            self._set("run", 4)
            return
        if self.sp.get("swim") and self.chain > 0 and self.on is not None and not self.foods:
            self.chain -= 1
            self._chain_step()
            return
        low_e = 30 if self.sp["lazy"] else 15
        if self.st["energy"] < low_e or (cfg["sleepy"] and winutil.idle_seconds() > cfg.get("sleep_after", 240)):
            self.auto_sleep = self.st["energy"] >= low_e
            self._set("sleep", 9999)
            return
        if self._try_habit():
            return
        if cfg["follow_mouse"] and random.random() < 0.10:
            if self.sp.get("swim"):                                 # bạch tuộc: lặn tới chỗ con trỏ thay vì chạy
                seg = self._seg_here()
                cx = winutil.cursor_pos()[0]
                if seg is not None and random.random() < 0.5 and self.dive_to(
                        clamp(cx, seg.x0 + 40, seg.x1 - 40), hold=False, max_t=10, quiet=True) is not None:
                    return
            self.follow_until = now + 14
            self._set("run", 14)
            return
        opts = [("idle", 2), ("walk", 4), ("sit", 2), ("hop", 1.5), ("run", 0.8),
                ("wave", 1.0), ("stretch", 0.8), ("look", 1.6)]
        if self.st["energy"] < 50:
            opts.append(("sleepnow", 1.0))
        if self.st["happy"] > 50:
            opts.append(("dance", 0.5))
        opts.append(("think", 0.7))
        if self.on is not None and not self.seek:
            if isinstance(self.on, int):
                opts += [("peek", 0.8), ("knock", 0.6)]
            elif isinstance(self.on, tuple) and self.on[0] == "i":
                opts.append(("knock", 0.5))
        if self.sp["lazy"]:                                   # tính lười: ngồi/ngủ nhiều, ít đi, không chạy
            wt = {"idle": 2.2, "sit": 2.6, "walk": 0.5, "run": 0.0, "hop": 0.3, "dance": 0.3, "roll": 0.3, "wave": 0.6}
            opts = [(nm, w * wt.get(nm, 1.0)) for nm, w in opts]
            opts += [("sleepnow", 3.0), ("stretch", 1.2)]
            if self.species == "owl" and self.on is not None:   # cú: ngủ gật khi ngồi
                opts += [("nod", 3.4 if self.st["energy"] < 65 else 2.4)]
        if self.sp.get("greedy") and self.on is not None:      # bạch tuộc tham lam: thỉnh thoảng ngồi đếm lại kho báu
            opts.append(("count", 2.4 if self.st.get("coins", 0) else 0.7))
        if self.can_fly and self.on is not None:
            opts.append(("fly", 1.5))
        if self.sp.get("swim") and self.on is not None:                 # bạch tuộc: ngụp lặn là cách đi lại chính
            opts.append(("dive", 4.0))                                  # đi bộ và ngụp lặn được chọn ngang nhau, rồi đan xen
            opts.append(("surface", 2.5))                               # sang cửa sổ / biểu tượng khác (nhảy hoặc teleport)
        cw = self._climbable_walls() if (cfg["climb"] and not self.can_fly) else []
        if cw:
            opts.append(("climb", 1.6))
        name = random.choices([o[0] for o in opts], [o[1] for o in opts])[0]
        if self.sp.get("swim") and name in ("walk", "dive") and self.on is not None:     # bạch tuộc: đan xen đi bộ và ngụp lặn
            self.chain = random.randint(3, 6)
            self.chain_dir = random.choice((-1, 1))
            self.chain_mode = random.choice(("walk", "dive"))
            self._chain_step()
            return
        if name == "idle":
            self._set("idle", random.uniform(1.5, 4))
        elif name == "sit":
            self._set("sit", random.uniform(3, 8))
        elif name == "wave":
            self._set("wave", 2.6)
            if random.random() < 0.5:
                self.say(random.choice(["Xin chào!", "Hế lô~", "Bạn ơi!"]), 2.5)
        elif name == "stretch":
            self._set("stretch", 1.0)
        elif name == "look":
            self.look_dir = random.choice((-1, 1))
            self._set("look", random.uniform(1.8, 3.0))
        elif name == "dance":
            self._set("dance", 3.5)
            self.emit("note", 3)
            if random.random() < 0.4:
                self.say(random.choice(self.MSG["dance"]), 3)
        elif name == "peek":
            self.do_peek(quiet=True)
        elif name == "knock":
            self.do_knock(quiet=True)
        elif name == "climb":
            w = min(cw, key=lambda w: abs(w.x + w.side * self.climb_off() - self.px))
            self.climb_goal = w
            self.dir = 1 if w.x + w.side * self.climb_off() > self.px else -1
            self._set("walk", 25)
            if random.random() < 0.4:
                self.say(random.choice(self.MSG["climb"]), 2.5)
        elif name == "nod":                                   # cú ngồi gà gật: gục dần rồi giật mình ngẩng lên
            self.do_nod(auto=True)
        elif name == "count":                                 # bạch tuộc đếm kho báu: mắt thành đồng xu, hai tay xoa xoa
            self.do_count(auto=True)
        elif name == "think":
            self._set("think", 2.2)
            if random.random() < 0.5:
                self.say(random.choice(["Hmm...", "Để xem nào...", "Nghĩ gì đây ta..."]), 2)
        elif name in ("walk", "run"):
            direction = self._runway_direction()
            if self.species == "pig" and direction and random.random() < 0.4:
                self.roll(direction=direction, quiet=True)
                return
            if (self.species == "penguin" and direction and self.cfg.get("slide", True)
                    and random.random() < 0.42):
                self.start_slide(direction=direction, quiet=True)
                if self.state == "slide":
                    return
            self.dir = random.choice((-1, 1))
            self._set(name, random.uniform(2, 6))
        elif name == "hop":
            self.vy = -620 * u
            self.vx = 0
            self.on = None
            self.squash = -0.2
            self._set("jump", 3)
        elif name == "fly":
            perches = [s for s in self.segs if isinstance(s.key, int) and 40 * u <= self.y - s.y <= 470 * u
                       and s.x1 - s.x0 >= self.sw and s.x0 - 500 * u <= self.px <= s.x1 + 500 * u]
            if perches:
                seg = min(perches, key=lambda s: abs((s.x0 + s.x1) / 2 - self.px) + s.y * 0.4)
                self.start_fly(dict(x=(seg.x0 + seg.x1) / 2, key=seg.key, left=seg.left, y=None,
                                    tol=12, until=now + 15, finished=False, done=False))
            else:
                self.do_fly()
        elif name == "dive":
            self.do_dive()
        elif name == "surface":
            self.hop_surface()
        elif name == "roll":
            self.do_roll()
        elif name == "sleepnow":
            self.auto_sleep = False
            self._set("sleep", 9999)

    def wake(self, msg=None, sound=None, force=False):
        if self.focus_until and not force:          # đang ngủ theo hẹn giờ: không dậy sớm
            return
        self.focus_until = 0.0
        self.auto_sleep = False
        self._set("stretch", 1.0)   # vừa thức dậy thì vươn vai ngáp
        if msg:
            self.say(msg, 3, sound=sound)

    # ------------------------------------------------------------------ hiệu ứng
    def emit(self, kind, n=1):
        for _ in range(n):
            self.particles.append(dict(
                kind=kind,
                x=self.W / 2 + random.uniform(-0.3, 0.3) * self.sw,
                y=self.H - self.pad - self.sh * random.uniform(0.55, 1.0),
                vx=random.uniform(-30, 30) * self.u,
                vy=random.uniform(-90, -50) * self.u,
                life=0.0, max=random.uniform(1.0, 1.7)))

    LEAF_COLORS = ((118, 184, 82), (146, 200, 96), (98, 160, 80))

    def _wing_fx(self, dt):
        """Cú bay (một mình hoặc gắp bạn) hoặc dang cánh trên tháp: mỗi nhịp vỗ cánh có sao vàng lấp lánh,
        lá xanh bay theo và mây (đám mây lớn để lại phía sau khi bay nhanh, hai đám nhỏ cạnh thân khi bay chậm / dang cánh)."""
        if self.species != "owl" or self.state not in ("fly", "tower_flap") or not self.isVisible():
            return
        self.wing_fx_t -= dt
        if self.wing_fx_t > 0:
            return
        self.wing_fx_t = random.uniform(0.15, 0.22) * (2 if self.focus_quiet else 1)
        u, sw, sh = self.u, self.sw, self.sh
        base = self.H - self.pad
        cx = self.W / 2
        R = random.random
        fast = abs(self.vx) > 90 * u
        back = -self.face                                              # hướng phía sau lưng
        if not self.focus_quiet or R() < 0.45:                                                  # sao vàng lấp lánh
            ang = random.uniform(0, 6.283)
            self.particles.append(dict(kind="spark", x=cx + math.cos(ang) * sw * random.uniform(0.36, 0.56),
                                       y=base - sh * 0.5 + math.sin(ang) * sh * random.uniform(0.26, 0.42),
                                       vx=random.uniform(-5, 5) * u, vy=random.uniform(-9, 3) * u,
                                       life=0.0, max=random.uniform(0.6, 0.95)))
        if not self.focus_quiet or R() < 0.4:                                                   # lá xanh bay theo gió
            self.particles.append(dict(kind="leaf", x=cx + back * sw * random.uniform(0.0, 0.25) + random.uniform(-0.28, 0.28) * sw,
                                       y=base - sh * random.uniform(0.3, 0.7), vx=0.0,
                                       vy=random.uniform(26, 50) * u, ph=random.uniform(0, 6.28),
                                       col=random.choice(self.LEAF_COLORS), life=0.0, max=random.uniform(1.4, 2.1)))
        if fast:
            if not self.focus_quiet or R() < 0.4:                                               # mây lớn có viền, bỏ lại phía sau
                self.particles.append(dict(kind="cloud", x=cx + back * sw * random.uniform(0.42, 0.62),
                                           y=base - sh * random.uniform(0.0, 0.2), vx=back * 8 * u, vy=0.0,
                                           big=True, life=0.0, max=random.uniform(0.5, 0.7)))
            if R() < 0.6:                                               # vạch gió xanh dọc theo hướng bay
                self.particles.append(dict(kind="wind", d=self.face, x=cx + back * sw * random.uniform(0.3, 0.55),
                                           y=base - sh * random.uniform(0.3, 0.8), vx=0.0, vy=0.0,
                                           col=(168, 196, 240), life=0.0, max=random.uniform(0.3, 0.5)))
        else:                                                # bay chậm / dang cánh: hai đám mây nhỏ cạnh thân
            side = random.choice((-1, 1))
            self.particles.append(dict(kind="cloud", x=cx + side * sw * random.uniform(0.43, 0.58),
                                       y=base - sh * random.uniform(0.0, 0.1), vx=side * 4 * u, vy=1 * u,
                                       big=False, life=0.0, max=random.uniform(0.45, 0.65)))

    def _burst_fx(self, dt):
        """Hiệu ứng riêng của cú khi CẤT CÁNH, HẠ CÁNH và DANG CÁNH (đáng yêu, không có vệt cong): những đám mây bụi tròn nhỏ xoè ra hai bên chân,
        lông vũ bé xíu rụng xuống, sao vàng lấp lánh quanh đầu cánh và thỉnh thoảng một chiếc lá bay lên. Khi đang bay thì vẫn dùng hiệu ứng
        cũ (`_wing_fx`)."""
        if self.species != "owl" or not self.isVisible():
            return
        taking_off = self.state == "fly" and time.time() < self.takeoff_until
        quirk = getattr(self, "quirk", None)
        spreading = quirk is not None and quirk[0] in ("landing", "spread") and time.time() < quirk[1]
        if not (taking_off or spreading):
            self.burst_t = 0.0
            return
        self.burst_t -= dt
        if self.burst_t > 0:
            return
        self.burst_t = random.uniform(0.08, 0.12) * (2 if self.focus_quiet else 1)
        u, sw, sh = self.u, self.sw, self.sh
        base = self.H - self.pad
        cx = self.W / 2
        R = random.random
        for side in (-1, 1):
            if R() < 0.55:                                                  # đám mây bụi nhỏ xinh xoè ra hai bên chân
                self.particles.append(dict(kind="cloud", x=cx + side * sw * random.uniform(0.18, 0.40), y=base - sh * random.uniform(0.0, 0.06),
                                           vx=side * random.uniform(26, 48) * u, vy=random.uniform(-14, -2) * u, big=random.random() < 0.35,
                                           life=0.0, max=random.uniform(0.45, 0.7)))
            if R() < 0.7:                                                   # lông vũ nhỏ xíu rụng xuống, đung đưa theo gió cánh
                self.particles.append(dict(kind="feather", x=cx + side * sw * random.uniform(0.45, 0.8), y=base - sh * random.uniform(0.35, 0.8),
                                           vx=0.0, vy=random.uniform(8, 30) * u, ph=random.uniform(0, 6.28),
                                           col=random.choice(((196, 138, 92), (240, 214, 180), (172, 114, 76))),
                                           life=0.0, max=random.uniform(0.8, 1.3)))
            if R() < 0.6:                                                   # sao vàng lấp lánh quanh đầu cánh
                self.particles.append(dict(kind="spark", x=cx + side * sw * random.uniform(0.5, 0.85), y=base - sh * random.uniform(0.35, 0.85),
                                           vx=side * random.uniform(2, 10) * u, vy=random.uniform(-14, 2) * u,
                                           life=0.0, max=random.uniform(0.5, 0.85)))
        if R() < (0.2 if self.focus_quiet else 0.35):                       # lá bị cuốn lên theo gió cánh
            side = random.choice((-1, 1))
            self.particles.append(dict(kind="leaf", x=cx + side * sw * random.uniform(0.5, 0.8), y=base - sh * random.uniform(0.0, 0.25),
                                       vx=0.0, vy=random.uniform(-70, -30) * u, ph=random.uniform(0, 6.28),
                                       col=random.choice(self.LEAF_COLORS), life=0.0, max=random.uniform(0.9, 1.4)))

    def _update_particles(self, dt):
        for p in self.particles:
            p["life"] += dt
            if p["kind"] in ("leaf", "feather"):                    # lá / lông vũ rơi lắc lư qua lại
                p["vx"] = math.sin(p["life"] * 5.0 + p.get("ph", 0.0)) * 34 * self.u
                p["x"] -= self.vx * dt * 0.8
                if self.state == "fly":
                    p["y"] -= self.vy * dt * 0.8
            p["x"] += p["vx"] * dt
            p["y"] += p["vy"] * dt
            if p["kind"] in ("fish", "drool", "drop"):
                p["vy"] += 600 * self.u * dt
            elif p["kind"] == "spray":
                p["vy"] += 1000 * self.u * dt
            elif p["kind"] in ("smoke", "wind", "track", "cloud", "spark"):
                p["x"] -= self.vx * dt                            # khói / mây đứng yên trong không gian, pet đi để lại vệt
                if self.state == "fly":
                    p["y"] -= self.vy * dt
                p["vx"] *= max(0.0, 1 - 2.0 * dt)
                p["vy"] *= max(0.0, 1 - 1.5 * dt)
        self.particles = [p for p in self.particles if p["life"] < p["max"]]

    def say(self, text, dur=4.0, priority=False, sound=None, *, during_focus=False, ambient=False):
        quiet = self.focus_quiet and not during_focus
        if (quiet and (ambient or not priority)) or (self.focus_until and not priority):
            return
        if sound and self.cfg["sound"] and not quiet:
            beep_async(self.SOUNDS[sound])
        if priority:
            self.bubbles.clear()
            self.cur_bubble, self.cur_bubble_t = text, dur
        elif self.cur_bubble is None and not self._neighbor_speaking():
            self.cur_bubble, self.cur_bubble_t = text, dur
        elif len(self.bubbles) < 4:
            self.bubbles.append((text, dur))                # bạn bên cạnh đang nói: chờ tới lượt để bong bóng không chồng nhau

    def _neighbor_speaking(self):
        """Có pet khác ở gần (cùng khu vực màn hình) đang hiện bong bóng chat không?"""
        fr = self.friends
        if fr is None:
            return False
        for q in fr.members:
            if (q is not self and q.cur_bubble is not None and q.isVisible()
                    and abs(q.px - self.px) < self.sw * 2.4 and abs(q.y - self.y) < 340 * self.u):
                return True
        return False

    def _update_bubble(self, dt):
        if self.cur_bubble is None:
            if self.bubbles and not self._neighbor_speaking():
                self.cur_bubble, self.cur_bubble_t = self.bubbles.popleft()
            return
        self.cur_bubble_t -= dt
        if self.cur_bubble_t <= 0:
            if self.bubbles:
                self.cur_bubble, self.cur_bubble_t = self.bubbles.popleft()
            else:
                self.cur_bubble = None

    # ------------------------------------------------------------------ vẽ
    def _carrying_friend(self):
        """Đang gắp một bạn bay (bạn đó có hang_on trỏ vào mình): chân phải duỗi xuống để gắp."""
        group = getattr(self, "friends", None)
        return group is not None and any(q.hang_on is self for q in group.members if q is not self)

    def cur_anim(self):
        st = self.state
        quirk = getattr(self, "quirk", None)
        if quirk is not None:
            if st in ("idle", "sit", "look") and time.time() < quirk[1] and quirk[0] in self.frames:
                return quirk[0]
            self.quirk = None
        if st in ("walk", "run", "sit", "sleep", "drag", "eat", "wave", "stretch", "dizzy",
                  "angry", "dance", "peck", "twirl", "laugh", "think", "greedy", "slide"):
            return st
        if st == "curl":
            return "tuck"                                   # co người lại trước khi cuộn
        if st == "roll":
            return "curl"
        if st in ("fly", "tower_flap"):
            if self._carrying_friend():
                return "fly_carry"
            if st == "fly" and self.species == "owl" and time.time() < self.takeoff_until and "takeoff" in self.frames:
                return "takeoff"                            # vừa rời bề mặt: xoè cánh dần rồi mới vỗ cánh bay
            return "fly"
        if st in ("dive_in", "swim", "dive_out"):
            if self.dive and self.dive["mode"] == "swim":
                return "surf"
            return "surprised" if st == "dive_out" else "idle"
        if st == "surf":
            return "surf"
        if st == "hang":
            return "drag"                                   # bị gắp: chân tay quơ quào
        if st == "startle":
            return "surprised"
        if st in ("peek", "knock", "kick", "beg", "stuffed", "spicy"):
            return st
        if st == "climb":
            return "cling" if self.climb_pause > 0 else "climb"
        if st in ("happy", "play"):
            return "happy"
        if st == "look":
            return "look_l" if self.look_dir < 0 else "look_r"
        if st in ("jump", "fall"):
            return "jump" if (st == "jump" and self.vy < 0) else "fall"
        # đứng yên
        if self.squash > 0.12:
            return "land"
        if self.st["hunger"] < 25:
            return "hungry"
        if self.st["happy"] < 25:
            return "sad"
        mx, _my = self._tick_cursor or winutil.cursor_pos()
        dx = mx - self.px
        if 120 * self.u < abs(dx) < 900 * self.u:   # quay đầu nhìn theo con trỏ
            return "look_l" if dx < 0 else "look_r"
        return "idle"

    def paintEvent(self, _):
        p = QtGui.QPainter(self)
        n = self.n
        fx, fy = self.W // 2, self.H - self.pad
        name = self.cur_anim()
        now = time.time()
        snack = getattr(self, "shortcut_snack", None)
        pose = snack["phase"] if snack and self.on == ("i", snack.get("name")) else None
        recoil = now - getattr(self, "shortcut_recoil_at", 0)
        chew = now - getattr(self, "shortcut_chew_at", 0)
        eating_shortcut = self.state == "eat" and 0 <= chew < 2.8
        dip = 0.0
        if pose == "sniff":
            dip = .45 * clamp((now - snack["pose_at"]) / .48, 0, 1)
            if self.species == "octopus":
                name = "wave"
        elif pose == "bite":
            dip = .45 + .55 * clamp((now - snack["pose_at"]) / .28, 0, 1)
        elif -0.32 < recoil < 0 and eating_shortcut:
            name, dip = "peck", 1.0
        elif 0 <= recoil < .33 and (eating_shortcut or self.state == "fall"):
            name = "surprised"
        elif eating_shortcut:
            if self.species == "pig" and 1.65 <= chew < 2.30:
                name = "stuffed"
            elif chew >= 2.30:
                name = "happy"
            elif self.species == "octopus":
                name = "shortcut_hold"
            elif self.species == "owl" and chew >= 1.45:
                name = "shortcut_wipe"
        if name != self.anim_name:
            self.anim_name, self.anim_t = name, 0.0
        frames = self._active_frames()[name]
        total = sum(f[2] for f in frames)
        tt = self.anim_t % total
        cur = frames[-1]
        for f in frames:
            if tt < f[2]:
                cur = f
                break
            tt -= f[2]

        # chớp mắt
        self._step_blink(now)
        img = cur[1] if name != "surf" and now < self.blink_until else cur[0]
        if name == "peck" and dip > .8:
            img = cur[1]
        if self.sp["temper"] and self.anger >= 75:                  # giận dữ: mặt đỏ bừng
            img = self._tinted(img)
        elif self.species == "octopus" and self.state == "sleep":   # ngủ mơ: da đổi sắc chậm
            img = self._dream_tint(img)

        yoff = 0
        if self.state in ("happy", "play"):
            yoff = int(abs(math.sin(self.t * 8)) * 5) * n   # nhảy nhót theo từng pixel
        elif self.state == "fly":
            yoff = int(math.sin(self.t * 7) * 2) * n            # bay thì nhấp nhô theo nhịp vỗ cánh
        if name == "surprised" and 0 <= recoil < .33:
            yoff += round(math.sin(math.pi * recoil / .33) * 4) * n
        peek = self.state == "peek"
        if peek:
            yoff = -int(self.sh * 0.5 / n) * n               # thụt xuống nửa người, chỉ ló phần đầu lên
        sunk = self.sink > 0
        if sunk:
            yoff = -int(self.sink * self.sh * 0.92 / n) * n  # chìm dần xuống nước
        flip = self.face < 0 and name in ("walk", "run", "jump", "fall", "climb", "cling", "kick", "fly", "fly_carry", "slide",
                                          "takeoff", "landing")

        # bóng
        if not peek and self.state not in ("fly", "hang") and not sunk:
            p.setPen(Qt.NoPen)
            p.setBrush(QtGui.QColor(0, 0, 0, 60))
            shw = int(self.sw * 0.62)
            p.drawEllipse(QtCore.QRect(fx - shw // 2, fy - n, shw, 2 * n))

        p.setOpacity(self.cfg["opacity"])
        if self.pool_lv > 0:
            self._draw_pool(p, fx, fy, back=True)
        if peek or sunk:
            p.setClipRect(0, 0, self.W, fy)                  # phần thụt xuống bị "mép cửa sổ" / mặt nước che mất
        p.save()
        # Đáy ảnh nằm dưới mặt đất một đoạn dư (sprite_margin) để động tác kéo/nhảy không bị cắt; ảnh "curl" là khung thô
        # nên chỉ bù phần hàng đệm phía dưới của khung.
        p.translate(fx, fy - yoff + (n * (1 + getattr(self.spr, "PAD_B", 0)) if name == "curl" else self.sprite_margin))
        if self.tower_balance is not None:
            p.rotate(self._tower_lean())
        elif abs(self.support_lean) > .15 and self.state not in ("roll", "fly", "climb"):
            p.rotate(self.support_lean)
        if self.tower_compression:
            p.scale(1 + 0.3 * self.tower_compression, 1 - self.tower_compression)
        if dip:
            squash = {"pig": .30, "penguin": .22, "owl": .18, "octopus": .25}[self.species]
            p.scale(1 + .13 * dip, 1 - squash * dip)
            if self.species == "owl":
                p.rotate(self.face * 9 * dip)
        if flip:
            p.scale(-1, 1)
        if name == "curl":                                   # quả bóng xoay quanh tâm của nó khi lăn
            cyp = -img.height() + (self.spr.GROUND - self.spr.curl_radius(self.fat_extra)) * n
            p.translate(0, cyp)
            p.rotate(self.roll_ang if self.state == "roll" else 0.0)
            p.translate(0, -cyp)
        if not (sunk and self.sink >= 0.99):                 # chìm hẳn thì không vẽ thân
            p.drawPixmap(-img.width() // 2, -img.height(), img)
            if eating_shortcut and name != "surprised":
                self._draw_shortcut_snack_detail(p, chew)
        p.restore()
        p.setClipping(False)
        if self.pool_lv > 0:
            self._draw_pool(p, fx, fy, back=False)
            if sunk and self.sink >= 0.99 and int(self.t * 1.2) % 4 == 0:       # thỉnh thoảng thò hai con mắt lên mặt nước
                p.setPen(Qt.NoPen)
                for sx in (-3, 3):
                    p.setBrush(QtGui.QColor(252, 250, 255))
                    p.drawRect(fx + sx * n - n, fy - 3 * n, 2 * n, 2 * n)
                    p.setBrush(QtGui.QColor(26, 22, 30))
                    p.drawRect(fx + sx * n - n // 2, fy - 2 * n, n, n)
        p.setOpacity(1.0)
        self._draw_particles(p)
        if getattr(self, "meetup_mark_until", 0) > time.time() and isinstance(self.on, tuple) and self.on[0] == "i":
            color = QtGui.QColor({"penguin": "#b7eaff", "pig": "#f7bdcd", "owl": "#c8dc85", "octopus": "#d4baff"}[self.species])
            p.setPen(Qt.NoPen)
            p.setBrush(color)
            x = int(fx - self.face * self.sw * .45)
            p.drawEllipse(QtCore.QRect(x - 5, fy - 8, 10, 6))
            p.drawEllipse(QtCore.QRect(x + 3, fy - 11, 5, 4))
        if self.state == "sleep" and self.dream_at is not None and self.cur_bubble is None and not self.focus_quiet:
            elapsed = self.t - self.dream_at
            if 0 <= elapsed < 8:
                paint_dream(p, self, elapsed)
        guide = self.hub.owner_play.guide
        hold = guide.hold_progress(self)
        if guide.pet is self or hold is not None:
            center = max(8.0 * n, fy - self.sh - 12 * n)
            size = 4 * n
            p.save()
            if hold is not None:
                ring = QtCore.QRectF(fx - size, center - size, 2 * size, 2 * size)
                p.setPen(QtGui.QPen(QtGui.QColor("#174443"), max(2.0, 1.5 * n)))
                p.setBrush(Qt.NoBrush)
                p.drawEllipse(ring)
                p.setPen(QtGui.QPen(QtGui.QColor("#75e2cb"), max(2.0, 1.5 * n)))
                p.drawArc(ring, 90 * 16, -round(hold * 360 * 16))
            else:
                p.setPen(QtGui.QPen(QtGui.QColor("#174443"), max(1.0, n)))
                p.setBrush(QtGui.QColor("#75e2cb"))
                p.drawPolygon(QtGui.QPolygonF([QtCore.QPointF(fx, center - size), QtCore.QPointF(fx + size, center),
                                               QtCore.QPointF(fx, center + size), QtCore.QPointF(fx - size, center)]))
            p.restore()
        self._draw_bubble(p)
        p.end()

    PAT = {
        "heart": (["..XX..XX.", ".XXXXXXXX", ".XXXXXXXX", "..XXXXXX.", "...XXXX..", "....XX..."], (240, 70, 100)),
        "star": (["..X..", "..X..", "XXXXX", "..X..", "..X.."], (255, 200, 40)),
        "z": (["XXXXX", "...X.", "..X..", ".X...", "XXXXX"], (90, 120, 210)),
        "note": (["..XXXX", "..X..X", "..X...", "..X...", ".XX...", "XXX...", ".X...."], (130, 90, 210)),
        "fish": (["..XXXX..X.", ".XXXXXXXXX", "XXOXXXXXXX", ".XXXXXXXXX", "..XXXX..X."], (90, 160, 230)),
        "drool": (["X", "X", "X"], (140, 200, 255)),
        "puff": ([".XXX.", "XXXXX", ".XXX."], (236, 238, 248)),
        "drop": (["X"], (120, 190, 255)),
        "bubble": ([".XX.", "X..X", ".XX."], (190, 232, 255)),
        "ink": ([".XXXX.", "XXXXXX", "XXXXXX", ".XXXX."], (70, 36, 110)),
        "spray": (["..XX.", ".XXXX", "XXXX.", ".XX.."], (255, 255, 255)),
        "track": (["..XXXXXX.", "XXXXXXXX.", ".XXXXX..."], (255, 255, 255)),
        "flake": ([".X.", "XXX", ".X."], (255, 255, 255)),
        "leaf": (["...XX", "..XXX", ".XLXX", "XXLX.", "XX..."], (118, 184, 82)),
        "feather": ([".XX", "XXL", "XX.", "X.."], (196, 138, 92)),     # lông vũ nhỏ rụng khi cất / hạ / dang cánh
    }

    def _draw_shortcut_snack_detail(self, p, chew):
        n = self.n
        mouth_v = getattr(self.spr, "MOUTH_V", None)
        if mouth_v is None:
            mouth = -round(self.sh * .49)
        else:                                               # loài dựng từ ảnh mẫu: neo theo vị trí thật của mỏ/miệng trên ảnh
            mouth = -round(self.sprite_margin + (1 - mouth_v) * self.spr.IDLE_HEIGHT * n)
        pulse = int(chew * 12) % 2
        chip = QtGui.QColor(self.shortcut_chip_color)

        def pixel(x, y, width, height, color):
            p.fillRect(x * n, mouth + y * n, width * n, height * n, color)

        if self.species == "owl" and 1.45 <= chew < 2.30:
            progress = min(1, (chew - 1.45) / .75)
            x = 6 - round(6 * math.sin(math.pi * progress))
            y = 3 - round(3 * math.sin(math.pi * progress))
            pixel(x, y + 1, 6, 3, QtGui.QColor("#294631"))
            pixel(x + 1, y, 4, 4, QtGui.QColor("#4b864a"))
            pixel(x + 2, y + 1, 3, 1, QtGui.QColor("#a6c46d"))
            pixel(x + 5, y + 3, 2, 1, QtGui.QColor("#695435"))
        elif .30 <= chew < 1.62:
            if self.species == "pig":
                for x in (-11, 7):
                    pixel(x, -1 + pulse, 4, 4, QtGui.QColor("#e9959f"))
                    pixel(x + 1, -1 + pulse, 2, 2, QtGui.QColor("#ffd0cf"))
            x, y = {"pig": (2, 3), "penguin": (1, 2), "owl": (2, 3), "octopus": (-9, 5)}[self.species]
            if self.species == "octopus":
                lift = round(min(1, max(0, (chew - .30) / .55)) * 4)
                x, y = x + lift, y - lift
                pixel(x - 2, y + 2, 6, 3, QtGui.QColor("#63358a"))
                pixel(x - 1, y + 2, 4, 2, QtGui.QColor("#b779d9"))
                pixel(x - 1, y + 3, 2, 1, QtGui.QColor("#f4cdf4"))
            y += pulse
            width = 4 if self.species == "octopus" and chew < 1.1 else 2
            pixel(x, y, width, 2, chip.darker(175))
            pixel(x + 1, y - 1, width - 1, 2, chip)
            pixel(x + 1, y - 1, 1, 1, chip.lighter(165))
        if self.species == "penguin" and 1.2 <= chew < 1.78:
            pixel(3, 3 + round(13 * (chew - 1.2) ** 2), 1, 1, chip.lighter(140))

    def _draw_particles(self, p):
        ps = max(2, self.n)
        p.setPen(Qt.NoPen)
        for q in self.particles:
            remaining = clamp(1 - q["life"] / q["max"], 0, 1)
            if q["kind"] in ("spray", "track", "flake"):
                remaining **= 0.65
            a = int(255 * remaining)
            if q["kind"] == "ripple":
                progress = 1 - remaining
                wave = QtCore.QPointF(q["x"], q["y"])
                p.save()
                p.setBrush(Qt.NoBrush)
                for grow, alpha in ((1.0, 164), (0.72, 102)):
                    radius = self.sw * (0.22 + 0.54 * progress) * grow
                    p.setPen(QtGui.QPen(QtGui.QColor(113, 204, 252, int(alpha * remaining)), max(1, ps // 2)))
                    p.drawEllipse(wave, radius, radius * 0.12)
                p.restore()
                continue
            if q["kind"] == "wind":                                 # vạch gió chạy sau lưng khi lăn
                ln = 6 * ps
                wc = q.get("col", (150, 150, 170))
                p.setBrush(QtGui.QColor(wc[0], wc[1], wc[2], int(170 * clamp(1 - q["life"] / q["max"], 0, 1))))
                x0 = int(q["x"] / ps) * ps
                p.drawRect(x0 if q["d"] < 0 else x0 - ln, int(q["y"] / ps) * ps, ln, max(1, ps // 2 + 1))
                continue
            if q["kind"] == "smoke":                                # cụm khói: phồng to dần và mờ đi
                f = clamp(q["life"] / q["max"], 0, 1)
                rad = (2.5 + 6.5 * f) * ps
                al = int(190 * (1 - f) ** 1.3)
                c0 = QtCore.QPointF(int(q["x"] / ps) * ps, int(q["y"] / ps) * ps)
                p.setBrush(QtGui.QColor(196, 196, 212, al))
                p.drawEllipse(c0, rad, rad * 0.86)
                p.setBrush(QtGui.QColor(244, 244, 252, int(al * 0.9)))
                p.drawEllipse(QtCore.QPointF(c0.x() - rad * 0.22, c0.y() - rad * 0.26), rad * 0.55, rad * 0.45)
                continue
            if q["kind"] == "cloud":                                # đám mây viền xanh nhạt: phồng dần rồi tan
                f = clamp(q["life"] / q["max"], 0, 1)
                big = q.get("big", False)
                rad = ((3.2 + 1.4 * f) if big else (1.8 + 0.9 * f)) * ps
                al = int(240 * clamp(1 - f, 0, 1) ** 1.3)
                c0 = QtCore.QPointF(int(q["x"] / ps) * ps, int(q["y"] / ps) * ps)
                blobs = ((-1.25, 0.2, 0.62), (-0.45, -0.28, 0.9), (0.5, -0.12, 0.78), (1.25, 0.22, 0.58), (0.0, 0.34, 0.95))
                p.setPen(Qt.NoPen)
                for grow, col in ((ps * 0.9, (170, 192, 232)), (0.0, (250, 252, 255))):    # viền, rồi ruột trắng
                    p.setBrush(QtGui.QColor(col[0], col[1], col[2], al))
                    for bx, by, br in blobs:
                        p.drawEllipse(QtCore.QPointF(c0.x() + bx * rad, c0.y() + by * rad), br * rad + grow, br * rad + grow)
                p.setBrush(QtGui.QColor(222, 232, 248, int(al * 0.9)))                      # bóng nhẹ phần đáy
                p.drawEllipse(QtCore.QPointF(c0.x(), c0.y() + 0.5 * rad), 1.5 * rad, 0.35 * rad)
                continue
            if q["kind"] == "spark":                                # sao vàng bốn cánh lấp lánh
                f = clamp(q["life"] / q["max"], 0, 1)
                a = int(255 * min(1.0, math.sin(f * math.pi) * 1.6))
                small = f > 0.65 or f < 0.12
                rows = ([".X.", "XWX", ".X."] if small else ["..X..", "..X..", "XXWXX", "..X..", "..X.."])
                x0 = int(q["x"] / ps) * ps
                y0 = int(q["y"] / ps) * ps
                for ry, row in enumerate(rows):
                    for rx, ch in enumerate(row):
                        if ch != ".":
                            c = (255, 255, 255) if ch == "W" else (255, 208, 64)
                            p.setBrush(QtGui.QColor(c[0], c[1], c[2], a))
                            p.drawRect(x0 + rx * ps, y0 + ry * ps, ps, ps)
                continue
            rows, col = self.PAT[q["kind"]]
            col = q.get("col", col)
            scale = ps * (2 if q["kind"] == "z" and q["life"] > q["max"] * 0.5 else 1)
            x0 = int(q["x"] / ps) * ps
            y0 = int(q["y"] / ps) * ps
            for ry, row in enumerate(rows):
                for rx, ch in enumerate(row):
                    if ch == ".":
                        continue
                    c = ((20, 20, 30) if ch == "O" else (255, 255, 255) if ch == "W" else (112, 168, 222) if ch == "B"
                         else tuple(min(255, v + 70) for v in col) if ch == "L" else col)
                    p.setBrush(QtGui.QColor(c[0], c[1], c[2], a))
                    p.drawRect(x0 + rx * scale, y0 + ry * scale, scale, scale)

    def _draw_bubble(self, p):
        if self.cur_bubble is None:
            return
        n = self.n
        f = QtGui.QFont("Segoe UI", 1)
        f.setPixelSize(int(14 * self.dpi))
        f.setBold(True)
        p.setFont(f)
        fm = QtGui.QFontMetrics(f)
        maxw = int(self.W - 30 * self.dpi)
        rect = fm.boundingRect(QtCore.QRect(0, 0, maxw - 20, 1000), Qt.TextWordWrap | Qt.AlignLeft, self.cur_bubble)
        bw, bh = rect.width() + 24, rect.height() + 16
        bx = (self.W - bw) // 2
        by = max(int(self.H - self.pad - self.sh - bh - 12 * self.dpi), 4)
        b = max(2, n - 1)
        box = QtCore.QRect(bx, by, bw, bh)
        th = BUBBLE_THEME[self.species]
        dark = QtGui.QColor(*th["border"])
        fillc = QtGui.QColor(*th["fill"])
        p.setPen(Qt.NoPen)
        p.setBrush(dark)
        p.drawRect(box.adjusted(-b, -b, b, b))
        p.drawRect(box.adjusted(-b * 2, b, b * 2, -b))      # khoét góc kiểu pixel
        p.setBrush(fillc)
        p.drawRect(box)
        p.drawRect(box.adjusted(-b, b, b, -b))
        # đuôi bong bóng (3 bậc)
        cx = self.W // 2
        for i in range(3):
            w = (3 - i) * 2 * b
            p.setBrush(dark)
            p.drawRect(cx - w // 2 - b, by + bh + i * b, w + 2 * b, b)
            p.setBrush(fillc)
            p.drawRect(cx - w // 2, by + bh + i * b - (b if i == 0 else 0), w, b)
        p.setPen(QtGui.QColor(*th["text"]))
        p.drawText(QtCore.QRectF(box.adjusted(12, 8, -12, -8)), Qt.TextWordWrap | Qt.AlignLeft | Qt.AlignVCenter,
                   self.cur_bubble)
        self._draw_badge(p, box, th)

    def _draw_badge(self, p, box, th):
        """Huy hiệu ở góc trên-trái khung chat: mặt pixel của chính pet đó."""
        ic = max(3, self.n + 1)
        art = BADGE_ART[self.species]
        size = 7 * ic
        x0 = max(2 * ic, box.left() - 3 * ic)
        y0 = max(2 * ic, box.top() - 3 * ic)
        p.setPen(Qt.NoPen)
        p.setBrush(QtGui.QColor(*th["border"]))
        p.drawRect(x0 - ic, y0 - ic, size + 2 * ic, size + 2 * ic)
        p.setBrush(QtGui.QColor(*th["badge_bg"]))
        p.drawRect(x0, y0, size, size)
        for y, row in enumerate(art):
            for x, ch in enumerate(row):
                if ch != ".":
                    p.setBrush(QtGui.QColor(*th["icon"][ch]))
                    p.drawRect(x0 + x * ic, y0 + y * ic, ic, ic)

    # ------------------------------------------------------------------ chuột
    def mousePressEvent(self, e):
        self._set_tick_rates(33, 250)
        if e.button() == Qt.LeftButton:
            if self.hub.owner_play.enabled and not self.seek:
                self.guide_pressed = True
                self.hub.owner_play.guide.begin_press(self)
                return
            cx, cy = winutil.cursor_pos()
            self.dragging = True
            self.drag_start = (cx, cy)
            self.drag_off = (cx - self.px, cy - self.y)
            self.drag_hist.clear()
            self.drag_hist.append((time.time(), cx, cy))
            self.shake_revs.clear()
            self.shake_dir = 0
            self.shake_lastx = cx
            self.prev_state = self.state
        elif e.button() == Qt.RightButton:
            mode = self.hub.owner_play
            if not mode.enabled or self.seek:
                self.show_menu()
            else:
                mode.guide.begin_lift(self)

    def mouseMoveEvent(self, e):
        guide = self.hub.owner_play.guide
        if guide.is_lifting(self):
            guide.move_lift(self)
            return
        if self.guide_pressed:
            guide.move_press(self)
            return
        if not self.dragging:
            return
        cx, cy = winutil.cursor_pos()
        if self.state != "drag" and math.hypot(cx - self.drag_start[0], cy - self.drag_start[1]) > 6:
            self._set("drag", 9999)
            self.on = None
            self.auto_sleep = False
            self.vy = 0
            self.bump_anger(5)                                      # bị bế lên là bực
            self.hang_on = None
        if self.state == "drag":
            self.px = cx - self.drag_off[0]
            self.y = cy - self.drag_off[1]
            self.drag_hist.append((time.time(), cx, cy))
            dxs = cx - self.shake_lastx
            if abs(dxs) > 25:                                  # đếm số lần đổi chiều = lắc pet
                d = 1 if dxs > 0 else -1
                if self.shake_dir and d != self.shake_dir:
                    self.shake_revs.append(time.time())
                self.shake_dir = d
                self.shake_lastx = cx

    def mouseReleaseEvent(self, e):
        if e.button() == Qt.RightButton:
            if self.hub.owner_play.guide.end_lift(self):
                self.show_menu()
            return
        if e.button() == Qt.LeftButton and self.guide_pressed:
            self.guide_pressed = False
            self.hub.owner_play.guide.end_press(self)
            return
        if e.button() != Qt.LeftButton or not self.dragging:
            return
        self.dragging = False
        if self.state == "drag":
            h = list(self.drag_hist)
            vx = vy = 0.0
            if len(h) >= 2 and h[-1][0] - h[0][0] > 0.01:
                dt = h[-1][0] - h[0][0]
                vx, vy = (h[-1][1] - h[0][1]) / dt, (h[-1][2] - h[0][2]) / dt
            self.vx = clamp(vx, -900, 900)
            self.vy = clamp(vy, -900, 900)
            self.vx *= 0.8
            now_ = time.time()
            self.shaken = len([t for t in self.shake_revs if now_ - t < 1.6]) >= 5
            self.thrown = self.shaken or math.hypot(self.vx, self.vy) > 450
            if self.shaken:
                self.bump_anger(20)                                 # bị lắc: phẫn nộ
                if self.sp.get("swim"):                             # bạch tuộc bị lắc thì phun mực
                    self.emit("ink", 4)
                    self.say(random.choice(self.MSG["ink_escape"]), 3, priority=True, sound="alert")
            self.st["happy"] = clamp(self.st["happy"] + 2, 0, 100)
            if self.can_fly and not self.shaken and self.glide_down():     # cú xoè cánh lượn xuống thay vì rơi
                return
            self._set("fall", 99)
        else:
            self.on_click()

    def wheelEvent(self, e):
        guide = self.hub.owner_play.guide
        if guide.mouse_wheel.target is not None and guide.pet is self:
            e.accept()
        elif guide.wheel(self, e.angleDelta().y()):
            e.accept()
        else:
            super().wheelEvent(e)

    def _try_habit(self):
        now = time.monotonic()
        if (now < self.next_habit or self.on is None or self.focus_quiet or self.foods or self.errand or self.seek
                or self.hub.owner_play.busy(self)):
            return False
        if self.species == "penguin" and self.habits.learned("slide") and self.cfg.get("slide", True):
            direction = self._runway_direction()
            if direction is None:
                return False
            self.start_slide(direction=direction, dur=1.15, quiet=True)
            self.wait_after_slide = True
        elif self.species == "pig" and self.habits.learned("ball") and self.ball is None:
            self.toggle_ball(learn=False)
        elif self.species == "owl" and self.habits.learned("nod"):
            # cú học được thói quen: hay tự ngủ gật như người dùng đã chỉ
            self.do_nod(auto=True)
        elif self.sp.get("greedy") and self.habits.learned("count"):
            self.do_count(auto=True)
        else:
            return False
        self.next_habit = now + 300
        return True

    def on_click(self):
        if self.seek and self.state == "peek":                 # trò trốn tìm: bấm trúng pet = tìm thấy
            self.seek = None
            self.st["seek_wins"] = self.st.get("seek_wins", 0) + 1
            self._set("happy", 2.2)
            self.emit("heart", 4)
            self.emit("star", 3)
            self.say(random.choice(self.MSG["found"]).format(k=self.st["seek_wins"]), 4, priority=True, sound="happy")
            return
        if self.state == "sleep":
            self.wake("Ưm... đang ngủ mà!", sound="yawn")
            return
        now = time.time()
        if self.species == "penguin":
            self.habits.reward_slide(time.monotonic())
        self.click_times.append(now)
        if self.sp["temper"]:                                  # cánh cụt phẫn nộ: bị chọc là nổi nóng
            self.bump_anger(7)
            if self.anger >= 80 or len([t for t in self.click_times if now - t < 3.0]) >= 3:
                self.click_times.clear()
                self.tantrum()
                return
            self._set("angry", 1.2)
            self.emit("puff", 2)
            self.say(random.choice(self.MSG["click"]), 2.5, priority=True, sound="alert")
            return
        if self.species == "owl" and self._owl_click(now):     # cú lười: gật gù chứ không nhảy cẫng
            return
        if self.sp.get("greedy") and self._octopus_click(now):  # bạch tuộc tham lam: đòi xu, chọc nhiều thì phun mực trốn
            return
        if self.cfg["react_mouse"] and len([t for t in self.click_times if now - t < 3.5]) >= 5:
            self.click_times.clear()                           # bị chọc quá nhiều -> giận
            self._set("angry", 2.4)
            self.emit("star", 2)
            self.say(random.choice(self.MSG["angry"]), 3.5, priority=True, sound="alert")
            return
        self.st["happy"] = clamp(self.st["happy"] + 3, 0, 100)
        self.emit("heart", 3)
        self.say(random.choice(self.MSG["click"]), 2.5, priority=True, sound="click")
        if self.on is not None:
            self._set("happy", 1.4)
            self.squash = -0.2

    # ------------------------------------------------------------------ ham ăn

    # ------------------------------------------------------------------ béo lên / tập thể dục

    # ------------------------------------------------------------------ chơi với app

    # ---- trốn tìm

    # ---- ló đầu, gõ cửa, câu cá

    # ------------------------------------------------------------------ nhờ pet mở app / biểu tượng rung
    def ask_open(self):
        from command_ui import CommandBox

        foreground = winutil.foreground()
        browser_window = foreground if foreground and foreground[2] in winutil.BROWSERS else None
        dlg = QtWidgets.QDialog()
        dlg.setWindowTitle("Nhờ pet làm việc")
        dlg.resize(600, 120)
        layout = QtWidgets.QVBoxLayout(dlg)
        box = CommandBox(self.hub, lambda text, confirm: self.run_command(text, confirm_expense=confirm), dlg,
                         browser_window=browser_window)
        layout.addWidget(box)
        box.submitted.connect(dlg.accept)
        dlg.setWindowFlags(dlg.windowFlags() | Qt.WindowStaysOnTopHint)
        dlg.show()
        try:   # mẹo nhỏ: bấm nhả phím Alt để Windows cho phép cửa sổ này giành tiêu điểm
            ctypes.windll.user32.keybd_event(0x12, 0, 0, 0)
            ctypes.windll.user32.keybd_event(0x12, 0, 2, 0)
            ctypes.windll.user32.SetForegroundWindow(int(dlg.winId()))
        except Exception:
            pass
        dlg.activateWindow()
        dlg.raise_()
        box.edit.setFocus()
        dlg.exec_()

    def run_command(self, text, *, confirm_expense=None, use_self_for_macro=False):
        """Hiểu câu người dùng gõ rồi làm: điều khiển pet, tính toán, hẹn giờ, ghi chú, mở app, tìm trên Chrome."""
        self._wake_for()
        if self.friends is not None and self.friends.route(text, self, confirm_expense=confirm_expense):
            return
        cmd = commands.route(text, self.cfg, macros=self.hub.cfg.get("macros", {}))
        if cmd is None:
            return
        k = cmd["kind"]
        if k == "say":
            self.say(cmd["text"], 4, priority=True)
        elif k == "pet":
            tgt = self.role_pet(ROLE_OF[cmd["name"]]) if cmd["name"] in ROLE_OF else self
            getattr(tgt, cmd["name"])()
        elif k == "remind":
            self.role_pet("remind").do_add_reminder(cmd)
        elif k == "macro":
            (self if use_self_for_macro else self.role_pet("macro")).run_macro(cmd["name"])
        elif k in ("expense", "budget", "plan", "recurring"):
            if k == "expense" and confirm_expense is not None and not confirm_expense(cmd):
                return
            self.role_pet("money").do_ledger_cmd(cmd)
        elif k == "calc":
            self.emit("star", 2)
            self.say(cmd["text"], 7, priority=True, sound="ding")
        elif k == "timer":
            self.timers.append((time.time() + cmd["secs"], cmd["label"]))
            what = "" if cmd["label"] == cmd["nice"] else f" ({cmd['label']})"
            self.say(f"Ok! Mình sẽ báo sau {cmd['nice']}{what}!", 4, priority=True, sound="click")
        elif k == "note":
            self.st["notes"].append({"t": datetime.now().strftime("%d/%m %H:%M"), "text": cmd["text"]})
            save_json(self.state_file, self.st)
            self.say("Đã ghi lại rồi nha!", 2.5, priority=True, sound="click")
        elif k == "feed":
            self.drop_food(cmd["food"] or random.choice([k for k in FOODS if k != "coin"]),
                       at=(self.px + (self.face or 1) * 150 * self.u, self.y - 240 * self.u))
        elif k == "app":
            self.start_errand(cmd["query"])
        elif k == "web":
            self.start_web(cmd)

    # ------------------------------------------------------------------ biểu tượng desktop / ứng dụng

    # ------------------------------------------------------------------ leo trèo

    # ------------------------------------------------------------------ tương tác mở rộng
    def enterEvent(self, e):
        self.hover = True
        self._set_tick_rates(33, 250)

    def leaveEvent(self, e):
        self.hover = False

    def mouseDoubleClickEvent(self, e):
        if self.hub.owner_play.enabled and not self.seek:
            return
        if e.button() == Qt.LeftButton and self.state not in ("sleep", "drag"):
            self.dragging = False
            self.do_twirl()

    def _mouse_ai(self, dt):
        """Pet phản ứng với con trỏ: vuốt ve khi rê chuột lên, giật mình khi chuột lao tới."""
        if not self.cfg["react_mouse"] or self.on is None or self.hub.owner_play.guide.controls(self):
            self.cursor_prev = None
            return
        now = time.time()
        cx, cy = winutil.cursor_pos()
        self._tick_cursor = (cx, cy)
        speed = 0.0
        if self.cursor_prev is not None:
            speed = math.hypot(cx - self.cursor_prev[0], cy - self.cursor_prev[1]) / max(now - self.cursor_prev[2], 0.001)
        self.cursor_prev = (cx, cy, now)

        if self.hover and not self.dragging and self.state not in ("sleep", "drag"):
            self.hover_t += dt
            if self.hover_t > 0.8 and now - self.pet_cd > 1.8:      # để chuột trên pet = vuốt ve
                self.pet_cd = now
                if self.species == "penguin" and speed > 5:
                    self.habits.reward_slide(time.monotonic())
                self.bump_anger(-4)                                 # vuốt ve làm dịu cơn giận
                self.st["happy"] = clamp(self.st["happy"] + 2, 0, 100)
                self.emit("heart", 2)
                if self.species == "owl":
                    self._owl_petted()                              # cú: thư giãn rồi thiếp đi
                elif self.sp.get("greedy"):
                    self._octopus_petted()                          # bạch tuộc: tính phí
                elif self.state != "happy":
                    self._set("happy", 1.5)
                if random.random() < 0.35 and self.state != "sleep":
                    self.say(random.choice(self.MSG["pet"]), 2.5, sound="happy")
            return
        self.hover_t = 0.0
        self.pet_streak = 0 if time.time() - self.pet_cd > 4.0 else getattr(self, "pet_streak", 0)

        free = self.state in ("idle", "walk", "run", "sit", "look", "wave", "stretch", "happy", "think", "laugh", "peck")
        near = math.hypot(cx - self.px, cy - (self.y - self.sh / 2))
        if free and speed > 1800 * self.u and near < 170 * self.u and now - self.startle_cd > 7:
            self.startle_cd = now                                  # chuột lao tới nhanh -> giật mình nhảy lùi
            sign = 1 if cx < self.px else -1
            self.vx = sign * 240 * self.u
            self.vy = -460 * self.u
            self.on = None
            self.squash = -0.2
            self._set("startle", 1.0)
            self.say(random.choice(self.MSG["startle"]), 2.5, priority=True, sound="click", ambient=True)
            if self.sp.get("swim"):
                self.emit("ink", 2)                                 # giật mình thì phun mực

    def on_hotkey(self, hid=1):
        if hid == 2:
            self.ask_open()
            return
        if hid == 3:
            self.open_panel()
            return
        self.toggle_hidden()
        if not self.hidden_by_user:
            self.say(random.choice(["Mình đây!", "Tèn ten!", "Mình quay lại rồi nè!"]), 2.5, priority=True,
                     sound="click")

    def on_hotkey_failed(self, spec):
        self.say(f"Phím tắt {spec.title()} không dùng được (sai cú pháp hoặc ứng dụng khác đang giữ).", 6,
                 priority=True, sound="alert")

    def on_copy(self):
        now = time.time()
        if not self.cfg["react_windows"] or now - self.last_copy < 25 or self.state in ("sleep", "drag"):
            return
        self.last_copy = now
        if random.random() < 0.5:
            self.say(random.choice(self.MSG["copy"]), 3, sound="click")

    def _wake_for(self):
        if self.state == "sleep":
            self.wake()

    # ------------------------------------------------------------------ nước: ngụp lặn, tia nước, bong bóng, mực (bạch tuộc)

    # ---- cú gắp bạn bay cùng

    # ---- bạch tuộc cõng bạn lướt nửa người trên mặt nước

    # ---- sổ chi tiêu (bạch tuộc giữ sổ, cũng là sổ kế hoạch chi tiêu của bạn)

    # ---- tham lam: nhặt xu, kho báu

    # ------------------------------------------------------------------ nóng nảy (cánh cụt phẫn nộ)

    def chat_now(self):
        self._wake_for()
        if random.random() < 0.25:
            self.tell_joke()
            return
        lines = self.MSG["chat"] + (self.MSG["chat_food"] * 2 if self.cfg["foodie"] else [])
        self.say(random.choice(lines), 6, priority=True)
        if self.on is not None and self.state in ("idle", "walk", "run", "sit", "look"):
            self._set(random.choice(("idle", "look", "wave", "think")), 2.5)

    def tell_joke(self):
        self._wake_for()
        joke = random.choice(self.MSG["joke"])
        if self.on is not None:
            self.joke_pending = joke
            self._set("think", 2.0)
            self.say("Để mình nghĩ xem...", 2.0, priority=True)
        else:
            self.say(joke, 7, priority=True, sound="happy")

    def compliment(self):
        self._wake_for()
        self.emit("heart", 4)
        if self.on is not None:
            self._set("happy", 2.0)
        self.say(random.choice(self.MSG["compliment"]), 5, priority=True, sound="happy")

    def tell_time(self):
        self._wake_for()
        d = datetime.now()
        wd = ["Thứ Hai", "Thứ Ba", "Thứ Tư", "Thứ Năm", "Thứ Sáu", "Thứ Bảy", "Chủ Nhật"][d.weekday()]
        self.say(f"Bây giờ là {d.hour} giờ {d.minute:02d} phút. {wd}, ngày {d.day}/{d.month}.", 6,
                 priority=True, sound="ding")

    # ------------------------------------------------------------------ menu

    # ------------------------------------------------------------------ tương tác nuôi

    def call_here(self):
        if self.state == "sleep":
            self.wake()
        self.follow_until = time.time() + 20
        if self.on is not None:
            self._set("run", 20)
        self.say("Mình tới đây!", 2.5, priority=True)

    def call_group(self):
        if self.friends is not None:
            self.friends.call_group()
        else:
            self.call_here()

    def go_sleep(self):
        self.auto_sleep = False
        if self.on is not None:
            self._set("sleep", 9999)
            self.say(random.choice(self.MSG["sleepgo"]), 2.5, priority=True)

    # ------------------------------------------------------------------ hẹn giờ / ghi chú

    # ------------------------------------------------------------------ trợ thủ: macro / dọn dẹp / nhắc việc / thông báo

    # ---- macro (cánh cụt)

    # ---- dọn thư mục Tải xuống (heo)

    # ---- nhắc việc có giờ (cú)

    # ---- thông báo của trình duyệt (cú đọc lại)

    # ------------------------------------------------------------------ tick chậm (1 giây)
    def slow_tick(self):
        self.slow_n += 1
        now = time.time()

        if self.slow_n % 2 == 0:
            self.check_foreground()
        if self.slow_n % 5 == 0:
            self.check_system()
        if self.slow_n % 6 == 0 or (self is self.hub and getattr(self, "shortcut_bite_effects", None)):
            self.refresh_icons()
        self._meetup_tick(now)
        self._shortcut_snack_auto(now)
        if self.slow_n % 30 == 0:
            self.st["last_seen"] = now
            save_json(self.state_file, self.st)
            cutoff = time.monotonic() - 120.0
            if hasattr(self.frames, "cleanup_idle"):
                self.frames.cleanup_idle(cutoff)
            if self.frames_soft is not None and hasattr(self.frames_soft, "cleanup_idle"):
                self.frames_soft.cleanup_idle(cutoff)

        # hẹn giờ
        for item in list(self.timers):
            if now >= item[0]:
                self.timers.remove(item)
                self.say(f"Hết giờ rồi! ({item[1]})", 8, priority=True, sound="alert", during_focus=True)
                self.emit("star", 5)
        self._pomo_tick(now)

        # nhắc nhở
        if self.ncfg["reminders"] and self.is_notifier():
            for key, due in list(self.next_remind.items()):
                if now >= due:
                    self.say(random.choice(self.MSG[key]), 6, sound="ding")
                    self.next_remind[key] = now + self.cfg["remind_minutes"][key] * 60

        # báo giờ
        d = datetime.now()
        if self.ncfg["chime"] and self.is_notifier() and d.minute == 0 and d.hour != self.last_chime_hour:
            self.last_chime_hour = d.hour
            self.say(f"Bây giờ là {d.hour} giờ rồi!", 5, sound="ding")
        if self.is_notifier():
            self._assistant_tick(now)
        if self.sp.get("greedy"):
            self._ledger_tick(now)

        # nhắc theo chỉ số
        if now - self.last_hint > 120 and self.state != "sleep":
            self.last_hint = now
            if self.st["hunger"] < 25:
                self.say(random.choice(self.MSG["hungry"]), 5)
            elif self.st["happy"] < 25:
                self.say(random.choice(self.MSG["bored"]), 5)
            elif self.st["energy"] < 25:
                self.say(random.choice(self.MSG["sleepy"]), 5)

        guided = self.hub.owner_play.guide.controls(self)
        if not guided:
            self._food_personality(now, d)
        self._check_fat(now)
        idle = winutil.idle_seconds()
        self._user_idle_s = idle
        if not guided and self.prev_idle > 600 and idle < 3 and self.cfg["chatty"] and self.state not in ("sleep", "drag"):
            self.say(random.choice(self.MSG["back"]), 4, sound="happy")
            if self.on is not None:
                self._set("wave", 2.0)
        self.prev_idle = idle
        if not guided and not self.focus_quiet and self.cfg["chatty"] and self.state not in ("sleep", "drag") and not self.hidden_by_user \
                and not self.auto_hidden:
            if now >= self.next_chat and self.cur_bubble is None and idle < 120:
                self.next_chat = now + random.uniform(90, 220)
                self.chat_now()
            if (d.hour >= 23 or d.hour < 4) and now - self.last_late > 1800:
                self.last_late = now
                self.say(random.choice(self.MSG["late"]), 6, sound="ding")
            if len(self.win_keys) > 14 and now - self.last_wincount > 900:
                self.last_wincount = now
                self.say(random.choice(self.MSG["manywin"]), 5)

    def _schedule_reminders(self):
        now = time.time()
        self.next_remind = {k: now + v * 60 for k, v in self.cfg["remind_minutes"].items() if v > 0}

    def greet(self):
        h = datetime.now().hour
        key = "morning" if 4 <= h < 11 else "noon" if h < 14 else "evening" if h < 18 else "night"
        self.say(random.choice(self.MSG[key]), 5, sound="happy")

    def _apply_offline_decay(self):
        last = self.st.get("last_seen") or 0
        if last:
            mins = clamp((time.time() - last) / 60.0, 0, 600)
            self.st["hunger"] = clamp(self.st["hunger"] - mins * 0.3, 10, 100)
            self.st["happy"] = clamp(self.st["happy"] - mins * 0.2, 10, 100)
            self.st["energy"] = clamp(self.st["energy"] + mins * 0.5, 0, 100)
            self.st["weight"] = clamp(self.st.get("weight", 0.0) - mins * 0.05, 0, 100)   # lúc tắt máy pet vẫn đốt mỡ chậm

    # ------------------------------------------------------------------ phản ứng theo ứng dụng

    # ------------------------------------------------------------------ giám sát hệ thống

    # ------------------------------------------------------------------ khay hệ thống / thoát
    def _setup_tray(self):
        self.tray = QtWidgets.QSystemTrayIcon(QtGui.QIcon(self.frames["idle"][0][0]), self)
        self.tray.setToolTip(f"{APP_NAME} — bấm để mở Bảng điều khiển")
        menu = QtWidgets.QMenu()
        menu.addAction("Bảng điều khiển", self.open_panel)
        menu.addAction("Cài đặt...", self.open_settings)
        menu.addAction("Sổ chi tiêu...", lambda: self.role_pet("money").open_ledger())
        menu.addAction("Ghi nhanh thu / chi...", lambda: self.role_pet("money").quick_expense_dialog())
        menu.addAction("Thêm nhắc việc...", lambda: self.role_pet("remind").add_reminder_dialog())
        menu.addSeparator()
        menu.addAction("Hiện / Ẩn các bạn", self.toggle_hidden)
        menu.addAction("Gọi các bạn lại đây", self.call_group)
        menu.addSeparator()
        menu.addAction("Thoát", self.quit_app)
        self.tray_menu = menu
        self.tray.setContextMenu(menu)
        self.tray.activated.connect(lambda r: self.open_panel() if r == QtWidgets.QSystemTrayIcon.Trigger else None)
        self.tray.show()

    def toggle_hidden(self):
        if self.friends:
            self.friends.toggle_hidden()
            return
        self.hidden_by_user = not self.hidden_by_user
        if self.hidden_by_user:
            self.hide()
        elif not self.auto_hidden:
            self.show()

    def quit_app(self):
        if self.companion:
            self.main.quit_app()
            return
        self.owner_play.set_enabled(False)
        self.desktop_weather.stop()
        self.st["last_seen"] = time.time()
        save_json(self.state_file, self.st)
        save_json(self.settings_file, self.cfg)
        self.ball_close()
        if self.friends:
            self.friends.shutdown()
        if self.watcher is not None:
            self.watcher.stop()
        if self.hk is not None:
            self.hk.stop()
        if self.tray is not None:
            self.tray.hide()
        self.app.quit()




def selftest():
    """Tự kiểm tra (dùng sau khi đóng gói .exe): thử nạp các thư viện, dựng cả bốn pet vài giây, ghi kết quả ra data/selftest.txt."""
    import traceback
    report = []
    code = 0
    try:
        import numpy  # noqa: F401
        import PIL  # noqa: F401
        import win32gui  # noqa: F401
        report.append("thư viện cơ bản: ok")
        from winrt.windows.ui.notifications.management import UserNotificationListener  # noqa: F401
        report.append("đọc thông báo Windows (winrt): ok")
        QtWidgets.QApplication.setAttribute(Qt.AA_DisableHighDpiScaling, True)
        app = QtWidgets.QApplication(sys.argv)
        app.setQuitOnLastWindowClosed(False)
        pet = Pet(app)
        pig, owl, octo = Pet(app, "pig", main=pet), Pet(app, "owl", main=pet), Pet(app, "octopus", main=pet)
        pet._friends_obj = friends.Friends(pet, [pig, owl, octo], FOODS)
        QtCore.QTimer.singleShot(4000, app.quit)
        app.exec_()
        report.append(f"dựng 4 pet và chạy 4 giây: ok (frozen={FROZEN}, thư mục dữ liệu={DATA})")
    except Exception:
        code = 1
        report.append("LỖI:\n" + traceback.format_exc())
    (DATA / "selftest.txt").write_text("\n".join(report), encoding="utf-8")
    os._exit(code)          # thoát thẳng: tránh lỗi dọn dẹp Qt/winrt lúc tắt trong bản đóng gói


def main():
    if "--selftest" in sys.argv:
        sys.exit(selftest())
    # chỉ cho phép một bản chạy cùng lúc; mở lại chương trình khi đang chạy = mở Bảng điều khiển của bản đang chạy
    import win32event
    import win32api
    import winerror
    from PyQt5 import QtNetwork
    QtWidgets.QApplication.setAttribute(Qt.AA_DisableHighDpiScaling, True)
    app = QtWidgets.QApplication(sys.argv)
    app.setApplicationDisplayName(APP_NAME)
    app.setQuitOnLastWindowClosed(False)
    mutex = win32event.CreateMutex(None, False, "PenguinPet_SingleInstance")
    if win32api.GetLastError() == winerror.ERROR_ALREADY_EXISTS:
        sock = QtNetwork.QLocalSocket()
        sock.connectToServer(IPC_NAME)
        if sock.waitForConnected(1500):
            sock.write(b"panel")
            sock.flush()
            if sock.bytesToWrite():
                sock.waitForBytesWritten(1500)
            sock.waitForReadyRead(2000)
        os._exit(0)
    pet = Pet(app)
    pig = Pet(app, "pig", main=pet)
    owl = Pet(app, "owl", main=pet)
    octo = Pet(app, "octopus", main=pet)
    pet._friends_obj = friends.Friends(pet, [pig, owl, octo], FOODS)
    server = QtNetwork.QLocalServer()                              # nhận tín hiệu "mở bảng điều khiển" từ lần mở lại
    QtNetwork.QLocalServer.removeServer(IPC_NAME)
    server.listen(IPC_NAME)

    def on_connection():
        conn = server.nextPendingConnection()
        if conn is not None:
            if not conn.bytesAvailable():
                conn.waitForReadyRead(500)
            data = bytes(conn.readAll())
            if b"panel" in data:
                pet.open_panel()
                conn.write(b"ok")
                conn.flush()
                if conn.bytesToWrite():
                    conn.waitForBytesWritten(500)
            conn.close()

    server.newConnection.connect(on_connection)
    pet._ipc_server = server
    code = app.exec_()
    del mutex
    sys.stdout and sys.stdout.flush()
    os._exit(code)          # thoát thẳng: dữ liệu đã lưu trong quit_app; tránh lỗi dọn dẹp Qt/winrt lúc tắt


if __name__ == "__main__":
    main()
