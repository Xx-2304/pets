"""Gợi ý, lịch sử phiên và xác nhận cho lệnh gõ của pet."""
from datetime import datetime
from urllib.parse import quote, quote_plus

from PyQt5 import QtCore, QtWidgets
from PyQt5.QtCore import Qt

import appfinder
import ledger
from reading_ui import ReadingDialog, SavePageDialog
from appfinder import norm


EXAMPLES = (
    "mở YouTube", "tìm quán cà phê gần đây", "dịch hello sang tiếng Việt",
    "tính 12*7", "hẹn giờ 10 phút", "nhắc họp lúc 9h30 ngày mai",
    "ghi chú mua sữa", "ăn trưa 45k", "lương 10tr", "heo nhảy đi", "cú bay đi",
    "gọi cả nhóm lại đây", "lưu trang này để đọc sau", "đọc sau",
)


def search_results(hub, text, *, shortcuts=None):
    query = norm(text)
    if not text.strip():
        return []
    words = query.split()

    def matches(label):
        return bool(words) and all(word in norm(label) for word in words)

    results = [("Ứng dụng", row["name"], "open", row["path"])
               for row in appfinder.search(text, hub.cfg.get("shortcuts", ()) if shortcuts is None else shortcuts, limit=4)]
    results += [("Macro", name, "macro", name) for name in hub.cfg.get("macros", {}) if matches(name)][:4]
    pages = sorted(hub.reading_list.pages, key=lambda page: not page.get("notified"))
    results += [("Đến giờ đọc" if page.get("notified") else "Đọc sau", page["title"], "open", page["url"])
                for page in pages if query == "doc sau" or matches(page["title"] + " " + page["url"])][:5]
    results += [("Lệnh", command, "command", command) for command in dict.fromkeys((*hub.command_history, *EXAMPLES))
                if matches(command)][:5]
    results.append(("Web", text, "open", hub.cfg["search_url"].format(q=quote_plus(text))))
    results.append(("Tìm trong Windows", text, "open", "search-ms:query=" + quote(text, safe="")))
    return results


def confirm_transaction(cmd, parent=None):
    dialog = QtWidgets.QDialog(parent, Qt.Dialog | Qt.WindowStaysOnTopHint)
    dialog.setWindowTitle("Xác nhận giao dịch")
    dialog.setMinimumWidth(320)
    layout = QtWidgets.QVBoxLayout(dialog)
    fields = QtWidgets.QFormLayout()
    layout.addLayout(fields)
    kind = "Khoản thu" if cmd["income"] else "Khoản chi"
    day = datetime.fromtimestamp(cmd["ts"]).strftime("%d/%m/%Y")
    for label, value in ((kind, ledger.fmt_money(cmd["amount"])), ("Danh mục", cmd["cat"]),
                         ("Nội dung", cmd["note"]), ("Ngày giao dịch", day)):
        field = QtWidgets.QLabel(value)
        field.setTextFormat(Qt.PlainText)
        field.setWordWrap(True)
        fields.addRow(label, field)
    buttons = QtWidgets.QDialogButtonBox()
    buttons.addButton("Ghi vào sổ", QtWidgets.QDialogButtonBox.AcceptRole)
    cancel = buttons.addButton("Quay lại", QtWidgets.QDialogButtonBox.RejectRole)
    layout.addWidget(buttons)
    buttons.accepted.connect(dialog.accept)
    buttons.rejected.connect(dialog.reject)
    cancel.setDefault(True)
    cancel.setFocus()
    return dialog.exec_() == QtWidgets.QDialog.Accepted


class CommandBox(QtWidgets.QWidget):
    submitted = QtCore.pyqtSignal()

    def __init__(self, hub, run, parent=None, *, browser_window=None, executor=None):
        super().__init__(parent)
        self.hub = hub
        self.run = run
        self.browser_window = browser_window
        self.executor = executor
        self.edit = QtWidgets.QLineEdit()
        self.edit.setPlaceholderText("Tìm ứng dụng, macro, trang đã lưu hoặc gõ lệnh")
        self.edit.setAccessibleName("Tìm kiếm trong Pets")
        send = QtWidgets.QPushButton("Gửi")
        send.setAutoDefault(False)
        send.clicked.connect(self._send)
        self.edit.returnPressed.connect(self._send)

        layout = QtWidgets.QGridLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(self.edit, 0, 0, 1, 3)
        layout.addWidget(send, 0, 3)
        self.results = QtWidgets.QListWidget()
        self.results.setAccessibleName("Kết quả tìm kiếm")
        self.results.setMaximumHeight(144)
        self.results.itemActivated.connect(lambda _: self._send())
        self.results.hide()
        layout.addWidget(self.results, 1, 0, 1, 4)
        self.edit.installEventFilter(self)
        self.edit.textChanged.connect(self._refresh_results)
        for col, (label, populate) in enumerate((("Gợi ý", self._suggest), ("Lịch sử phiên này", self._history))):
            button = QtWidgets.QPushButton(label)
            button.setAutoDefault(False)
            menu = QtWidgets.QMenu(button)
            menu.aboutToShow.connect(lambda m=menu, fn=populate: fn(m))
            button.setMenu(menu)
            layout.addWidget(button, 2, col)
        for col, (label, action) in enumerate((("Lưu trang", self._save_page), ("Đọc sau", self._reading)), 2):
            button = QtWidgets.QPushButton(label)
            button.setAutoDefault(False)
            button.clicked.connect(action)
            layout.addWidget(button, 2, col)
        layout.setColumnStretch(2, 1)

    def _examples(self):
        return (*EXAMPLES, *self.hub.cfg.get("macros", {}))

    def _refresh_results(self):
        self.results.clear()
        shortcuts = self.executor.cfg.get("shortcuts", ()) if self.executor is not None else None
        for category, label, kind, value in search_results(self.hub, self.edit.text().strip(), shortcuts=shortcuts):
            item = QtWidgets.QListWidgetItem(f"{category} · {label}")
            item.setData(Qt.UserRole, (kind, value))
            self.results.addItem(item)
        self.results.setCurrentRow(-1)
        self.results.setVisible(self.results.count() > 0)

    def eventFilter(self, watched, event):
        if watched is self.edit and event.type() == QtCore.QEvent.KeyPress and self.results.count():
            if event.key() in (Qt.Key_Up, Qt.Key_Down):
                row = self.results.currentRow()
                if event.key() == Qt.Key_Down:
                    row = min(row + 1, self.results.count() - 1)
                else:
                    row = (self.results.count() - 1) if row < 0 else row - 1
                self.results.setCurrentRow(row)
                return True
        return super().eventFilter(watched, event)

    def _save_page(self):
        window = self.browser_window or self.hub.last_browser_window
        if SavePageDialog(self.hub.reading_list, window, self).exec_():
            self._refresh_results()

    def _reading(self):
        ReadingDialog(self.hub, self).exec_()
        self._refresh_results()

    def _fill(self, text):
        self.edit.setText(text)
        self.edit.setFocus()

    def _add_choice(self, menu, text):
        label = text if len(text) <= 75 else text[:74] + "…"
        menu.addAction(label.replace("&", "&&"), lambda _=False, t=text: self._fill(t))

    def _suggest(self, menu):
        menu.clear()
        for text in self._examples():
            self._add_choice(menu, text)

    def _history(self, menu):
        menu.clear()
        if not self.hub.command_history:
            menu.addAction("Chưa có lệnh nào").setEnabled(False)
            return
        for text in self.hub.command_history:
            self._add_choice(menu, text)
        menu.addSeparator()
        menu.addAction("Xoá lịch sử", self._clear_history)

    def _clear_history(self):
        self.hub.command_history.clear()
        self._refresh_results()

    def _send(self):
        text = self.edit.text().strip()
        if not text:
            return
        selected = self.results.currentItem()
        kind, value = selected.data(Qt.UserRole) if selected else ("command", text)
        if kind == "command" and norm(value).startswith("luu trang"):
            self._save_page()
            return
        if kind == "command" and norm(value) in ("doc sau", "trang da luu"):
            self._reading()
            return
        approved = True

        def confirm(cmd):
            nonlocal approved
            approved = confirm_transaction(cmd, self)
            return approved

        if kind == "macro":
            pet = self.executor if self.executor is not None else self.hub.role_pet("macro")
            pet.run_macro(value)
        elif kind == "open":
            pet = self.executor if self.executor is not None else self.hub
            pet.launch(value)
        else:
            self.run(value, confirm)
        if not approved:
            self.edit.setFocus()
            return
        history = self.hub.command_history
        if kind == "command":
            if value in history:
                history.remove(value)
            history.appendleft(value)
        self.edit.clear()
        self._refresh_results()
        self.submitted.emit()
