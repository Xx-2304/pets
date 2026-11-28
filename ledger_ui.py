"""Cửa sổ Sổ chi tiêu của Bạch Tuộc: tổng quan, giao dịch, ngân sách & kế hoạch tiết kiệm."""
from datetime import date, datetime

from PyQt5 import QtCore, QtGui, QtWidgets
from PyQt5.QtCore import Qt

import ledger as L

STYLE = """
QDialog { background: #f5effb; }
QLabel { color: #3b2360; }
QTabWidget::pane { border: 2px solid #5c328c; background: #fbf8ff; border-radius: 6px; }
QTabBar::tab { background: #d9c2f0; color: #3b2360; padding: 7px 16px; border: 2px solid #5c328c; border-bottom: none;
               border-top-left-radius: 6px; border-top-right-radius: 6px; margin-right: 3px; }
QTabBar::tab:selected { background: #fbf8ff; font-weight: bold; }
QPushButton { background: #b070dc; color: white; border: 2px solid #5c328c; border-radius: 6px; padding: 6px 12px; }
QPushButton:hover { background: #c488ec; }
QPushButton#danger { background: #d0607a; }
QProgressBar { border: 2px solid #5c328c; border-radius: 5px; text-align: center; background: #ffffff; color: #3b2360; height: 16px; }
QProgressBar::chunk { background: #8c52c4; border-radius: 3px; }
QTableWidget { background: #ffffff; gridline-color: #e2d3f3; color: #3b2360; }
QHeaderView::section { background: #d9c2f0; color: #3b2360; border: 1px solid #b898dc; padding: 4px; }
QLineEdit, QSpinBox, QComboBox { background: #ffffff; border: 2px solid #b898dc; border-radius: 5px; padding: 3px; color: #3b2360; }
"""
MONTHS = ["", "Tháng 1", "Tháng 2", "Tháng 3", "Tháng 4", "Tháng 5", "Tháng 6", "Tháng 7", "Tháng 8", "Tháng 9",
          "Tháng 10", "Tháng 11", "Tháng 12"]


def money_spin(maxv=2_000_000_000, step=50_000):
    sp = QtWidgets.QSpinBox()
    sp.setRange(0, maxv)
    sp.setSingleStep(step)
    sp.setSuffix(" đ")
    try:
        sp.setGroupSeparatorShown(True)
    except Exception:
        pass
    return sp


class DayBars(QtWidgets.QWidget):
    """Biểu đồ cột chi theo từng ngày trong tháng."""

    def __init__(self):
        super().__init__()
        self.setMinimumHeight(96)
        self.vals, self.today = [], 0

    def set_data(self, vals, today):
        self.vals, self.today = vals, today
        self.update()

    def paintEvent(self, _):
        p = QtGui.QPainter(self)
        n = len(self.vals)
        if n == 0:
            return
        w, h = self.width(), self.height()
        top = max(self.vals) or 1
        bw = w / n
        p.setPen(Qt.NoPen)
        for i, v in enumerate(self.vals):
            bh = int((h - 20) * v / top) if v else 2
            col = QtGui.QColor("#e0a040") if i + 1 == self.today else QtGui.QColor("#8c52c4")
            p.setBrush(col if v else QtGui.QColor("#d9c2f0"))
            p.drawRect(int(i * bw + 1), h - 16 - bh, max(2, int(bw - 2)), bh)
        p.setPen(QtGui.QColor("#3b2360"))
        f = p.font()
        f.setPointSize(7)
        p.setFont(f)
        for i in range(0, n, 5):
            p.drawText(int(i * bw), h - 2, str(i + 1))


class LedgerDialog(QtWidgets.QDialog):
    def __init__(self, store, on_change=None):
        super().__init__(None)
        self.store = store
        self.on_change = on_change
        today = date.today()
        self.year, self.month = today.year, today.month
        self.setWindowTitle("Sổ chi tiêu của Bạch Tuộc")
        self.setWindowFlag(Qt.WindowStaysOnTopHint, True)
        self.setStyleSheet(STYLE)
        self.resize(880, 640)

        root = QtWidgets.QVBoxLayout(self)
        nav = QtWidgets.QHBoxLayout()
        self.btn_prev = QtWidgets.QPushButton("◀")
        self.btn_next = QtWidgets.QPushButton("▶")
        self.lbl_month = QtWidgets.QLabel()
        self.lbl_month.setAlignment(Qt.AlignCenter)
        f = self.lbl_month.font()
        f.setPointSize(15)
        f.setBold(True)
        self.lbl_month.setFont(f)
        self.btn_csv = QtWidgets.QPushButton("Xuất CSV")
        nav.addWidget(self.btn_prev)
        nav.addWidget(self.lbl_month, 1)
        nav.addWidget(self.btn_next)
        nav.addWidget(self.btn_csv)
        root.addLayout(nav)
        self.tabs = QtWidgets.QTabWidget()
        root.addWidget(self.tabs, 1)
        self._build_overview()
        self._build_transactions()
        self._build_recurring()
        self._build_report()
        self._build_plan()
        self.btn_prev.clicked.connect(lambda: self._shift(-1))
        self.btn_next.clicked.connect(lambda: self._shift(1))
        self.btn_csv.clicked.connect(self._export)
        self.refresh()

    # ------------------------------------------------------------------ tổng quan
    def _build_overview(self):
        w = QtWidgets.QWidget()
        lay = QtWidgets.QVBoxLayout(w)
        grid = QtWidgets.QGridLayout()
        self.lbl_income = QtWidgets.QLabel()
        self.lbl_spent = QtWidgets.QLabel()
        self.lbl_left = QtWidgets.QLabel()
        for i, lbl in enumerate((self.lbl_income, self.lbl_spent, self.lbl_left)):
            ft = lbl.font()
            ft.setPointSize(12)
            ft.setBold(True)
            lbl.setFont(ft)
            lbl.setAlignment(Qt.AlignCenter)
            grid.addWidget(lbl, 0, i)
        lay.addLayout(grid)
        self.bar_total = QtWidgets.QProgressBar()
        lay.addWidget(QtWidgets.QLabel("Ngân sách cả tháng"))
        lay.addWidget(self.bar_total)
        self.lbl_forecast = QtWidgets.QLabel()
        self.lbl_forecast.setWordWrap(True)
        lay.addWidget(self.lbl_forecast)
        self.lbl_goal = QtWidgets.QLabel()
        self.lbl_goal.setWordWrap(True)
        lay.addWidget(self.lbl_goal)
        lay.addWidget(QtWidgets.QLabel("Chi theo từng ngày trong tháng"))
        self.bars = DayBars()
        lay.addWidget(self.bars)
        lay.addWidget(QtWidgets.QLabel("Theo danh mục (đã chi / ngân sách)"))
        self.cat_box = QtWidgets.QVBoxLayout()
        lay.addLayout(self.cat_box)
        lay.addStretch(1)
        self.tabs.addTab(w, "Tổng quan")

    # ------------------------------------------------------------------ giao dịch
    def _build_transactions(self):
        w = QtWidgets.QWidget()
        lay = QtWidgets.QVBoxLayout(w)
        form = QtWidgets.QHBoxLayout()
        self.in_amount = money_spin(step=10_000)
        self.in_cat = QtWidgets.QComboBox()
        self.in_cat.addItems(L.CATS)
        self.in_note = QtWidgets.QLineEdit()
        self.in_note.setPlaceholderText("Ghi chú (vd: ăn trưa)")
        self.in_income = QtWidgets.QCheckBox("Thu nhập")
        btn_add = QtWidgets.QPushButton("Thêm")
        for wd in (self.in_amount, self.in_cat, self.in_note, self.in_income, btn_add):
            form.addWidget(wd, 1 if wd is self.in_note else 0)
        lay.addLayout(form)
        self.table = QtWidgets.QTableWidget(0, 5)
        self.table.setHorizontalHeaderLabels(["Ngày", "Loại", "Danh mục", "Ghi chú", "Số tiền"])
        self.table.horizontalHeader().setStretchLastSection(True)
        self.table.horizontalHeader().setSectionResizeMode(3, QtWidgets.QHeaderView.Stretch)
        self.table.setSelectionBehavior(QtWidgets.QAbstractItemView.SelectRows)
        self.table.setEditTriggers(QtWidgets.QAbstractItemView.NoEditTriggers)
        lay.addWidget(self.table, 1)
        btn_del = QtWidgets.QPushButton("Xoá khoản đang chọn")
        btn_del.setObjectName("danger")
        lay.addWidget(btn_del)
        btn_add.clicked.connect(self._add)
        btn_del.clicked.connect(self._delete)
        self.tabs.addTab(w, "Giao dịch")

    # ------------------------------------------------------------------ chi định kỳ
    def _build_recurring(self):
        w = QtWidgets.QWidget()
        lay = QtWidgets.QVBoxLayout(w)
        lay.addWidget(QtWidgets.QLabel("Khoản chi lặp lại mỗi tháng (tiền nhà, wifi, gói đăng ký...). Bạch Tuộc tự ghi vào sổ "
                                       "khi tới ngày."))
        form = QtWidgets.QHBoxLayout()
        self.rc_amount = money_spin(step=10_000)
        self.rc_cat = QtWidgets.QComboBox()
        self.rc_cat.addItems(L.CATS)
        self.rc_note = QtWidgets.QLineEdit()
        self.rc_note.setPlaceholderText("Ghi chú (vd: tiền nhà)")
        self.rc_day = QtWidgets.QSpinBox()
        self.rc_day.setRange(1, 28)
        self.rc_day.setPrefix("ngày ")
        btn = QtWidgets.QPushButton("Thêm")
        for wd in (self.rc_amount, self.rc_cat, self.rc_note, self.rc_day, btn):
            form.addWidget(wd, 1 if wd is self.rc_note else 0)
        lay.addLayout(form)
        self.rc_table = QtWidgets.QTableWidget(0, 4)
        self.rc_table.setHorizontalHeaderLabels(["Ngày hàng tháng", "Danh mục", "Ghi chú", "Số tiền"])
        self.rc_table.horizontalHeader().setStretchLastSection(True)
        self.rc_table.setSelectionBehavior(QtWidgets.QAbstractItemView.SelectRows)
        self.rc_table.setEditTriggers(QtWidgets.QAbstractItemView.NoEditTriggers)
        lay.addWidget(self.rc_table, 1)
        bd = QtWidgets.QPushButton("Xoá khoản đang chọn")
        bd.setObjectName("danger")
        lay.addWidget(bd)
        btn.clicked.connect(self._add_recurring)
        bd.clicked.connect(self._del_recurring)
        self.tabs.addTab(w, "Định kỳ")

    def _add_recurring(self):
        if self.rc_amount.value() <= 0:
            return
        self.store.add_recurring(self.rc_amount.value(), self.rc_cat.currentText(),
                                 self.rc_note.text().strip() or "chi định kỳ", self.rc_day.value())
        self.rc_amount.setValue(0)
        self.rc_note.clear()
        self.refresh()

    def _del_recurring(self):
        for r in {i.row() for i in self.rc_table.selectedIndexes()}:
            it = self.rc_table.item(r, 0)
            if it is not None:
                self.store.remove_recurring(it.data(Qt.UserRole))
        self.refresh()

    # ------------------------------------------------------------------ báo cáo
    def _build_report(self):
        w = QtWidgets.QWidget()
        lay = QtWidgets.QVBoxLayout(w)
        row = QtWidgets.QHBoxLayout()
        row.addWidget(QtWidgets.QLabel("Kỳ báo cáo:"))
        self.rep_combo = QtWidgets.QComboBox()
        self.rep_kinds = [("Tuần này", "week"), ("Tuần trước", "last_week"), ("Tháng này", "month"), ("Tháng trước", "last_month")]
        self.rep_combo.addItems([k for k, _ in self.rep_kinds])
        row.addWidget(self.rep_combo)
        row.addStretch(1)
        lay.addLayout(row)
        self.rep_text = QtWidgets.QTextEdit()
        self.rep_text.setReadOnly(True)
        lay.addWidget(self.rep_text, 1)
        self.rep_combo.currentIndexChanged.connect(self._fill_report)
        self.tabs.addTab(w, "Báo cáo")

    def _fill_report(self):
        kind = self.rep_kinds[self.rep_combo.currentIndex()][1]
        self.rep_text.setPlainText(L.make_report(self.store, kind)[1])

    # ------------------------------------------------------------------ kế hoạch
    def _build_plan(self):
        w = QtWidgets.QWidget()
        lay = QtWidgets.QVBoxLayout(w)
        form = QtWidgets.QFormLayout()
        self.sp_income = money_spin(step=500_000)
        self.sp_total = money_spin(step=500_000)
        self.sp_goal = money_spin(step=100_000)
        form.addRow("Thu nhập dự kiến mỗi tháng:", self.sp_income)
        form.addRow("Tổng ngân sách chi tiêu mỗi tháng:", self.sp_total)
        form.addRow("Mục tiêu tiết kiệm mỗi tháng:", self.sp_goal)
        lay.addLayout(form)
        lay.addWidget(QtWidgets.QLabel("Ngân sách từng danh mục (0 = không đặt hạn mức)"))
        self.cat_spins = {}
        grid = QtWidgets.QGridLayout()
        for i, c in enumerate(L.CATS):
            sp = money_spin(step=100_000)
            self.cat_spins[c] = sp
            grid.addWidget(QtWidgets.QLabel(c), i // 2, (i % 2) * 2)
            grid.addWidget(sp, i // 2, (i % 2) * 2 + 1)
        lay.addLayout(grid)
        row = QtWidgets.QHBoxLayout()
        btn_sug = QtWidgets.QPushButton("Gợi ý phân bổ 50/30/20")
        btn_save = QtWidgets.QPushButton("Lưu kế hoạch")
        row.addWidget(btn_sug)
        row.addStretch(1)
        row.addWidget(btn_save)
        lay.addLayout(row)
        self.lbl_plan_note = QtWidgets.QLabel("Quy tắc 50/30/20: 50% thu nhập cho nhu cầu thiết yếu, 30% cho mong muốn, "
                                              "20% để tiết kiệm.")
        self.lbl_plan_note.setWordWrap(True)
        lay.addWidget(self.lbl_plan_note)
        lay.addStretch(1)
        btn_sug.clicked.connect(self._suggest)
        btn_save.clicked.connect(self._save_plan)
        self.tabs.addTab(w, "Kế hoạch ngân sách")

    # ------------------------------------------------------------------ hành động
    def _shift(self, d):
        m = self.month + d
        y = self.year
        if m < 1:
            m, y = 12, y - 1
        elif m > 12:
            m, y = 1, y + 1
        self.year, self.month = y, m
        self.refresh()

    def _add(self):
        amount = self.in_amount.value()
        if amount <= 0:
            return
        income = self.in_income.isChecked()
        today = date.today()
        ts = datetime.now().timestamp() if (self.year, self.month) == (today.year, today.month) \
            else datetime(self.year, self.month, 15, 12).timestamp()          # xem tháng khác thì ghi vào giữa tháng đó
        self.store.add(amount, self.in_cat.currentText(), self.in_note.text().strip() or ("thu nhập" if income else "khoản chi"),
                       income=income, ts=ts)
        self.in_amount.setValue(0)
        self.in_note.clear()
        self.in_income.setChecked(False)
        self.refresh()
        if self.on_change:
            self.on_change()

    def _delete(self):
        rows = {i.row() for i in self.table.selectedIndexes()}
        for r in rows:
            item = self.table.item(r, 0)
            if item is not None:
                self.store.remove(item.data(Qt.UserRole))
        self.refresh()
        if self.on_change:
            self.on_change()

    def _suggest(self):
        self.store.plan["income"] = self.sp_income.value()
        sg = self.store.suggest_503020()
        if sg is None:
            QtWidgets.QMessageBox.information(self, "Gợi ý", "Hãy nhập thu nhập dự kiến mỗi tháng trước nhé!")
            return
        self.sp_total.setValue(sg["total"])
        self.sp_goal.setValue(sg["goal"])
        for c, v in sg["cats"].items():
            if c in self.cat_spins:
                self.cat_spins[c].setValue(v)

    def _save_plan(self):
        plan = self.store.plan
        plan["income"] = self.sp_income.value()
        plan["total_budget"] = self.sp_total.value()
        plan["goal"] = self.sp_goal.value()
        plan["cats"] = {c: sp.value() for c, sp in self.cat_spins.items() if sp.value() > 0}
        self.store.save()
        self.refresh()
        if self.on_change:
            self.on_change()
        QtWidgets.QMessageBox.information(self, "Kế hoạch", "Đã lưu kế hoạch!")

    def _export(self):
        path, _ = QtWidgets.QFileDialog.getSaveFileName(self, "Xuất CSV", "so_chi_tieu.csv", "CSV (*.csv)")
        if path:
            self.store.export_csv(path)

    # ------------------------------------------------------------------ vẽ lại
    def refresh(self):
        y, m = self.year, self.month
        self.lbl_month.setText(f"{MONTHS[m]} / {y}")
        t = self.store.totals(y, m)
        fc = self.store.forecast(y, m)
        plan = self.store.plan
        self.lbl_income.setText(f"Thu nhập: {L.fmt_money(t['income'])}")
        self.lbl_spent.setText(f"Đã chi: {L.fmt_money(t['spent'])}")
        net = t["income"] - t["spent"]
        self.lbl_left.setText(f"Còn lại: {L.fmt_money(net)}")
        budget = plan.get("total_budget", 0)
        if budget > 0:
            pct = int(100 * t["spent"] / budget)
            self.bar_total.setRange(0, 100)
            self.bar_total.setValue(min(100, pct))
            self.bar_total.setFormat(f"{L.fmt_money(t['spent'])} / {L.fmt_money(budget)}  ({pct}%)")
        else:
            self.bar_total.setRange(0, 1)
            self.bar_total.setValue(0)
            self.bar_total.setFormat("Chưa đặt ngân sách (vào tab Kế hoạch)")
        msg = []
        if fc["elapsed"] > 0 and t["spent"] > 0:
            msg.append(f"Dự báo cuối tháng nếu cứ chi như hiện tại: {L.fmt_money(fc['projected'])}.")
        if fc["remain"] is not None:
            if fc["remain"] < 0:
                msg.append(f"Đã VƯỢT ngân sách {L.fmt_money(-fc['remain'])}!")
            elif fc["left_days"] > 0:
                msg.append(f"Còn {L.fmt_money(fc['remain'])}, tức là được tiêu khoảng {L.fmt_money(fc['per_day'])}/ngày "
                           f"trong {fc['left_days']} ngày còn lại.")
            else:
                msg.append(f"Còn dư {L.fmt_money(fc['remain'])} so với ngân sách.")
            if fc["projected"] > budget > 0:
                msg.append(f"Với nhịp này bạn sẽ vượt ngân sách khoảng {L.fmt_money(fc['projected'] - budget)}.")
        self.lbl_forecast.setText("\n".join(msg) or "Chưa có khoản chi nào trong tháng này.")
        goal = plan.get("goal", 0)
        if goal > 0 and t["income"] > 0:
            saved = net
            self.lbl_goal.setText(f"Tiết kiệm tháng này: {L.fmt_money(saved)} / mục tiêu {L.fmt_money(goal)} "
                                  f"({max(0, int(100 * saved / goal))}%)")
        elif goal > 0:
            self.lbl_goal.setText(f"Mục tiêu tiết kiệm mỗi tháng: {L.fmt_money(goal)} (ghi thu nhập để theo dõi)")
        else:
            self.lbl_goal.setText("")
        while self.cat_box.count():
            it = self.cat_box.takeAt(0)
            if it.widget():
                it.widget().deleteLater()
        cats = plan.get("cats", {})
        for c in L.CATS:
            spent = t["by_cat"].get(c, 0)
            lim = cats.get(c, 0)
            if spent == 0 and lim == 0:
                continue
            row = QtWidgets.QWidget()
            h = QtWidgets.QHBoxLayout(row)
            h.setContentsMargins(0, 0, 0, 0)
            name = QtWidgets.QLabel(c)
            name.setMinimumWidth(90)
            bar = QtWidgets.QProgressBar()
            if lim > 0:
                pct = int(100 * spent / lim)
                bar.setRange(0, 100)
                bar.setValue(min(100, pct))
                bar.setFormat(f"{L.fmt_money(spent)} / {L.fmt_money(lim)}  ({pct}%)")
                if pct >= 100:
                    bar.setStyleSheet("QProgressBar::chunk { background: #d0607a; }")
                elif pct >= 80:
                    bar.setStyleSheet("QProgressBar::chunk { background: #e0a040; }")
            else:
                bar.setRange(0, 1)
                bar.setValue(1)
                bar.setFormat(f"{L.fmt_money(spent)}  (chưa đặt hạn mức)")
            h.addWidget(name)
            h.addWidget(bar, 1)
            self.cat_box.addWidget(row)
        # giao dịch
        entries = self.store.month_entries(y, m)
        self.table.setRowCount(len(entries))
        for r, e in enumerate(entries):
            d = datetime.fromtimestamp(e["ts"])
            vals = [d.strftime("%d/%m %H:%M"), "Thu" if e.get("income") else "Chi", e["cat"], e.get("note", ""),
                    ("+" if e.get("income") else "-") + L.fmt_money(e["amount"])]
            for c, v in enumerate(vals):
                item = QtWidgets.QTableWidgetItem(v)
                if c == 0:
                    item.setData(Qt.UserRole, e["id"])
                if c == 4:
                    item.setForeground(QtGui.QColor("#2c8c4c" if e.get("income") else "#b03050"))
                    item.setTextAlignment(Qt.AlignRight | Qt.AlignVCenter)
                self.table.setItem(r, c, item)
        # biểu đồ theo ngày
        import calendar as _cal
        days = _cal.monthrange(y, m)[1]
        per = [0] * days
        for e in entries:
            if not e.get("income"):
                per[datetime.fromtimestamp(e["ts"]).day - 1] += e["amount"]
        td = date.today()
        self.bars.set_data(per, td.day if (td.year, td.month) == (y, m) else 0)
        # chi định kỳ
        rec = self.store.recurring
        self.rc_table.setRowCount(len(rec))
        for r, it in enumerate(sorted(rec, key=lambda x: x["day"])):
            for c, v in enumerate([f"ngày {it['day']}", it["cat"], it["note"], L.fmt_money(it["amount"])]):
                cell = QtWidgets.QTableWidgetItem(v)
                if c == 0:
                    cell.setData(Qt.UserRole, it["id"])
                self.rc_table.setItem(r, c, cell)
        self._fill_report()
        # kế hoạch
        self.sp_income.setValue(int(plan.get("income", 0)))
        self.sp_total.setValue(int(plan.get("total_budget", 0)))
        self.sp_goal.setValue(int(plan.get("goal", 0)))
        for c, sp in self.cat_spins.items():
            sp.setValue(int(cats.get(c, 0)))
