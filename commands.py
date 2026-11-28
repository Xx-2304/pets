"""Hiểu câu người dùng gõ cho pet và quyết định làm gì: điều khiển pet, tính toán, hẹn giờ, ghi chú,
mở trang web / tìm kiếm (Chrome), mở app. Không làm gì thật ở đây - chỉ trả về một "lệnh" để pet thực hiện."""
import ast
import operator
import re
from datetime import datetime
from urllib.parse import quote_plus

import appfinder
import assistant
import ledger
from appfinder import norm

SEARCH_ENGINES = [
    ("Google", "https://www.google.com/search?q={q}"),
    ("Bing", "https://www.bing.com/search?q={q}"),
    ("DuckDuckGo", "https://duckduckgo.com/?q={q}"),
    ("Cốc Cốc", "https://coccoc.com/search?query={q}"),
]

# --- điều khiển pet (khớp cả câu sau khi bỏ dấu) ---
PET_CMDS = {
    "goi ca nhom lai day": "call_group", "goi cac ban lai day": "call_group",
    "choi bong": "toggle_ball", "cat bong": "toggle_ball", "da bong": "toggle_ball",
    "tron tim": "start_hide_seek", "nhay mua": "do_dance", "nhay": "do_dance",
    "ke chuyen cuoi": "tell_joke", "chuyen cuoi": "tell_joke", "joke": "tell_joke",
    "khen toi": "compliment", "khen minh": "compliment", "khen": "compliment",
    "leo": "go_climb", "leo treo": "go_climb", "leo len": "go_climb",
    "go cua": "do_knock", "go cua so": "do_knock", "lo dau": "do_peek",
    "vay tay": "do_wave", "xin chao": "do_wave", "chao": "do_wave", "hello": "do_wave",
    "ngu": "go_sleep", "di ngu": "go_sleep", "thuc day": "wake_up", "day": "wake_up",
    "choi voi minh": "play", "choi cung": "play",
    "may gio": "tell_time", "may gio roi": "tell_time", "ngay may": "tell_time",
    "hom nay ngay may": "tell_time", "bay gio la may gio": "tell_time",
    "can nang": "tell_weight", "beo chua": "tell_weight", "pet beo chua": "tell_weight", "co beo khong": "tell_weight",
    "cuon tron": "do_roll", "lan tron": "do_roll", "cuon tron roi lan": "do_roll", "lan di": "do_roll",
    "bay": "do_fly", "bay di": "do_fly", "bay len": "do_fly", "cat canh": "do_fly",
    "xem nhac viec": "show_reminders", "danh sach nhac viec": "show_reminders", "nhac viec": "show_reminders",
    "cac nhac viec": "show_reminders", "xoa nhac viec": "clear_reminders", "xoa het nhac viec": "clear_reminders",
    "huy nhac viec": "clear_reminders", "doc thong bao": "show_notices", "thong bao": "show_notices",
    "xem thong bao": "show_notices", "thong bao trinh duyet": "show_notices", "cu im di": "mute_notices",
    "tat thong bao": "mute_notices", "im lang": "mute_notices", "im lang di": "mute_notices", "im di": "mute_notices", "im ngay": "mute_notices",
    "bat thong bao": "unmute_notices", "don tai xuong": "cleanup_downloads", "don downloads": "cleanup_downloads",
    "don dep tai xuong": "cleanup_downloads", "don thu muc tai xuong": "cleanup_downloads", "don dep": "cleanup_downloads",
    "hoan tac don": "undo_cleanup", "hoan tac don dep": "undo_cleanup",
    "xin loi": "calm_down", "binh tinh": "calm_down", "nguoi gian": "calm_down", "dung gian": "calm_down",
    "phan no": "tantrum", "noi gian": "tantrum", "thinh no": "tantrum", "het len": "tantrum",
    "ngup lan": "do_dive", "lan xuong nuoc": "do_dive", "boi di": "do_dive", "lan nuoc": "do_dive", "lan": "do_dive",
    "phun muc": "do_ink", "kho bau": "tell_coins", "bao nhieu xu": "tell_coins", "dem xu": "tell_coins",
    "so chi tieu": "open_ledger", "chi tieu": "open_ledger", "xem chi tieu": "open_ledger", "ke hoach chi tieu": "open_ledger",
    "chi tieu hom nay": "spend_today", "hom nay tieu bao nhieu": "spend_today", "chi tieu thang nay": "spend_month",
    "thang nay tieu bao nhieu": "spend_month", "con bao nhieu tien": "budget_left", "con duoc tieu bao nhieu": "budget_left",
    "xoa khoan cuoi": "ledger_undo", "huy khoan chi": "ledger_undo", "xoa khoan chi cuoi": "ledger_undo",
    "ghi chi tieu": "quick_expense_dialog",
    "bao cao tuan": "report_week", "bao cao thang": "report_month", "bao cao chi tieu": "report_month",
    "xem chi dinh ky": "list_recurring", "chi dinh ky": "list_recurring", "dinh ky": "list_recurring",
    "tap the duc": "do_exercise", "chay bo": "do_exercise", "dot mo": "do_exercise",
    "ghe bieu tuong": "go_icon", "cuoi": "do_laugh", "gian": "do_angry", "vuon vai": "do_stretch",
    "noi gi do": "chat_now", "tro chuyen": "chat_now",
}
FOOD_KEYS = {"ca": "fish", "pizza": "pizza", "banh quy": "cookie", "cookie": "cookie", "kem": "icecream",
             "banh mi": "bread", "pho": "pho", "tra sua": "boba", "tra sua tran chau": "boba", "sushi": "sushi",
             "banh trang": "banhtrang", "banh trang tron": "banhtrang", "banh trang nuong": "banhtrang",
             "mi cay": "micay", "mi": "micay", "ga ran": "garan", "ga": "garan", "ga ran kfc": "garan"}
FILLERS = {"di", "nha", "nhe", "oi", "giup", "dum", "ho", "pet", "ne", "nao", "xem"}

# --- trang web hay dùng: tên gọi -> (tên hiển thị, địa chỉ) ---
SITES = {
    "gmail": ("Gmail", "https://mail.google.com"), "mail": ("Gmail", "https://mail.google.com"),
    "drive": ("Google Drive", "https://drive.google.com"), "google drive": ("Google Drive", "https://drive.google.com"),
    "docs": ("Google Docs", "https://docs.google.com"), "sheets": ("Google Sheets", "https://sheets.google.com"),
    "slides": ("Google Slides", "https://slides.google.com"),
    "calendar": ("Google Calendar", "https://calendar.google.com"), "lich": ("Google Calendar", "https://calendar.google.com"),
    "facebook": ("Facebook", "https://www.facebook.com"), "fb": ("Facebook", "https://www.facebook.com"),
    "messenger": ("Messenger", "https://www.messenger.com"), "instagram": ("Instagram", "https://www.instagram.com"),
    "youtube": ("YouTube", "https://www.youtube.com"), "yt": ("YouTube", "https://www.youtube.com"),
    "tiktok": ("TikTok", "https://www.tiktok.com"), "github": ("GitHub", "https://github.com"),
    "chatgpt": ("ChatGPT", "https://chatgpt.com"), "gemini": ("Gemini", "https://gemini.google.com"),
    "claude": ("Claude", "https://claude.ai"), "maps": ("Google Maps", "https://www.google.com/maps"),
    "ban do": ("Google Maps", "https://www.google.com/maps"),
    "translate": ("Google Dịch", "https://translate.google.com"), "dich": ("Google Dịch", "https://translate.google.com"),
    "shopee": ("Shopee", "https://shopee.vn"), "lazada": ("Lazada", "https://www.lazada.vn"),
    "tiki": ("Tiki", "https://tiki.vn"), "wikipedia": ("Wikipedia", "https://vi.wikipedia.org"),
    "netflix": ("Netflix", "https://www.netflix.com"), "spotify": ("Spotify", "https://open.spotify.com"),
    "twitter": ("X", "https://x.com"), "zalo": ("Zalo Web", "https://chat.zalo.me"),
}

# --- tiền tố tìm kiếm chuyên biệt: (tập tiền tố đã bỏ dấu, loại) ---
PREFIXES = [
    ({"youtube", "yt", "nghe", "xem youtube"}, "youtube"),
    ({"dich", "translate", "dich giup"}, "translate"),
    ({"ban do", "maps", "map", "duong di", "chi duong", "tim duong", "duong di den", "chi duong den"}, "maps"),
    ({"hinh anh", "anh", "hinh", "image", "images"}, "images"),
    ({"tin tuc", "news"}, "news"),
    ({"mua", "mua sam"}, "shop"),
    ({"wiki", "wikipedia"}, "wiki"),
    ({"tim kiem", "tim", "search", "google", "tra cuu", "tra", "find"}, "search"),
]
LANGS = {"anh": "en", "english": "en", "viet": "vi", "tieng viet": "vi", "trung": "zh-CN", "han": "ko", "nhat": "ja",
         "phap": "fr", "duc": "de", "tay ban nha": "es", "thai": "th", "nga": "ru", "y": "it", "bo dao nha": "pt"}
TLDS = {"com", "net", "org", "vn", "io", "dev", "app", "edu", "gov", "info", "co", "me", "ai", "tv", "xyz", "online",
        "store", "tech", "club", "site", "blog"}
_VI_CHARS = set("ăâđêôơưáàảãạấầẩẫậắằẳẵặéèẻẽẹếềểễệíìỉĩịóòỏõọốồổỗộớờởỡợúùủũụứừửữựýỳỷỹỵ")

_OPS = {ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul, ast.Div: operator.truediv,
        ast.FloorDiv: operator.floordiv, ast.Mod: operator.mod, ast.Pow: operator.pow,
        ast.USub: operator.neg, ast.UAdd: operator.pos}


def safe_eval(expr):
    """Tính biểu thức số học an toàn (chỉ + - * / // % ** và ngoặc)."""
    def ev(n):
        if isinstance(n, ast.Expression):
            return ev(n.body)
        if isinstance(n, ast.Constant) and isinstance(n.value, (int, float)) and not isinstance(n.value, bool):
            return n.value
        if isinstance(n, ast.BinOp) and type(n.op) in _OPS:
            a, b = ev(n.left), ev(n.right)
            if isinstance(n.op, ast.Pow) and (abs(b) > 100 or abs(a) > 1e6):
                raise ValueError("lũy thừa quá lớn")
            return _OPS[type(n.op)](a, b)
        if isinstance(n, ast.UnaryOp) and type(n.op) in _OPS:
            return _OPS[type(n.op)](ev(n.operand))
        raise ValueError("không hợp lệ")
    return ev(ast.parse(expr, mode="eval"))


def _fmt(v):
    if isinstance(v, float):
        if v == int(v) and abs(v) < 1e15:
            return str(int(v))
        return f"{v:.6g}"
    return str(v)


def _strip_prefix(text, prefix_set):
    """Nếu câu bắt đầu bằng một tiền tố trong prefix_set (so khớp không dấu) -> phần còn lại (giữ nguyên dấu)."""
    words = text.split()
    for k in (3, 2, 1):
        if len(words) >= k and norm(" ".join(words[:k])) in prefix_set:
            return " ".join(words[k:]).strip(" :,-")
    return None


def _web(url, label, say, done=None):
    return dict(kind="web", url=url, label=label, say=say, done=done)


def route(text, cfg, *, macros=None):
    t = text.strip()
    if not t:
        return None
    n = norm(t)
    low = t.lower()

    # 1) điều khiển pet
    for cand in (n, " ".join(w for w in n.split() if w not in FILLERS)):
        if cand in PET_CMDS:
            return dict(kind="pet", name=PET_CMDS[cand])

    # 1b) cho pet ăn: "cho ăn pizza", "cho ăn", "ăn kem đi"
    mm = re.match(r"^(?:cho|moi)\s+(?:pet\s+|minh\s+)?an\s*(.*?)(?:\s+(?:di|nhe|nha))?$", n) \
        or re.match(r"^an\s+(.+?)(?:\s+(?:di|nhe|nha))?$", n)
    if mm and (mm.group(1) in FOOD_KEYS or n.startswith(("cho", "moi"))):
        return dict(kind="feed", food=FOOD_KEYS.get(mm.group(1)))      # food=None: pet tự chọn món

    # 2) tính toán
    expr = re.sub(r"^\s*(tính|tinh|calc|bằng bao nhiêu)\s*", "", low)
    expr = expr.replace("×", "*").replace("÷", "/").replace("^", "**").replace(",", ".")
    expr = re.sub(r"(?<=[\d)])\s*x\s*(?=[\d(])", "*", expr)
    if re.fullmatch(r"[0-9+\-*/().%\s]+", expr) and re.search(r"\d", expr) and re.search(r"[-+*/%]", expr.strip("-+ ")):
        try:
            return dict(kind="calc", text=f"{expr.strip()} = {_fmt(safe_eval(expr.strip()))}")
        except (ValueError, ZeroDivisionError, SyntaxError, OverflowError):
            return dict(kind="say", text="Mình tính không ra phép này...")

    # 2b) nhắc việc vào giờ cụ thể ("nhắc tôi nộp báo cáo lúc 15h thứ sáu") và macro do người dùng đặt
    rem = assistant.parse_reminder(t, datetime.now())
    if rem is not None:
        return rem
    for mname in ((cfg.get("macros") or {}) if macros is None else macros):
        nn = norm(mname)
        if n in (nn, "mo " + nn, "chay " + nn, "macro " + nn, "bat dau " + nn, "mo macro " + nn):
            return dict(kind="macro", name=mname)

    # 2c) sổ chi tiêu: "ăn trưa 45k", "lương 10tr", "ngân sách ăn uống 2tr", "thu nhập tháng 12tr"
    led = ledger.parse_command(t)
    if led is not None:
        return led

    # 3) hẹn giờ / nhắc việc
    if re.search(r"\b(hen gio|nhac|bao thuc|timer|dem nguoc|dat gio)\b", n):
        m = re.search(r"(\d+(?:[.,]\d+)?)\s*(giay|sec|s|phut|min|p|gio|tieng|h)\b", n)
        if m:
            val = float(m.group(1).replace(",", "."))
            unit = m.group(2)
            secs = val * (1 if unit in ("giay", "sec", "s") else 3600 if unit in ("gio", "tieng", "h") else 60)
            vi_unit = "giây" if unit in ("giay", "sec", "s") else "giờ" if unit in ("gio", "tieng", "h") else "phút"
            what = re.search(r"nhắc\s+(?:tôi|mình|tớ|mình nhé)?\s*(.+?)\s+(?:sau|trong)\s+\d", low)
            label = what.group(1).strip() if what else f"{_fmt(val)} {vi_unit}"
            return dict(kind="timer", secs=max(1, int(secs)), label=label, nice=f"{_fmt(val)} {vi_unit}")

    # 4) ghi chú nhanh
    rest = _strip_prefix(t, {"ghi chu", "note", "nho", "luu"})
    if rest is not None:
        return dict(kind="note", text=rest) if rest else dict(kind="say", text="Bạn muốn mình ghi gì nào?")

    # 5) đường dẫn trên máy / địa chỉ web
    if re.match(r"^[a-zA-Z]:[\\/]", t):
        return _web(t, t[-24:], "Để mình mở nó ra!", "Mở xong rồi nè!")
    if " " not in t:
        m = re.fullmatch(r"(?:https?://)?(?:localhost|(?:[a-z0-9-]+\.)+([a-z]{2,}))(?::\d+)?(?:/\S*)?", t, re.I)
        if m and (t.lower().startswith("http") or (m.group(1) or "").lower() in TLDS):
            url = t if t.lower().startswith("http") else "https://" + t
            return _web(url, t[:26], "Để mình mở trang này nhé!", "Mở xong rồi nè!")

    # 6) tiền tố tìm kiếm chuyên biệt
    google = "https://www.google.com/search?q={q}"
    m = re.match(r"^(?:bật|phát|mở)\s+(nhạc\b.*)$", low)          # "bật nhạc lofi" -> tìm "nhạc lofi" trên YouTube
    if m:
        q = m.group(1).strip()
        return _web("https://www.youtube.com/results?search_query=" + quote_plus(q), f"YouTube: {q}",
                    f'Mở YouTube tìm "{q[:30]}" nhé!', "Đây là kết quả trên YouTube!")
    for prefix_set, kind in PREFIXES:
        q = _strip_prefix(t, prefix_set)
        if q is None:
            continue
        if kind == "youtube":
            if not q:
                return _web("https://www.youtube.com", "YouTube", "Mở YouTube nhé!", "YouTube đây!")
            return _web("https://www.youtube.com/results?search_query=" + quote_plus(q), f"YouTube: {q}",
                        f'Mở YouTube tìm "{q[:30]}" nhé!', "Đây là kết quả trên YouTube!")
        if kind == "translate":
            if not q:
                return _web("https://translate.google.com", "Google Dịch", "Mở Google Dịch nhé!", "Dịch đây!")
            target = None
            m = re.search(r"\s+(?:sang|qua|ra)\s+(?:tiếng\s+)?([^\s]+(?:\s+[^\s]+)?)\s*$", q, re.I)
            if m and norm(m.group(1)) in LANGS:
                target, q = LANGS[norm(m.group(1))], q[:m.start()].strip()
            else:
                m = re.search(r"\s+(?:sang|qua|ra)\s+(?:tiếng\s+)?([^\s]+)\s*$", q, re.I)
                if m and norm(m.group(1)) in LANGS:
                    target, q = LANGS[norm(m.group(1))], q[:m.start()].strip()
            if target is None:
                target = "en" if any(c in _VI_CHARS for c in q.lower()) else "vi"
            return _web(f"https://translate.google.com/?sl=auto&tl={target}&text={quote_plus(q)}&op=translate",
                        f"Dịch: {q[:20]}", f'Để mình dịch "{q[:30]}" nhé!', "Bản dịch đây!")
        if kind == "maps":
            return _web("https://www.google.com/maps/search/" + quote_plus(q) if q else "https://www.google.com/maps",
                        f"Bản đồ: {q}", "Mở bản đồ nhé!" if not q else f'Để mình tìm "{q[:30]}" trên bản đồ!',
                        "Bản đồ đây!")
        if not q:
            return dict(kind="say", text="Bạn muốn tìm gì nào?")
        if kind == "images":
            return _web(google.format(q=quote_plus(q)) + "&tbm=isch", f"Ảnh: {q}",
                        f'Để mình tìm ảnh "{q[:30]}"!', "Ảnh đây!")
        if kind == "news":
            return _web(google.format(q=quote_plus(q)) + "&tbm=nws", f"Tin: {q}",
                        f'Để mình tìm tin "{q[:30]}"!', "Tin tức đây!")
        if kind == "shop":
            return _web(google.format(q=quote_plus(q)) + "&tbm=shop", f"Mua: {q}",
                        f'Để mình tìm "{q[:30]}" để mua!', "Đây là các nơi bán!")
        if kind == "wiki":
            return _web("https://vi.wikipedia.org/wiki/Special:Search?search=" + quote_plus(q), f"Wiki: {q}",
                        f'Để mình tra Wikipedia "{q[:30]}"!', "Wikipedia đây!")
        engine = cfg.get("search_url", google)
        return _web(engine.format(q=quote_plus(q)), f"Tìm: {q}", f'Để mình tìm "{q[:30]}" nhé!',
                    "Kết quả đây! Mình tìm xong rồi!")

    # 7) thời tiết / gần đây -> tìm luôn cả câu
    if "thoi tiet" in n or "gan day" in n:
        if "gan day" in n:
            return _web("https://www.google.com/maps/search/" + quote_plus(t), f"Bản đồ: {t}",
                        "Để mình tìm trên bản đồ!", "Bản đồ đây!")
        return _web(cfg.get("search_url", google).format(q=quote_plus(t)), f"Tìm: {t}",
                    f'Để mình xem "{t[:30]}" nhé!', "Đây nè!")

    # 8) app trên máy
    if appfinder.find(t, cfg.get("shortcuts", ())):
        return dict(kind="app", query=t)

    # 9) trang web quen thuộc
    cleaned = appfinder.clean_query(t)
    if cleaned in SITES:
        label, url = SITES[cleaned]
        return _web(url, label, f"Để mình mở {label}!", "Mở xong rồi nè!")

    # 10) không biết là gì -> tìm trên web
    return _web(cfg.get("search_url", google).format(q=quote_plus(t)), f"Tìm: {t}",
                f'Không thấy app nào tên đó, để mình tìm "{t[:30]}" trên web nhé!', "Kết quả đây! Mình tìm xong rồi!")

