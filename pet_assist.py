"""Trợ thủ: macro, dọn Downloads, nhắc việc, thông báo trình duyệt, hẹn giờ, ghi chú."""
from common import *  # noqa: F401,F403


class AssistMixin:
    def set_timer(self):
        mins, ok = QtWidgets.QInputDialog.getInt(None, "Hẹn giờ", "Số phút:", 5, 1, 600)
        if ok:
            self.timers.append((time.time() + mins * 60, f"{mins} phút"))
            self.say(f"Ok, mình sẽ báo sau {mins} phút!", 3, priority=True, sound="click")

    def start_pomo(self):
        self.pomo = dict(phase="work", end=time.time() + 25 * 60)
        self.say("Bắt đầu 25 phút tập trung! Cố lên!", 4, priority=True, sound="click")

    def stop_pomo(self):
        focus = self.pomo and self.pomo.get("focus")
        self.pomo = None
        self.say("Đã dừng phiên làm việc." if focus else "Đã dừng Pomodoro.", 3, priority=True)

    @property
    def focus_quiet(self):
        session = self.hub.pomo
        return bool(session and session.get("focus") and session["phase"] == "work")

    def start_focus(self, work_minutes, break_minutes, macro=None):
        if self.pomo is not None:
            return
        self.pomo = dict(focus=True, phase="work", end=time.time() + work_minutes * 60, break_minutes=break_minutes)
        if self.friends is not None:
            self.friends.pause_for_focus()
        else:
            self.bubbles.clear()
            self.cur_bubble = None
        if macro:
            self.role_pet("macro").run_macro(macro, quiet=True)

    def _pomo_tick(self, now):
        session = self.pomo
        if session is None or now < session["end"]:
            return
        if session.get("focus"):
            if session["phase"] == "work":
                minutes = session["break_minutes"]
                session.update(phase="break", end=now + minutes * 60)
                self.role_pet("remind").say(
                    f"Hết giờ tập trung! Nghỉ {minutes} phút, uống nước và đứng dậy vận động nhé.",
                    8, priority=True, sound="alert")
            else:
                self.pomo = None
                self.role_pet("remind").say("Hết giờ nghỉ. Bạn có thể bắt đầu phiên mới.",
                                            8, priority=True, sound="alert")
        elif session["phase"] == "work":
            self.pomo = dict(phase="break", end=now + 5 * 60)
            self.say("Xong 25 phút! Nghỉ 5 phút nào!", 8, priority=True, sound="alert")
        else:
            self.pomo = dict(phase="work", end=now + 25 * 60)
            self.say("Hết giờ nghỉ, vào việc thôi!", 8, priority=True, sound="alert")

    def sw_toggle(self):
        if self.sw_start is None:
            self.sw_start = time.time()
            self.say("Bắt đầu bấm giờ!", 2.5, priority=True, sound="click")
        else:
            el = int(time.time() - self.sw_start)
            self.sw_start = None
            self.say(f"Thời gian: {el // 60} phút {el % 60} giây", 6, priority=True, sound="ding")

    def show_remaining(self):
        now = time.time()
        parts = []
        for end, label in self.timers:
            parts.append(f"Hẹn {label}: còn {max(0, int(end - now)) // 60} phút {max(0, int(end - now)) % 60} giây")
        if self.pomo:
            r = max(0, int(self.pomo["end"] - now))
            name = "tập trung" if self.pomo["phase"] == "work" else "nghỉ"
            parts.append(f"Pomodoro ({name}): còn {r // 60} phút {r % 60} giây")
        self.say("\n".join(parts) or "Không có hẹn giờ nào.", 6, priority=True)

    def add_note(self):
        text, ok = QtWidgets.QInputDialog.getText(None, "Ghi chú nhanh", "Nội dung:")
        if ok and text.strip():
            self.st["notes"].append({"t": datetime.now().strftime("%d/%m %H:%M"), "text": text.strip()})
            save_json(self.state_file, self.st)
            self.say("Đã ghi lại rồi nha!", 2.5, priority=True, sound="click")

    def show_notes(self):
        notes = self.st["notes"]
        box = QtWidgets.QMessageBox()
        box.setWindowTitle("Ghi chú")
        box.setText("\n".join(f"[{n['t']}] {n['text']}" for n in notes[-15:]) or "Chưa có ghi chú nào.")
        clear = box.addButton("Xoá hết", QtWidgets.QMessageBox.DestructiveRole)
        box.addButton("Đóng", QtWidgets.QMessageBox.AcceptRole)
        box.setWindowFlag(Qt.WindowStaysOnTopHint, True)
        box.exec_()
        if box.clickedButton() is clear:
            self.st["notes"] = []
            save_json(self.state_file, self.st)

    def role_pet(self, role):
        """Pet nhận việc: macro -> cánh cụt, dọn dẹp -> heo, nhắc việc & thông báo -> cú (vắng thì pet chính làm thay)."""
        return self.friends.role(role) if self.friends is not None else self

    def is_notifier(self):
        return self.friends is None or self.friends.notifier() is self

    @property
    def ncfg(self):
        return self.main.cfg if self.companion else self.cfg

    def _assistant_menu(self, m):
        hub = self.hub
        tm = m.addMenu("Trợ thủ")
        mm = tm.addMenu("Macro mở nhanh (Cánh Cụt)")
        for name in hub.cfg.get("macros", {}):
            mm.addAction(name, lambda _=False, n=name: self.role_pet("macro").run_macro(n))
        if hub.cfg.get("macros"):
            mm.addSeparator()
        mm.addAction("Thêm macro...", lambda: self.role_pet("macro").add_macro_dialog())
        mm.addAction("Xoá macro...", lambda: self.role_pet("macro").del_macro_dialog())
        cm = tm.addMenu("Dọn dẹp (Heo)")
        cm.addAction("Dọn thư mục Tải xuống...", lambda: self.role_pet("cleanup").cleanup_downloads())
        cm.addAction("Hoàn tác lần dọn gần nhất", lambda: self.role_pet("cleanup").undo_cleanup())
        rm = tm.addMenu("Nhắc việc có giờ (Cú)")
        rm.addAction("Thêm nhắc việc...", lambda: self.role_pet("remind").add_reminder_dialog())
        rm.addAction(f"Xem danh sách ({len(hub.reminders.items)})", lambda: self.role_pet("remind").show_reminders())
        lm = tm.addMenu("Sổ chi tiêu (Bạch Tuộc)")
        lm.addAction("Mở sổ chi tiêu & kế hoạch...", lambda: self.role_pet("money").open_ledger())
        lm.addAction("Ghi nhanh khoản chi / thu...", lambda: self.role_pet("money").quick_expense_dialog())
        lm.addAction("Chi tiêu hôm nay", lambda: self.role_pet("money").spend_today())
        lm.addAction("Chi tiêu tháng này", lambda: self.role_pet("money").spend_month())
        lm.addAction("Còn được tiêu bao nhiêu?", lambda: self.role_pet("money").budget_left())
        lm.addAction("Xoá khoản vừa ghi", lambda: self.role_pet("money").ledger_undo())
        lm.addAction("Báo cáo tuần này", lambda: self.role_pet("money").report_week())
        lm.addAction("Báo cáo tháng này", lambda: self.role_pet("money").report_month())
        lm.addAction("Các khoản chi định kỳ", lambda: self.role_pet("money").list_recurring())
        nm = tm.addMenu("Thông báo trình duyệt (Cú)")
        nm.addAction("Xem thông báo gần đây", lambda: self.role_pet("remind").show_notices())
        if time.time() < hub.notice_mute_until:
            nm.addAction("Bật lại thông báo", lambda: self.role_pet("remind").unmute_notices())
        else:
            nm.addAction("Im lặng 30 phút", lambda: self.role_pet("remind").mute_notices())

    def _open_item(self, item):
        """Mở một mục của macro: địa chỉ web / đường dẫn / tên trang quen thuộc / tên app. True nếu mở được."""
        it = item.strip()
        if not it:
            return False
        try:
            if re.match(r"^(https?://|[a-zA-Z]:[\\/])", it):
                open_target(it, self.hub.cfg["chrome_links"])
                return True
            if re.fullmatch(r"(?:[a-z0-9-]+\.)+[a-z]{2,}(?:/\S*)?", it, re.I):
                open_target("https://" + it, self.hub.cfg["chrome_links"])
                return True
            site = commands.SITES.get(appfinder.clean_query(it))
            if site:
                open_target(site[1], self.hub.cfg["chrome_links"])
                return True
            hit = appfinder.find(it, self.hub.cfg["shortcuts"])
            if hit:
                open_target(hit["path"], self.hub.cfg["chrome_links"])
                return True
        except Exception:
            pass
        return False

    def run_macro(self, name, *, quiet=False):
        items = list(self.hub.cfg.get("macros", {}).get(name, []))
        if not items:
            self.say(f'Macro "{name}" chưa có mục nào!', 4, priority=True)
            return
        if not quiet:
            self._wake_for()
            self.say(f'Mở "{name}": {len(items)} mục, mình làm ngay!', 3, priority=True, sound="click")
            if self.on is not None:
                self._set("wave", 1.5)
        res = dict(ok=0, bad=[])
        session = self.hub.pomo

        def step(i=0):
            if quiet and self.hub.pomo is not session:
                return
            if i >= len(items):
                if quiet and not res["bad"]:
                    return
                if not quiet:
                    self.emit("star", 5)
                msg = f"Xong! Mở được {res['ok']}/{len(items)} mục."
                if res["bad"]:
                    msg += " Không thấy: " + ", ".join(res["bad"][:3])
                self.say(msg, 6, priority=True, sound=None if quiet else "ding")
                return
            if self._open_item(items[i]):
                res["ok"] += 1
            else:
                res["bad"].append(items[i][:18])
            QtCore.QTimer.singleShot(900, lambda: step(i + 1))

        QtCore.QTimer.singleShot(1200, step)

    def add_macro_dialog(self):
        text, ok = QtWidgets.QInputDialog.getText(
            None, "Thêm macro",
            "Nhập theo dạng:  Tên | mục 1, mục 2, mục 3\n"
            "Ví dụ:  học | youtube, drive, https://example.com\n"
            "(mục là tên app trên máy, trang quen thuộc như gmail/zalo/github, hoặc địa chỉ web)")
        if not ok or "|" not in text:
            return
        name, rest = text.split("|", 1)
        items = [x.strip() for x in re.split(r"[,;]", rest) if x.strip()]
        name = name.strip()
        if not name or not items:
            self.say("Mình cần có tên và ít nhất một mục nha!", 3, priority=True)
            return
        self.hub.cfg.setdefault("macros", {})[name] = items
        self.hub.save_cfg()
        self.say(f'Đã lưu macro "{name}" ({len(items)} mục). Gõ "mở {name}" để chạy!', 5, priority=True, sound="click")

    def del_macro_dialog(self):
        names = list(self.hub.cfg.get("macros", {}))
        if not names:
            self.say("Chưa có macro nào để xoá.", 3, priority=True)
            return
        name, ok = QtWidgets.QInputDialog.getItem(None, "Xoá macro", "Chọn macro cần xoá:", names, 0, False)
        if ok and name in self.hub.cfg["macros"]:
            del self.hub.cfg["macros"][name]
            self.hub.save_cfg()
            self.say(f'Đã xoá macro "{name}".', 3, priority=True)

    def cleanup_downloads(self):
        self._wake_for()
        folder = assistant.downloads_dir()
        plan = assistant.plan_cleanup(folder)
        total = sum(len(v) for v in plan.values())
        if total == 0:
            self.say("Thư mục Tải xuống gọn gàng rồi, không có gì để dọn!", 4, priority=True, sound="happy")
            return
        lines = "\n".join(f"  • {cat}: {len(files)} tệp" for cat, files in plan.items())
        box = QtWidgets.QMessageBox()
        box.setWindowTitle("Dọn thư mục Tải xuống")
        box.setText(f"Mình sẽ chuyển {total} tệp trong\n{folder}\nvào các thư mục con:\n{lines}\n\n"
                    "(Bỏ qua tệp đang tải dở và tệp mới trong 10 phút. Có thể hoàn tác.)")
        yes = box.addButton("Dọn đi", QtWidgets.QMessageBox.AcceptRole)
        box.addButton("Thôi", QtWidgets.QMessageBox.RejectRole)
        box.setWindowFlag(Qt.WindowStaysOnTopHint, True)
        box.exec_()
        if box.clickedButton() is not yes:
            self.say("Ok, mình không dọn nữa nha.", 3, priority=True)
            return
        n, errs = assistant.do_cleanup(plan, folder, DATA / assistant.UNDO_FILE_NAME)
        self.emit("puff", 3)
        self.emit("star", 3)
        if self.on is not None:
            self._set("happy", 2.5)
        msg = f"Dọn xong {n} tệp!" + (f" ({len(errs)} tệp bị lỗi)" if errs else "") + ' Gõ "hoàn tác dọn" nếu muốn trả lại.'
        self.say(msg, 7, priority=True, sound="happy")

    def undo_cleanup(self):
        ok, skipped = assistant.undo_cleanup(DATA / assistant.UNDO_FILE_NAME)
        if ok == 0 and skipped == 0:
            self.say("Chưa có lần dọn nào để hoàn tác.", 4, priority=True)
        else:
            self.say(f"Đã trả {ok} tệp về chỗ cũ" + (f" ({skipped} tệp không còn)" if skipped else "") + ".", 5,
                     priority=True, sound="click")

    def do_add_reminder(self, cmd):
        self._wake_for()
        self.hub.reminders.add(cmd["ts"], cmd["text"], cmd.get("repeat"))
        self.emit("star", 2)
        pre = random.choice(self.MSG.get("remind_ok", ["Ok! Mình sẽ nhắc:"]))
        self.say(f'{pre} "{cmd["text"][:36]}" lúc {cmd["nice"]}.', 7, priority=True, sound="click")

    def add_reminder_dialog(self):
        text, ok = QtWidgets.QInputDialog.getText(
            None, "Thêm nhắc việc",
            "Nhập việc và thời gian, ví dụ:\n  nộp báo cáo lúc 15h thứ sáu\n  uống thuốc 8h tối mỗi ngày\n"
            "  họp 9h30 ngày mai\n  gọi điện 25/12 lúc 14:30")
        if not ok or not text.strip():
            return
        r = assistant.parse_reminder("nhắc " + text.strip())
        if r is None:
            self.say("Mình chưa hiểu thời gian... bạn thử: nộp báo cáo lúc 15h thứ sáu", 6, priority=True)
        elif r["kind"] == "say":
            self.say(r["text"], 5, priority=True)
        else:
            self.do_add_reminder(r)

    def show_reminders(self):
        rem = self.hub.reminders
        lst = rem.sorted()
        box = QtWidgets.QMessageBox()
        box.setWindowTitle("Nhắc việc")
        box.setText("\n".join(f"{i + 1}. {assistant.describe(r['ts'], r.get('repeat'))} — {r['text']}"
                              for i, r in enumerate(lst)) or "Chưa có việc nào cần nhắc.")
        one = box.addButton("Xoá một việc...", QtWidgets.QMessageBox.ActionRole) if lst else None
        clear = box.addButton("Xoá hết", QtWidgets.QMessageBox.DestructiveRole) if lst else None
        box.addButton("Đóng", QtWidgets.QMessageBox.AcceptRole)
        box.setWindowFlag(Qt.WindowStaysOnTopHint, True)
        box.exec_()
        if clear is not None and box.clickedButton() is clear:
            rem.clear()
            self.say("Đã xoá hết nhắc việc.", 3, priority=True)
        elif one is not None and box.clickedButton() is one:
            i, ok = QtWidgets.QInputDialog.getInt(None, "Xoá nhắc việc", "Số thứ tự việc cần xoá:", 1, 1, len(lst))
            if ok and rem.remove_index(i - 1):
                self.say("Đã xoá rồi nha.", 3, priority=True)

    def clear_reminders(self):
        self.hub.reminders.clear()
        self.say("Đã xoá hết nhắc việc.", 3, priority=True)

    def _route_notice(self, info):                        # chạy trên pet chính
        tgt = self.friends.notifier() if self.friends is not None else self
        tgt.on_browser_notice(info)

    def _notice_status(self, st):
        if st == "ok":
            return
        tgt = self.friends.notifier() if self.friends is not None else self
        tgt.say(f"Mình chưa đọc được thông báo trình duyệt ({st}).", 7, priority=True, sound="alert", ambient=True)

    def on_browser_notice(self, info):
        hub = self.hub
        if not hub.cfg.get("browser_notices", True):
            return
        hub.notice_hist.append(info)
        if time.time() < hub.notice_mute_until:
            return
        self.notice_queue.append(info)

    def _notice_tick(self, now):
        q = self.notice_queue
        if not q:
            return
        if now < self.hub.notice_mute_until:
            q.clear()
            return
        if (self.focus_quiet or self.focus_until or self.hidden_by_user or self.auto_hidden or self.dragging or self.state == "drag"
                or now - self.last_notice_say < 7 or self.cur_bubble is not None):
            return                                      # chưa tiện nói: giữ lại, đủ rảnh sẽ báo gộp
        detail = self.hub.cfg.get("notice_detail", True)
        items = list(q)
        q.clear()
        self.last_notice_say = now
        if self.state == "sleep":
            self.wake()
        pre = random.choice(self.MSG.get("notice_pre", ["Có thông báo mới:"]))
        if len(items) >= 3:
            from collections import Counter
            apps = ", ".join(f"{a} {c}" for a, c in Counter(i["app"] for i in items).most_common(3))
            text = f"Có {len(items)} thông báo mới ({apps}). Xem trong menu Trợ thủ nhé!"
        else:
            it = items[0]
            if detail:
                text = f"{pre} [{it['app']}] {it['title']}" + (f" — {it['body']}" if it["body"] else "")
                if len(items) > 1:
                    text += f"  (+{len(items) - 1} thông báo nữa)"
            else:
                text = f"{pre} {it['app']} vừa có thông báo mới."
        text = text if len(text) <= 150 else text[:147] + "..."
        self.say(text, min(13.0, 4.0 + len(text) / 15), priority=True, sound="ding")
        if self.on is not None and self.state in ("idle", "sit", "look", "walk", "stretch"):
            self._set("look", 1.6)

    def show_notices(self):
        hist = list(self.hub.notice_hist)[-10:]
        box = QtWidgets.QMessageBox()
        box.setWindowTitle("Thông báo trình duyệt gần đây")
        box.setText("\n\n".join(f"[{datetime.fromtimestamp(i['ts']).strftime('%H:%M')}] {i['app']}: {i['title']}"
                                 + (f"\n    {i['body'][:120]}" if i["body"] else "") for i in reversed(hist))
                    or "Chưa có thông báo nào từ trình duyệt kể từ lúc mở pet.")
        box.addButton("Đóng", QtWidgets.QMessageBox.AcceptRole)
        box.setWindowFlag(Qt.WindowStaysOnTopHint, True)
        box.exec_()

    def mute_notices(self, minutes=30):
        self.hub.notice_mute_until = time.time() + minutes * 60
        self.notice_queue.clear()
        self.say(f"Ú u... mình im lặng {minutes} phút nhé.", 4, priority=True, sound="yawn")

    def unmute_notices(self):
        self.hub.notice_mute_until = 0.0
        self.say("Được rồi, mình báo thông báo lại nè!", 3, priority=True, sound="click")

    def _assistant_tick(self, now):
        """Việc của pet nhận nhắc việc (cú): nhắc việc tới hạn + báo thông báo trình duyệt. Gọi mỗi giây."""
        real = time.time()
        try:
            pages_due = self.hub.reading_list.notify_due(real)
        except OSError:
            pages_due = []
        for item, late in self.hub.reminders.pop_due(real):
            txt = item["text"]
            if late > 120:
                msg = f"Lỡ mất lúc {datetime.fromtimestamp(item['ts']).strftime('%H:%M %d/%m')}: {txt}"
            else:
                msg = random.choice(self.MSG.get("remind_pre", ["Đến giờ rồi nè:"])) + " " + txt
            self._wake_for()
            self.say(msg, min(15.0, 6.0 + len(msg) / 14), priority=True, sound="alert", during_focus=True)
            self.emit("star", 4)
            if not item.get("repeat") and late <= 120:
                self.nag.append((real + 90, txt))               # chưa thấy bạn phản ứng thì nhắc lại một lần
        for entry in list(self.nag):
            if real >= entry[0]:
                self.nag.remove(entry)
                self.say("Nhắc lại lần nữa nè: " + entry[1], 8, priority=True, sound="ding", ambient=True)
        self._notice_tick(real)
        if pages_due:
            title = pages_due[0]["title"][:55]
            extra = f" (+{len(pages_due) - 1} trang)" if len(pages_due) > 1 else ""
            self.say(f"Đến giờ đọc {title}{extra}. Mở mục Đọc sau trong thanh tìm kiếm nhé.",
                     9, priority=True, sound="ding", during_focus=True)

    def launch(self, target):
        try:
            open_target(target, self.cfg["chrome_links"])
            self.say("Mở rồi nè!", 2, priority=True, sound="click")
        except Exception as ex:
            self.say(f"Không mở được: {ex}", 4, priority=True)

    def add_shortcut(self):
        text, ok = QtWidgets.QInputDialog.getText(
            None, "Thêm lối tắt", "Nhập theo dạng  Tên|đường dẫn hoặc URL\nVí dụ: Facebook|https://facebook.com")
        if ok and "|" in text:
            name, target = [x.strip() for x in text.split("|", 1)]
            if name and target:
                self.cfg["shortcuts"].append({"name": name, "target": target})
                save_json(self.settings_file, self.cfg)

    def clear_shortcuts(self):
        self.cfg["shortcuts"] = []
        save_json(self.settings_file, self.cfg)
