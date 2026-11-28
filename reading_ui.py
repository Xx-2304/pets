"""Lưu và mở lại trang từ thanh tìm kiếm Pets."""
import threading
import time
from datetime import datetime

from PyQt5 import QtCore, QtWidgets
from PyQt5.QtCore import Qt

import assistant
import reading_list
import winutil


class SavePageDialog(QtWidgets.QDialog):
    address_ready = QtCore.pyqtSignal(str)

    def __init__(self, store, window, parent=None):
        super().__init__(parent, Qt.Dialog | Qt.WindowStaysOnTopHint)
        self.store = store
        self.setWindowTitle("Lưu trang để đọc sau")
        self.resize(470, 220)
        form = QtWidgets.QFormLayout(self)
        self.url = QtWidgets.QLineEdit()
        self.url.setPlaceholderText("Dán URL nếu trình duyệt không cung cấp địa chỉ")
        self.title = QtWidgets.QLineEdit(window[1].rsplit(" - ", 1)[0] if window else "")
        self.marker = QtWidgets.QLineEdit()
        self.marker.setPlaceholderText("YouTube, ví dụ 1:35")
        self.reminder = QtWidgets.QLineEdit()
        self.reminder.setPlaceholderText("Ví dụ 20h hôm nay, hoặc để trống")
        self.status = QtWidgets.QLabel()
        self.status.setWordWrap(True)
        for label, field in (("Địa chỉ", self.url), ("Tên trang", self.title),
                             ("Mốc video", self.marker), ("Giờ nhắc", self.reminder)):
            form.addRow(label, field)
        form.addRow(self.status)
        buttons = QtWidgets.QDialogButtonBox()
        buttons.addButton("Lưu trang", QtWidgets.QDialogButtonBox.AcceptRole)
        buttons.addButton("Quay lại", QtWidgets.QDialogButtonBox.RejectRole)
        buttons.accepted.connect(self._save)
        buttons.rejected.connect(self.reject)
        form.addRow(buttons)
        self.address_ready.connect(self._show_address)
        if window:
            self.status.setText("Đang đọc ô địa chỉ của trình duyệt…")
            threading.Thread(target=self._read_address, args=(window,), daemon=True).start()

    def _read_address(self, window):
        address = winutil.browser_address(window)
        try:
            self.address_ready.emit(address)
        except RuntimeError:
            pass  # Người dùng đã đóng hộp thoại.

    def _show_address(self, address):
        if address and not self.url.text().strip():
            self.url.setText(address)
        self.status.setText("" if self.url.text().strip() else "Hãy sao chép địa chỉ từ trình duyệt rồi dán vào ô Địa chỉ.")

    def _save(self):
        when = self.reminder.text().strip()
        reminder = assistant.parse_reminder("nhắc đọc trang " + when) if when else None
        if when and (reminder is None or reminder["ts"] <= time.time()):
            self.status.setText("Nhập một thời điểm trong tương lai, ví dụ 20h hôm nay hoặc 9h ngày mai.")
            return
        try:
            self.store.save(self.url.text(), self.title.text(), reminder["ts"] if reminder else None, self.marker.text())
        except ValueError as exc:
            self.status.setText(str(exc))
            return
        except OSError:
            self.status.setText("Không lưu được trang. Hãy kiểm tra thư mục dữ liệu của Pets.")
            return
        self.accept()


class ReadingDialog(QtWidgets.QDialog):
    def __init__(self, hub, parent=None):
        super().__init__(parent, Qt.Dialog | Qt.WindowStaysOnTopHint)
        self.hub = hub
        self.setWindowTitle("Đọc sau")
        self.resize(520, 295)
        layout = QtWidgets.QVBoxLayout(self)
        self.list = QtWidgets.QListWidget()
        layout.addWidget(self.list)
        self.status = QtWidgets.QLabel()
        layout.addWidget(self.status)
        row = QtWidgets.QHBoxLayout()
        self.open_button = QtWidgets.QPushButton("Mở trang")
        self.remove_button = QtWidgets.QPushButton("Bỏ khỏi danh sách")
        close = QtWidgets.QPushButton("Đóng")
        for button in (self.open_button, self.remove_button, close):
            row.addWidget(button)
        layout.addLayout(row)
        self.open_button.clicked.connect(self._open)
        self.remove_button.clicked.connect(self._remove)
        self.list.itemDoubleClicked.connect(self._open)
        close.clicked.connect(self.reject)
        self._refresh()

    def _refresh(self):
        self.list.clear()
        for page in sorted(self.hub.reading_list.pages, key=lambda p: not p.get("notified")):
            when = page.get("reminder")
            date = datetime.fromtimestamp(when).strftime("%d/%m %H:%M") if isinstance(when, (int, float)) else ""
            label = page["title"] + (f" · {date}" if date else "")
            if page.get("notified"):
                label = "Đến giờ đọc · " + label
            item = QtWidgets.QListWidgetItem(label)
            item.setData(Qt.UserRole, page["url"])
            item.setToolTip(page["url"])
            self.list.addItem(item)
        self.list.setCurrentRow(0)
        for button in (self.open_button, self.remove_button):
            button.setEnabled(bool(self.list.count()))
        self.status.setText("" if self.list.count() else "Chưa có trang đã lưu.")

    def _open(self):
        item = self.list.currentItem()
        if item:
            self.hub.launch(item.data(Qt.UserRole))

    def _remove(self):
        item = self.list.currentItem()
        if item:
            try:
                self.hub.reading_list.remove(item.data(Qt.UserRole))
            except OSError:
                self.status.setText("Không cập nhật được danh sách.")
                return
            self._refresh()
