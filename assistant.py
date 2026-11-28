"""Các "việc trợ thủ" cho pet, phần logic thuần (không vẽ gì):
  - Reminders: nhắc việc có giờ cụ thể, nhớ cả khi tắt máy (data/reminders.json) + hiểu câu tiếng Việt.
  - Dọn thư mục Tải xuống (có kế hoạch, có xác nhận, có hoàn tác).
  - NoticeWatcher: đọc thông báo (toast) của Windows do TRÌNH DUYỆT gửi (Chrome, Edge, Cốc Cốc, Firefox...) để cú báo lại.
"""
import asyncio
import json
import re
import shutil
import threading
import time
from datetime import datetime, timedelta
from pathlib import Path

from PyQt5 import QtCore

from appfinder import norm

VI_WD = ["Thứ Hai", "Thứ Ba", "Thứ Tư", "Thứ Năm", "Thứ Sáu", "Thứ Bảy", "Chủ nhật"]
_WD_WORD = {"hai": 0, "2": 0, "ba": 1, "3": 1, "tư": 2, "tu": 2, "4": 2, "năm": 3, "nam": 3, "5": 3,
            "sáu": 4, "sau": 4, "6": 4, "bảy": 5, "bay": 5, "7": 5}


# ====================================================================== NHẮC VIỆC CÓ GIỜ
class Reminders:
    def __init__(self, path):
        self.path = Path(path)
        self.items = self._load()

    def _load(self):
        try:
            data = json.loads(self.path.read_text(encoding="utf-8"))
            return [d for d in data if isinstance(d, dict) and "ts" in d and "text" in d]
        except Exception:
            return []

    def save(self):
        try:
            self.path.write_text(json.dumps(self.items, ensure_ascii=False, indent=2), encoding="utf-8")
        except Exception:
            pass

    def add(self, ts, text, repeat=None):
        item = dict(id=int(time.time() * 1000), ts=float(ts), text=text, repeat=repeat)
        self.items.append(item)
        self.save()
        return item

    def pop_due(self, now):
        """Trả về [(việc, số giây đã trễ)] cho các việc tới hạn; việc lặp lại được dời sang lần sau."""
        out = []
        for it in list(self.items):
            if it["ts"] <= now:
                out.append((dict(it), now - it["ts"]))
                if it.get("repeat"):
                    step = 86400 if it["repeat"] == "daily" else 7 * 86400
                    while it["ts"] <= now:
                        it["ts"] += step
                else:
                    self.items.remove(it)
        if out:
            self.save()
        return out

    def sorted(self):
        return sorted(self.items, key=lambda x: x["ts"])

    def remove_index(self, i):
        lst = self.sorted()
        if 0 <= i < len(lst):
            self.items.remove(lst[i])
            self.save()
            return True
        return False

    def clear(self):
        self.items = []
        self.save()


def describe(ts, repeat=None):
    d = datetime.fromtimestamp(ts)
    today = datetime.now().date()
    if d.date() == today:
        day = "hôm nay"
    elif d.date() == today + timedelta(days=1):
        day = "ngày mai"
    else:
        day = f"{VI_WD[d.weekday()]} {d.day:02d}/{d.month:02d}"
    rep = {"daily": " (mỗi ngày)", "weekly": " (mỗi tuần)"}.get(repeat, "")
    return f"{d.hour:02d}:{d.minute:02d} {day}{rep}"


_T_AFTER = re.compile(r"(?:lúc|luc|vào|vao|khoảng|khoang|đúng|dung)?\s*\b(\d{1,2})\s*(?:h|giờ|gio|:)\s*(\d{1,2})?\s*"
                      r"(rưỡi|ruoi)?\s*(?:phút|phut)?\s*(sáng|sang|trưa|trua|chiều|chieu|tối|toi|đêm|dem)?")
_T_BEFORE = re.compile(r"(sáng|sang|trưa|trua|chiều|chieu|tối|toi|đêm|dem)\s*(?:lúc|luc)?\s*(\d{1,2})\s*(?:h|giờ|gio|:)\s*(\d{1,2})?")
_WEEKDAY = re.compile(r"(?:(mỗi|moi|hàng|hang)\s+)?(?:thứ|thu)\s*(hai|ba|tư|tu|năm|nam|sáu|sau|bảy|bay|[2-7])\b"
                      r"|\bt([2-7])\b|(chủ nhật|chu nhat|\bcn\b)")
_DATE_SLASH = re.compile(r"\b(\d{1,2})\s*[/\-]\s*(\d{1,2})(?:\s*[/\-]\s*(\d{2,4}))?\b")
_DATE_DAY = re.compile(r"(?:ngày|ngay)\s*(\d{1,2})\b(?!\s*(?:h|giờ|gio|:))")
_REPEAT = re.compile(r"(mỗi|moi|hàng|hang)\s+(ngày|ngay|tuần|tuan)")


def parse_reminder(text, now=None):
    """'nhắc tôi nộp báo cáo lúc 15h thứ sáu' -> dict(kind='remind', ts, text, repeat, nice).
    Trả None nếu không phải nhắc việc theo giờ cụ thể (vd 'nhắc tôi sau 30 phút' dành cho hẹn giờ)."""
    now = now or datetime.now()
    low = text.lower().strip()
    n = norm(low)
    if not re.search(r"\b(nhac|hen gio|bao thuc|dat bao thuc)\b", n):
        return None
    if re.search(r"\b(sau|trong)\s+\d", n):
        return None
    spans = []
    hour = minute = None
    m = _T_AFTER.search(low)
    part = None
    if m and (m.group(1) and int(m.group(1)) <= 24):
        hour = int(m.group(1))
        minute = 30 if m.group(3) else int(m.group(2) or 0)
        part = m.group(4)
        spans.append(m.span())
    else:
        m = _T_BEFORE.search(low)
        if m:
            part, hour, minute = m.group(1), int(m.group(2)), int(m.group(3) or 0)
            spans.append(m.span())
    if hour is not None:
        if minute > 59 or hour > 24:
            return None
        pn = norm(part or "")
        if pn in ("chieu", "toi", "dem") and hour < 12:
            hour += 12
        elif pn == "trua" and hour < 10:
            hour += 12
        if hour == 24:
            hour = 0

    day = None
    repeat = None
    rep = _REPEAT.search(low)
    if rep:
        repeat = "daily" if norm(rep.group(2)) == "ngay" else "weekly"
        spans.append(rep.span())
    wd = _WEEKDAY.search(low)
    target_wd = None
    if wd:
        word = wd.group(2) or wd.group(3) or "6"
        if wd.group(4):
            target_wd = 6
        else:
            target_wd = _WD_WORD.get(norm(word), _WD_WORD.get(word))
        if wd.group(1):
            repeat = "weekly"
        spans.append(wd.span())
    explicit = False
    if re.search(r"hôm nay|hom nay", low):
        day = now.date()
        explicit = True
        mm = re.search(r"hôm nay|hom nay", low)
        spans.append(mm.span())
    elif re.search(r"ngày mai|ngay mai|\bmai\b", low):
        day = now.date() + timedelta(days=1)
        explicit = True
        mm = re.search(r"ngày mai|ngay mai|\bmai\b", low)
        spans.append(mm.span())
    elif re.search(r"ngày kia|ngay kia|\bmốt\b|\bmot\b", low):
        day = now.date() + timedelta(days=2)
        explicit = True
        mm = re.search(r"ngày kia|ngay kia|\bmốt\b|\bmot\b", low)
        spans.append(mm.span())
    elif target_wd is not None:
        delta = (target_wd - now.weekday()) % 7
        day = now.date() + timedelta(days=delta)
        explicit = True
    else:
        ds = _DATE_SLASH.search(low)
        if ds and 1 <= int(ds.group(1)) <= 31 and 1 <= int(ds.group(2)) <= 12:
            y = int(ds.group(3)) if ds.group(3) else now.year
            y = y + 2000 if y < 100 else y
            try:
                day = datetime(y, int(ds.group(2)), int(ds.group(1))).date()
                explicit = True
                spans.append(ds.span())
            except ValueError:
                return dict(kind="say", text="Ngày đó không có thật, bạn kiểm tra lại giúp mình nhé!")
        else:
            dd = _DATE_DAY.search(low)
            if dd and 1 <= int(dd.group(1)) <= 31:
                try:
                    cand = datetime(now.year, now.month, int(dd.group(1))).date()
                    if cand < now.date():
                        mth = now.month % 12 + 1
                        cand = datetime(now.year + (1 if now.month == 12 else 0), mth, int(dd.group(1))).date()
                    day = cand
                    explicit = True
                    spans.append(dd.span())
                except ValueError:
                    return dict(kind="say", text="Ngày đó không có thật, bạn kiểm tra lại giúp mình nhé!")
    if hour is None and not explicit and not repeat:
        return None                                   # không có giờ cũng không có ngày: không phải nhắc theo giờ
    if hour is None:
        hour, minute = 9, 0
    if day is None:
        day = now.date()
    dt = datetime(day.year, day.month, day.day, hour, minute)
    if dt <= now:
        if repeat == "weekly" and target_wd is not None:
            dt += timedelta(days=7)
        elif not explicit or repeat == "daily":
            dt += timedelta(days=1)
        else:
            return dict(kind="say", text=f"Thời điểm {describe(dt.timestamp())} đã qua rồi, bạn đặt lại giúp mình nhé!")
    # --- nội dung việc cần nhắc: bỏ các cụm giờ/ngày/lặp lại và đầu câu "nhắc tôi" ---
    keep = []
    last = 0
    for a, b in sorted(spans):
        if a >= last:
            keep.append(text[last:a])
            last = b
    keep.append(text[last:])
    body = " ".join(keep)
    body = re.sub(r"(?i)^\s*(nhắc|nhac|hẹn giờ|hen gio|đặt báo thức|dat bao thuc|báo thức|bao thuc)\s*"
                  r"(tôi|toi|mình|minh|giúp|giùm|dùm|dum|cho)?\s*(tôi|toi|mình|minh)?\s*(nhé|nha|giúp|giùm)?", " ", body)
    body = re.sub(r"(?i)\b(lúc|luc|vào|vao|nhé|nha|đúng|dung)\b", " ", body)
    body = re.sub(r"\s+", " ", body).strip(" ,.;:-")
    return dict(kind="remind", ts=dt.timestamp(), text=body or "việc đã hẹn", repeat=repeat,
                nice=describe(dt.timestamp(), repeat))


# ====================================================================== DỌN THƯ MỤC TẢI XUỐNG
CATS = [
    ("Ảnh", {"jpg", "jpeg", "png", "gif", "webp", "bmp", "heic", "svg", "tif", "tiff", "ico"}),
    ("Video", {"mp4", "mkv", "avi", "mov", "wmv", "webm", "flv", "m4v"}),
    ("Âm thanh", {"mp3", "wav", "flac", "m4a", "ogg", "aac", "wma"}),
    ("Tài liệu", {"pdf", "doc", "docx", "xls", "xlsx", "ppt", "pptx", "txt", "csv", "md", "rtf", "odt", "ods", "epub"}),
    ("Nén", {"zip", "rar", "7z", "tar", "gz", "bz2", "xz"}),
    ("Cài đặt", {"exe", "msi", "msix", "apk", "iso", "dmg", "appx"}),
    ("Code", {"py", "js", "ts", "html", "css", "json", "xml", "ipynb", "c", "cpp", "h", "java", "ino", "sql", "yml", "yaml"}),
]
CAT_NAMES = {c for c, _ in CATS} | {"Khác"}
PARTIAL = {"crdownload", "part", "tmp", "download", "partial", "opdownload"}
UNDO_FILE_NAME = "cleanup_undo.json"


def downloads_dir():
    try:
        import ctypes
        from ctypes import wintypes

        class GUID(ctypes.Structure):
            _fields_ = [("a", wintypes.DWORD), ("b", wintypes.WORD), ("c", wintypes.WORD), ("d", ctypes.c_ubyte * 8)]

        g = GUID()
        ctypes.windll.ole32.CLSIDFromString("{374DE290-123F-4565-9164-39C4925E467B}", ctypes.byref(g))
        out = ctypes.c_wchar_p()
        if ctypes.windll.shell32.SHGetKnownFolderPath(ctypes.byref(g), 0, None, ctypes.byref(out)) == 0:
            p = Path(out.value)
            ctypes.windll.ole32.CoTaskMemFree(out)
            if p.is_dir():
                return p
    except Exception:
        pass
    return Path.home() / "Downloads"


def category_of(path):
    ext = path.suffix.lower().lstrip(".")
    for name, exts in CATS:
        if ext in exts:
            return name
    return "Khác"


def plan_cleanup(folder, min_age=600):
    """-> {tên nhóm: [đường dẫn]} cho các tệp nằm trực tiếp trong folder. Bỏ qua thư mục, tệp ẩn, tệp đang tải dở
    và tệp mới sửa trong `min_age` giây (có thể vẫn đang tải)."""
    plan = {}
    now = time.time()
    folder = Path(folder)
    try:
        entries = list(folder.iterdir())
    except OSError:
        return plan
    for p in entries:
        try:
            if not p.is_file() or p.name.startswith(".") or p.name.lower() == "desktop.ini":
                continue
            if p.suffix.lower().lstrip(".") in PARTIAL:
                continue
            if now - p.stat().st_mtime < min_age:
                continue
        except OSError:
            continue
        plan.setdefault(category_of(p), []).append(p)
    return plan


def _unique(dest):
    if not dest.exists():
        return dest
    stem, suf = dest.stem, dest.suffix
    i = 2
    while True:
        cand = dest.with_name(f"{stem} ({i}){suf}")
        if not cand.exists():
            return cand
        i += 1


def do_cleanup(plan, folder, undo_path):
    """Chuyển tệp vào thư mục con theo nhóm. Ghi nhật ký để hoàn tác. -> (số tệp đã chuyển, danh sách lỗi)."""
    folder = Path(folder)
    moves, errors = [], []
    for cat, files in plan.items():
        sub = folder / cat
        try:
            sub.mkdir(exist_ok=True)
        except OSError as ex:
            errors.append(f"{cat}: {ex}")
            continue
        for f in files:
            try:
                dst = _unique(sub / f.name)
                shutil.move(str(f), str(dst))
                moves.append([str(dst), str(f)])
            except Exception as ex:
                errors.append(f"{f.name}: {ex}")
    if moves:
        try:
            Path(undo_path).write_text(json.dumps(moves, ensure_ascii=False, indent=1), encoding="utf-8")
        except Exception:
            pass
    return len(moves), errors


def undo_cleanup(undo_path):
    """Đưa các tệp của lần dọn gần nhất về chỗ cũ. -> (số tệp đã khôi phục, số tệp bỏ qua)."""
    p = Path(undo_path)
    try:
        moves = json.loads(p.read_text(encoding="utf-8"))
    except Exception:
        return 0, 0
    ok = skipped = 0
    parents = set()
    for dst, src in moves:
        d, s = Path(dst), Path(src)
        if not d.exists():
            skipped += 1
            continue
        try:
            parents.add(d.parent)
            shutil.move(str(d), str(_unique(s)))
            ok += 1
        except Exception:
            skipped += 1
    for pa in parents:
        try:
            if pa.name in CAT_NAMES and not any(pa.iterdir()):
                pa.rmdir()
        except OSError:
            pass
    try:
        p.unlink()
    except OSError:
        pass
    return ok, skipped


# ====================================================================== THÔNG BÁO CỦA TRÌNH DUYỆT
BROWSERS = (("chrome", "Chrome"), ("edge", "Edge"), ("firefox", "Firefox"), ("brave", "Brave"), ("opera", "Opera"),
            ("vivaldi", "Vivaldi"), ("cốc cốc", "Cốc Cốc"), ("coc coc", "Cốc Cốc"), ("coccoc", "Cốc Cốc"),
            ("chromium", "Chromium"))


def browser_name(display_name, aumid):
    """Tên trình duyệt nếu thông báo do trình duyệt gửi, không thì None (Zalo, Windows... bị bỏ qua)."""
    hay = f"{display_name} {aumid}".lower()
    for key, name in BROWSERS:
        if key in hay:
            return name
    return None


class NoticeWatcher(QtCore.QObject):
    """Luồng nền hỏi danh sách thông báo (toast) của Windows mỗi 2 giây, phát tín hiệu cho từng thông báo MỚI của
    trình duyệt. Dùng UserNotificationListener của Windows (cần người dùng cho phép trong Cài đặt thông báo)."""
    notice = QtCore.pyqtSignal(dict)
    status = QtCore.pyqtSignal(str)

    def __init__(self, skip_existing=True):
        super().__init__()
        self.skip_existing = skip_existing
        self._stop = False
        self._thread = None

    def start(self):
        self._thread = threading.Thread(target=self._run, daemon=True)
        self._thread.start()

    def stop(self):
        self._stop = True

    def _run(self):
        try:
            asyncio.run(self._main())
        except Exception as ex:                          # winrt chưa cài / không hỗ trợ -> báo một lần rồi thôi
            self.status.emit(f"lỗi: {type(ex).__name__}")

    async def _main(self):
        from winrt.windows.ui.notifications import NotificationKinds
        from winrt.windows.ui.notifications.management import UserNotificationListener, UserNotificationListenerAccessStatus
        lst = UserNotificationListener.current
        st = await lst.request_access_async()
        if st != UserNotificationListenerAccessStatus.ALLOWED:
            self.status.emit("Windows chưa cho phép đọc thông báo")
            return
        self.status.emit("ok")
        seen = set()
        first = self.skip_existing
        recent = {}
        while not self._stop:
            try:
                items = await lst.get_notifications_async(NotificationKinds.TOAST)
                for n in items:
                    nid = n.id
                    if nid in seen:
                        continue
                    seen.add(nid)
                    if first:
                        continue
                    info = self._parse(n)
                    if not info:
                        continue
                    key = (info["app"], info["title"], info["body"])
                    if time.time() - recent.get(key, 0) < 30:          # cùng nội dung vừa báo: bỏ qua
                        continue
                    recent[key] = time.time()
                    self.notice.emit(info)
            except Exception:
                pass
            first = False
            if len(seen) > 5000:
                seen.clear()
            await asyncio.sleep(2.0)

    @staticmethod
    def _parse(n):
        try:
            app = n.app_info.display_info.display_name or ""
            aumid = n.app_info.app_user_model_id or ""
            name = browser_name(app, aumid)
            if not name:
                return None
            texts = []
            for bd in n.notification.visual.bindings:
                for e in bd.get_text_elements():
                    if e.text:
                        texts.append(str(e.text).strip())
            if not texts:
                return None
            return dict(id=int(n.id), app=name, title=texts[0][:140], body=" ".join(texts[1:])[:300],
                        site=app, ts=time.time())
        except Exception:
            return None
