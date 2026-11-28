"""Menu chuột phải, cài đặt nhanh, phím tắt, ngủ tập trung."""
from common import *  # noqa: F401,F403


class MenuMixin:
    def change_hotkey(self, which="hotkey"):
        label = "ẩn/hiện pet" if which == "hotkey" else "gọi pet làm việc"
        text, ok = QtWidgets.QInputDialog.getText(
            None, f"Phím tắt {label}",
            "Nhập phím tắt, ví dụ:  ctrl+alt+p   hoặc   f9   hoặc   ctrl+shift+space\n"
            "(được dùng: ctrl, alt, shift, win + một chữ/số, F1..F12, space, enter, home, end...)",
            text=self.cfg[which])
        if not ok or not text.strip():
            return
        spec = text.strip().lower()
        if parse_hotkey(spec) is None:
            self.say("Phím tắt không hợp lệ, mình giữ nguyên phím cũ.", 4, priority=True)
            return
        self.cfg[which] = spec
        save_json(self.settings_file, self.cfg)
        self.hk.set_spec(1 if which == "hotkey" else 2, spec)
        self.say(f"Đã đổi phím tắt thành {spec.title()}!", 4, priority=True, sound="click")

    def show_menu(self):
        m = QtWidgets.QMenu()
        m.setAttribute(Qt.WA_DeleteOnClose)
        s = self.st
        hdr = m.addAction(f"{self.sp['name']}:  No {int(s['hunger'])}%  |  Vui {int(s['happy'])}%  |  Sức {int(s['energy'])}%"
                          f"  |  {FAT_LABELS[self.fat_lv]}" + (f"  |  Giận {int(self.anger)}%" if self.sp["temper"] else "")
                          + (f"  |  Xu {self.st.get('coins', 0)}" if self.sp.get("greedy") else ""))
        hdr.setEnabled(False)
        m.addSeparator()
        fm = m.addMenu("Cho ăn (thả đồ ăn xuống chỗ con trỏ)")
        for key, spec in FOODS.items():
            if key == "coin":
                continue
            fm.addAction(spec["name"], lambda _=False, k=key: self.drop_food(k))
        fm.addSeparator()
        fm.addAction("Đút cá trực tiếp", self.feed)
        m.addAction("Ăn shortcut", self._eat_nearest_shortcut)
        self._shortcut_snack_menu(m.addMenu("Chọn shortcut để ăn"))
        m.addAction("Chơi cùng", self.play)
        m.addAction("Gọi lại đây", self.call_here)
        if self.state == "sleep":
            left = ""
            if self.focus_until:
                left = f" (còn {max(1, int((self.focus_until - time.time()) / 60 + 0.5))} phút)"
            m.addAction("Đánh thức" + left, lambda: self.wake("Ơ... mấy giờ rồi?", sound="yawn", force=True))
        else:
            m.addAction("Cho đi ngủ", self.go_sleep)
        fm2 = m.addMenu("Ngủ yên để tập trung...")
        for label, mins in (("15 phút", 15), ("30 phút", 30), ("45 phút", 45), ("1 tiếng", 60),
                            ("2 tiếng", 120), ("4 tiếng", 240)):
            fm2.addAction(label, lambda _=False, v=mins: self.focus_sleep(v))
        fm2.addAction("Nhập số phút khác...", self.focus_sleep_custom)
        m.addSeparator()

        am = m.addMenu("Làm trò")
        for label, fn in (("Nhảy múa", self.do_dance), ("Lộn nhào", self.do_twirl), ("Vẫy chào", self.do_wave),
                          ("Vươn vai", self.do_stretch), ("Cười ha hả", self.do_laugh),
                          ("Giả vờ giận", self.do_angry), ("Leo trèo", self.go_climb),
                          ("Ghé biểu tượng desktop", self.go_icon),
                          ("Bay lên", self.do_fly),
                          ("Tập thể dục (đốt mỡ)", self.do_exercise),
                          ("Nhờ pet làm việc...", self.ask_open)):
            am.addAction(label, fn)
        if self.species == "penguin":
            am.addAction("Trượt băng tuyết", lambda: self.start_slide())
        elif self.species == "pig":
            am.addAction("Cuộn tròn rồi lăn", self.do_roll)
        if self.species == "owl":
            am.addAction("Ngủ gật", self.do_nod)
            am.addAction("Dang cánh", self.do_spread)
        if self.sp["temper"]:
            am.addAction("Xoa dịu cơn giận", self.calm_down)
            am.addAction("Nổi cơn thịnh nộ!", self.tantrum)
        if self.sp.get("swim"):
            am.addAction("Ngụp lặn", self.do_dive)
            am.addAction("Sang cửa sổ / biểu tượng khác", self.do_hop_surface)
            am.addAction("Phun mực", self.do_ink)
            am.addAction("Đếm xu trong kho báu", self.tell_coins)
            am.addAction("Ngồi đếm xu", self.do_count)
        sp = m.addMenu("Nói chuyện")
        sp.addAction("Nói gì đó đi", self.chat_now)
        sp.addAction("Kể chuyện cười", self.tell_joke)
        sp.addAction("Khen mình đi", self.compliment)
        sp.addAction("Mấy giờ rồi?", self.tell_time)

        cm = m.addMenu("Chơi với app")
        cm.addAction("Cất bóng" if self.ball else "Chơi bóng", self.toggle_ball)
        for label, fn in (("Trốn tìm", self.start_hide_seek),
                          ("Gõ cửa sổ", self.do_knock), ("Ló đầu", self.do_peek)):
            cm.addAction(label, lambda _=False, f=fn: f())

        tm = m.addMenu("Hẹn giờ")
        tm.addAction("Đặt hẹn giờ...", self.set_timer)
        if self.pomo:
            tm.addAction("Dừng Pomodoro", self.stop_pomo)
        else:
            tm.addAction("Bắt đầu Pomodoro (25/5)", self.start_pomo)
        if self.sw_start is None:
            tm.addAction("Bấm giờ: bắt đầu", self.sw_toggle)
        else:
            tm.addAction("Bấm giờ: dừng và xem", self.sw_toggle)
        if self.timers or self.pomo:
            tm.addAction("Đang chạy: xem còn bao lâu", self.show_remaining)

        nm = m.addMenu("Ghi chú")
        nm.addAction("Ghi chú nhanh...", self.add_note)
        nm.addAction("Xem ghi chú", self.show_notes)

        lm = m.addMenu("Mở nhanh")
        for sc in self.cfg["shortcuts"]:
            lm.addAction(sc["name"], lambda t=sc["target"]: self.launch(t))
        lm.addSeparator()
        lm.addAction("Thêm lối tắt...", self.add_shortcut)
        lm.addAction("Xoá hết lối tắt", self.clear_shortcuts)

        if self.friends is not None:
            self.friends.build_menu(m, self)
        self._assistant_menu(m)

        m.addAction("Bảng điều khiển...", self.open_panel)
        m.addAction("Cài đặt...", self.open_settings)

        m.addSeparator()
        if self.friends:
            m.addAction("Cho đi nghỉ", lambda: self.friends.set_enabled(self, False))
        else:
            m.addAction("Ẩn pet", self.toggle_hidden)
        m.addAction("Thoát", self.quit_app)
        m.exec_(QtGui.QCursor.pos())

    def _eat_nearest_shortcut(self):
        if not self.cfg["desktop_icons"]:
            self.say("Bật tương tác biểu tượng desktop trong Cài đặt để mình đi ăn nhé.", 4, priority=True)
            return
        target = next(iter(self._shortcut_snack_targets(time.time())), None)
        if target is None:
            self.say("Mình chưa thấy shortcut có thể tới. Thử để lộ desktop nhé.", 4, priority=True)
            return
        self._choose_shortcut_snack(target.key[1])

    def _shortcut_snack_menu(self, menu):
        if not self.cfg["desktop_icons"]:
            menu.addAction("Bật tương tác biểu tượng desktop trong Cài đặt").setEnabled(False)
            return
        names = sorted({icon["name"] for icon in self.icons}, key=str.casefold)
        if not names:
            menu.addAction("Chưa thấy biểu tượng desktop").setEnabled(False)
            return
        current = self.on[1] if isinstance(self.on, tuple) and self.on[0] == "i" else None
        if current in names:
            menu.addAction(f"Ăn ngay: {current.replace('&', '&&')}",
                           lambda _=False: self._choose_shortcut_snack(current))
            names.remove(current)
            if names:
                menu.addSeparator()
        for name in names:
            menu.addAction(name.replace("&", "&&"),
                           lambda _=False, target=name: self._choose_shortcut_snack(target))

    def _choose_shortcut_snack(self, name):
        if not self.request_shortcut_snack(name, from_menu=True):
            self.say("Mình đang bận hoặc shortcut đã biến mất.", 3, priority=True)

    def _settings_menu(self, sm):
        def radio(menu, title, key, opts, after=None):
            sub = menu.addMenu(title)
            grp = QtWidgets.QActionGroup(sub)
            for label, val in opts:
                a = sub.addAction(label)
                a.setCheckable(True)
                a.setChecked(abs(self.cfg[key] - val) < 1e-6)
                grp.addAction(a)
                a.triggered.connect(lambda _=False, v=val: self._set_cfg(key, v, after))

        radio(sm, "Kích thước", "size", [("Nhỏ", 0.7), ("Vừa", 1.0), ("Lớn", 1.4), ("Rất lớn", 1.9)], self._resize_pet)
        radio(sm, "Tốc độ", "speed", [("Chậm", 0.6), ("Bình thường", 1.0), ("Nhanh", 1.6)])
        radio(sm, "Độ trong suốt", "opacity", [("100%", 1.0), ("80%", 0.8), ("60%", 0.6)],
              lambda: self.setWindowOpacity(1.0))
        if not self.companion:
            radio(sm, "Tần suất các bạn chơi với nhau", "social_gap",
                  [("Rất nhiều", 0.25), ("Nhiều (mặc định)", 0.5), ("Vừa", 1.0), ("Ít", 2.0), ("Rất ít", 4.0)])
        radio(sm, "Ngủ sau khi không dùng máy", "sleep_after",
              [("30 giây", 30), ("1 phút", 60), ("2 phút", 120), ("4 phút (mặc định)", 240),
               ("10 phút", 600), ("30 phút", 1800), ("1 tiếng", 3600)])
        sm.addSeparator()
        toggles = [
            ("Đi trên cửa sổ", "walk_on_windows"), ("Thỉnh thoảng đi theo chuột", "follow_mouse"),
            ("Phản ứng theo ứng dụng", "react_apps"), ("Cảnh báo hệ thống (CPU/RAM/pin/mạng)", "alerts"),
            ("Nhắc nhở (nước/mắt/vận động)", "reminders"), ("Âm thanh", "sound"),
            ("Ẩn khi có ứng dụng toàn màn hình", "hide_fullscreen"), ("Báo giờ mỗi tiếng", "chime"),
            ("Ngủ khi bạn không dùng máy", "sleepy"),
            ("Phản ứng khi mở cửa sổ mới / copy", "react_windows"),
            ("Tương tác chuột (giật mình, vuốt ve, giận)", "react_mouse"),
            ("Tự nói chuyện", "chatty"),
            ("Leo trèo tường và cửa sổ", "climb"),
            ("Chơi với biểu tượng desktop", "desktop_icons"),
            ("Mở link bằng Chrome", "chrome_links"),
            ("Tính cách ham ăn", "foodie"),
        ]
        for label, key in toggles:
            a = sm.addAction(label)
            a.setCheckable(True)
            a.setChecked(bool(self.cfg[key]))
            a.triggered.connect(lambda c, k=key: self._set_cfg(k, bool(c)))
        if self.companion:
            return
        if self.friends is not None:
            self.friends.add_settings(sm)
        for label, key in (("Cú báo thông báo của trình duyệt", "browser_notices"),
                           ("Cú đọc cả nội dung thông báo", "notice_detail")):
            a = sm.addAction(label)
            a.setCheckable(True)
            a.setChecked(bool(self.cfg.get(key, True)))
            a.triggered.connect(lambda c, k=key: self._set_cfg(k, bool(c)))
        a = sm.addAction("Tự khởi động cùng Windows")
        a.setCheckable(True)
        a.setChecked(winutil.autostart_enabled())
        a.triggered.connect(lambda c: winutil.set_autostart(bool(c), str(ROOT / "pet.py")))
        sm.addAction(f"Phím ẩn/hiện pet: {self.cfg['hotkey'].title()}  (đổi...)", lambda: self.change_hotkey("hotkey"))
        em = sm.addMenu("Công cụ tìm kiếm của pet")
        egrp = QtWidgets.QActionGroup(em)
        for ename, eurl in commands.SEARCH_ENGINES:
            ea = em.addAction(ename)
            ea.setCheckable(True)
            ea.setChecked(self.cfg["search_url"] == eurl)
            egrp.addAction(ea)
            ea.triggered.connect(lambda _=False, u=eurl: self._set_cfg("search_url", u))
        sm.addAction(f"Phím gọi pet làm việc: {self.cfg['ask_hotkey'].title()}  (đổi...)",
                     lambda: self.change_hotkey("ask_hotkey"))

    def _set_cfg(self, key, val, after=None):
        self.cfg[key] = val
        save_json(self.settings_file, self.cfg)
        if key == "reminders":
            self._schedule_reminders()
        if after:
            after()

    def _resize_pet(self):
        self.load_sprites()
        self.on = None
        self._set("fall", 99)

    def focus_sleep(self, mins):
        """Ngủ yên đúng số phút đã chọn: không nói, không phát tiếng, không dậy khi bạn chạm vào."""
        self.say(f"Ngủ {mins} phút nha, bạn làm việc đi!", 2.5, priority=True)
        self.focus_until = time.time() + mins * 60
        self.auto_sleep = False
        if self.on is not None:
            self._set("sleep", 9999)
        else:
            QtCore.QTimer.singleShot(400, lambda: self._set("sleep", 9999))

    def focus_sleep_custom(self):
        mins, ok = QtWidgets.QInputDialog.getInt(None, "Ngủ để tập trung", "Số phút:", 30, 1, 720)
        if ok:
            self.focus_sleep(mins)

    def open_settings(self):
        """Mở cửa sổ Cài đặt (một cửa sổ dùng chung cho cả hội, do pet chính giữ)."""
        import settings_ui
        main = self.main if self.companion else self
        dlg = getattr(main, "_settings_dlg", None)
        if dlg is None or not dlg.isVisible():
            main._settings_dlg = settings_ui.SettingsDialog(main)
        main._settings_dlg.show()
        main._settings_dlg.raise_()
        main._settings_dlg.activateWindow()

    def open_panel(self):
        """Mở Bảng điều khiển (tất cả việc hay dùng trong một cửa sổ, không cần chuột phải)."""
        import panel_ui
        main = self.main if self.companion else self
        dlg = getattr(main, "_panel_dlg", None)
        if dlg is not None and dlg.isVisible():
            dlg.close()                      # dựng lại để cập nhật danh sách macro / các bạn
        main._panel_dlg = panel_ui.ControlPanel(main)
        main._panel_dlg.show()
        main._panel_dlg.raise_()
        main._panel_dlg.activateWindow()
