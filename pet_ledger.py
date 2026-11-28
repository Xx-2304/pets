"""Sổ chi tiêu do bạch tuộc giữ: ghi thu chi, ngân sách, báo cáo, chi định kỳ."""
from common import *  # noqa: F401,F403


class LedgerMixin:
    def do_ledger_cmd(self, cmd):
        self._wake_for()
        led = self.hub.ledger
        k = cmd["kind"]
        if k == "expense":
            self._log_expense(cmd)
        elif k == "budget":
            led.set_budget(cmd["cat"], cmd["amount"])
            what = "cả tháng" if cmd["cat"] == "total" else cmd["cat"]
            self.say(f"Ghi nhớ! Ngân sách {what}: {ledger.fmt_money(cmd['amount'])}. Vượt là mình xót lắm đó!", 6,
                     priority=True, sound="ding")
        elif k == "recurring":
            r = led.add_recurring(cmd["amount"], cmd["cat"], cmd["note"], cmd["day"])
            self.say(f"Ghi nhớ chi định kỳ: {r['note']} {ledger.fmt_money(r['amount'])} vào ngày {r['day']} hằng tháng! "
                     "Tới ngày mình tự ghi sổ.", 7, priority=True, sound="ding")
        elif k == "plan":
            led.set_plan(cmd["key"], cmd["amount"])
            what = "Thu nhập dự kiến mỗi tháng" if cmd["key"] == "income" else "Mục tiêu tiết kiệm mỗi tháng"
            self.say(f"{what}: {ledger.fmt_money(cmd['amount'])}. Mình ghi vào kế hoạch rồi!", 6, priority=True, sound="ding")

    def _ledger_alerts(self, cat):
        """Cảnh báo khi một danh mục / cả tháng chạm 80% hoặc vượt ngân sách."""
        led = self.hub.ledger
        now = datetime.now()
        t = led.totals(now.year, now.month)
        plan = led.plan
        out = []
        lim = plan.get("cats", {}).get(cat, 0)
        if lim > 0:
            pct = int(100 * t["by_cat"].get(cat, 0) / lim)
            if pct >= 100:
                out.append(random.choice(self.MSG.get("over", MSG_OCT["over"])).format(cat=cat))
            elif pct >= 80:
                out.append(random.choice(self.MSG.get("warn", MSG_OCT["warn"])).format(cat=cat, pct=pct))
        total = plan.get("total_budget", 0)
        if total > 0:
            pct = int(100 * t["spent"] / total)
            if pct >= 100:
                out.append("Cả tháng đã VƯỢT ngân sách rồi!!!")
            elif pct >= 80:
                out.append(f"Cả tháng đã tiêu {pct}% ngân sách!")
        return out

    def _log_expense(self, cmd):
        led = self.hub.ledger
        led.add(cmd["amount"], cmd["cat"], cmd["note"], income=cmd["income"], ts=cmd.get("ts"))
        amt = ledger.fmt_money(cmd["amount"])
        if cmd["income"]:
            self.emit("star", 3)
            if self.sp.get("greedy") and self.on is not None:
                self._set("greedy", 2.0)
            line = random.choice(self.MSG.get("income", MSG_OCT["income"])).format(amt=amt)
            self.say(line + f" ({cmd['note']})", 6, priority=True, sound="ding")
        else:
            self.emit("puff", 2)
            if self.on is not None and self.state not in ("climb", "drag", "fly", "dive_in", "swim", "dive_out", "surf"):
                self._set("sad", 1.8)
            line = random.choice(self.MSG.get("spend", MSG_OCT["spend"])).format(amt=amt)
            line += f" [{cmd['cat']}: {cmd['note']}]"
            alerts = self._ledger_alerts(cmd["cat"])
            self.say(line + ("\n" + " ".join(alerts) if alerts else ""), 8 if alerts else 6, priority=True,
                     sound="alert" if alerts else "click")
        self._ledger_chorus(cmd)

    def _ledger_chorus(self, cmd):
        """Các bạn khác cũng góp lời khi bạn ghi khoản chi."""
        fr = self.friends
        if fr is None or cmd["income"]:
            return
        by = {p.species: p for p in fr.active()}
        if cmd["cat"] == "Ăn uống" and "pig" in by and cmd["amount"] >= 30000:
            QtCore.QTimer.singleShot(3600, lambda p=by["pig"]: p.say(random.choice(
                ["Ụt ịt! Ăn gì ngon thế? Chia Heo với!", "Ủn ỉn! Có phần Heo không?"]), 3.5, sound="click"))
        elif cmd["amount"] >= 1_000_000 and "penguin" in by:
            QtCore.QTimer.singleShot(3600, lambda p=by["penguin"]: p.say(random.choice(
                ["ĐẮT QUÁ! PHẪN NỘ!!!", "Hứ! Tiêu nhiều thế mà dám?!"]), 3.5, sound="alert"))

    def open_ledger(self):
        self._wake_for()
        dlg = ledger_ui.LedgerDialog(self.hub.ledger)
        self.say("Mở sổ chi tiêu cho bạn xem nè!", 3, priority=True, sound="click")
        dlg.exec_()

    def quick_expense_dialog(self):
        text, ok = QtWidgets.QInputDialog.getText(
            None, "Ghi nhanh thu chi", "Ví dụ:  ăn trưa 45k  ·  grab 35k hôm qua  ·  lương 10tr  ·  tiền nhà 3tr")
        if not ok or not text.strip():
            return
        cmd = ledger.parse_expense(text.strip())
        if cmd is None:
            self.say("Mình chưa hiểu... bạn thử: ăn trưa 45k", 5, priority=True)
            return
        from command_ui import confirm_transaction
        if confirm_transaction(cmd):
            self._log_expense(cmd)

    def spend_today(self):
        self._wake_for()
        v = self.hub.ledger.day_spent(datetime.now().date())
        self.say(f"Hôm nay bạn đã chi {ledger.fmt_money(v)}." + (" Xót quá!" if v else " Chưa tiêu gì, giỏi lắm!"), 6,
                 priority=True, sound="ding")

    def spend_month(self):
        self._wake_for()
        now = datetime.now()
        t = self.hub.ledger.totals(now.year, now.month)
        top = max(t["by_cat"].items(), key=lambda x: x[1]) if t["by_cat"] else None
        msg = f"Tháng {now.month}: chi {ledger.fmt_money(t['spent'])}"
        if t["income"]:
            msg += f", thu {ledger.fmt_money(t['income'])}"
        if top:
            msg += f". Nhiều nhất: {top[0]} ({ledger.fmt_money(top[1])})"
        self.say(msg + ".", 8, priority=True, sound="ding")

    def budget_left(self):
        self._wake_for()
        now = datetime.now()
        fc = self.hub.ledger.forecast(now.year, now.month)
        if fc["remain"] is None:
            self.say("Bạn chưa đặt ngân sách! Gõ: ngân sách tháng 8tr", 6, priority=True)
        elif fc["remain"] < 0:
            self.say(f"Vượt ngân sách {ledger.fmt_money(-fc['remain'])} rồi! Dừng tiêu thôi!", 6, priority=True, sound="alert")
        else:
            self.say(f"Còn {ledger.fmt_money(fc['remain'])} — tiêu được khoảng {ledger.fmt_money(fc['per_day'])}/ngày "
                     f"trong {fc['left_days']} ngày nữa.", 8, priority=True, sound="ding")

    def ledger_undo(self):
        e = self.hub.ledger.undo_last()
        if e is None:
            self.say("Sổ đang trống, không có gì để xoá.", 3, priority=True)
        else:
            self.say(f"Đã xoá khoản {ledger.fmt_money(e['amount'])} ({e.get('note', '')}).", 4, priority=True, sound="click")

    def _show_report(self, kind):
        self._wake_for()
        short, full = ledger.make_report(self.hub.ledger, kind)
        self.say(short, 9, priority=True, sound="ding")
        box = QtWidgets.QMessageBox()
        box.setWindowTitle("Báo cáo chi tiêu")
        box.setText(full)
        box.addButton("Đóng", QtWidgets.QMessageBox.AcceptRole)
        box.setWindowFlag(Qt.WindowStaysOnTopHint, True)
        box.exec_()

    def report_week(self):
        self._show_report("week")

    def report_month(self):
        self._show_report("month")

    def list_recurring(self):
        self._wake_for()
        rec = self.hub.ledger.recurring
        if not rec:
            self.say("Chưa có chi định kỳ nào. Gõ: tiền nhà 3tr mỗi tháng ngày 5", 6, priority=True)
            return
        box = QtWidgets.QMessageBox()
        box.setWindowTitle("Chi định kỳ")
        box.setText("\n".join(f"• ngày {r['day']}: {r['note']} — {ledger.fmt_money(r['amount'])} ({r['cat']})"
                              for r in sorted(rec, key=lambda x: x["day"])))
        box.addButton("Đóng", QtWidgets.QMessageBox.AcceptRole)
        box.setWindowFlag(Qt.WindowStaysOnTopHint, True)
        box.exec_()

    def _ledger_tick(self, now):
        """Mỗi ngày một lần: ghi chi định kỳ tới hạn, thưởng xu nếu hôm qua tiêu ít, báo cáo tuần/tháng khi sang kỳ mới."""
        from datetime import date as _date, timedelta as _td
        import calendar as _cal
        led = self.hub.ledger
        today = _date.today()
        key = today.isoformat()
        if led.data.get("rewarded") == key:
            return
        led.data["rewarded"] = key
        msgs = []
        for r in led.apply_recurring(today):                       # chi định kỳ
            msgs.append(f"Đã ghi chi định kỳ: {r['note']} {ledger.fmt_money(r['amount'])}. Hự, xót quá!")
        total = led.plan.get("total_budget", 0)                    # thưởng xu nếu hôm qua tiêu ít
        if total > 0 and led.entries:
            y = today - _td(days=1)
            daily = total / _cal.monthrange(y.year, y.month)[1]
            first = min(e["ts"] for e in led.entries)
            if led.day_spent(y) <= daily * 0.9 and first < datetime.combine(y, datetime.min.time()).timestamp() + 86400:
                self.earn_coin(3)
                msgs.append(random.choice(self.MSG["reward"]).format(n=3))
                self.emit("star", 3)
        rp = led.data.setdefault("reports", {})                    # báo cáo khi sang tuần / tháng mới
        iso = today.isocalendar()
        wid, mid = f"{iso[0]}-W{iso[1]:02d}", f"{today.year}-{today.month:02d}"
        if "week" in rp and rp["week"] != wid and led.entries:
            short, full = ledger.make_report(led, "last_week", today)
            rp["last_week_text"] = full
            msgs.append("Báo cáo " + short)
        rp["week"] = wid
        if "month" in rp and rp["month"] != mid and led.entries:
            short, full = ledger.make_report(led, "last_month", today)
            rp["last_month_text"] = full
            msgs.append("Báo cáo " + short)
        rp["month"] = mid
        led.save()
        for i, text in enumerate(msgs):                            # nói lần lượt, mỗi câu cách nhau 9 giây
            QtCore.QTimer.singleShot(i * 9000, lambda t=text: self.say(t, 9, priority=True, sound="ding", ambient=True))
