"""Danh sách trang đọc sau và lịch báo, lưu cục bộ."""
import json
import os
import re
import time
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit


def page_url(text, timestamp=""):
    text = text.strip()
    if not text or any(c.isspace() or c in '\\<>"' for c in text):
        raise ValueError("Nhập liên kết HTTP hoặc HTTPS của trang.")
    if "://" not in text and re.match(r"^(?:[\w-]+\.)+[\w-]+(?:[/#?:]|$)", text):
        text = "https://" + text
    try:
        url = urlsplit(text)
        host = url.hostname or ""
        url.port  # Kiểm tra cổng nếu có.
    except ValueError:
        raise ValueError("Địa chỉ trang không hợp lệ.") from None
    if url.scheme not in ("http", "https") or not host or url.username is not None or url.password is not None:
        raise ValueError("Nhập liên kết HTTP hoặc HTTPS của trang.")
    if timestamp.strip():
        parts = timestamp.strip().split(":")
        if len(parts) > 3 or any(not p.isascii() or not p.isdigit() or len(p) > 8 for p in parts):
            raise ValueError("Nhập mốc video theo dạng 1:35 hoặc số giây.")
        if host not in ("youtube.com", "www.youtube.com", "m.youtube.com", "youtu.be"):
            raise ValueError("Mốc video hiện dùng cho liên kết YouTube.")
        seconds = 0
        for part in parts:
            seconds = seconds * 60 + int(part)
        args = [(k, v) for k, v in parse_qsl(url.query, keep_blank_values=True) if k not in ("t", "start")]
        args.append(("t", str(seconds)))
        return urlunsplit(url._replace(query=urlencode(args)))
    return text


class ReadingList:
    def __init__(self, path):
        self.path = path
        self.pages = []
        try:
            rows = json.loads(path.read_text(encoding="utf-8"))
            if isinstance(rows, list):
                for row in rows:
                    if isinstance(row, dict) and isinstance(row.get("url"), str) and isinstance(row.get("title"), str):
                        try:
                            self.pages.append(dict(row, url=page_url(row["url"])))
                        except ValueError:
                            continue
        except (OSError, ValueError):
            pass

    def _write(self, pages):
        temp = self.path.with_suffix(".tmp")
        temp.write_text(json.dumps(pages, ensure_ascii=False, indent=2), encoding="utf-8")
        os.replace(temp, self.path)
        self.pages = pages

    def save(self, url, title, reminder=None, timestamp=""):
        url = page_url(url, timestamp)
        page = dict(url=url, title=title.strip() or urlsplit(url).hostname,
                    saved_at=time.time(), reminder=reminder, notified=False)
        self._write([page, *(p for p in self.pages if p["url"] != url)])
        return page

    def remove(self, url):
        self._write([p for p in self.pages if p["url"] != url])

    def notify_due(self, now):
        due = [p for p in self.pages if isinstance(p.get("reminder"), (int, float))
               and p["reminder"] <= now and not p.get("notified")]
        if due:
            self._write([dict(p, notified=True) if p in due else p for p in self.pages])
        return due
