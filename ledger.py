"""Sổ chi tiêu của Bạch Tuộc: ghi thu / chi, ngân sách theo danh mục, kế hoạch tiết kiệm và hiểu câu tiếng Việt.
Dữ liệu nằm trong data/expenses.json (chỉ trên máy bạn)."""
import calendar
import csv
import json
import re
import time
from datetime import date, datetime, timedelta
from pathlib import Path

from appfinder import norm

CATS = ["Ăn uống", "Đi lại", "Nhà cửa", "Hoá đơn", "Mua sắm", "Giải trí", "Học tập", "Sức khỏe", "Khác"]
INCOME_CAT = "Thu nhập"
NEED_CATS = ("Ăn uống", "Đi lại", "Nhà cửa", "Hoá đơn", "Sức khỏe")          # nhu cầu thiết yếu (quy tắc 50/30/20)
WANT_CATS = ("Mua sắm", "Giải trí", "Học tập", "Khác")

# (danh mục, từ khoá đã bỏ dấu). Danh mục cụ thể được xét trước "Ăn uống" và "Mua sắm" (chung chung hơn).
CAT_KEYS = [
    ("Nhà cửa", ["tien nha", "thue nha", "nha tro", "tro", "tien dien", "tien nuoc", "dien nuoc", "gas", "phi chung cu",
                 "dich vu chung cu", "quan ly"]),
    ("Hoá đơn", ["wifi", "internet", "dien thoai", "nap tien", "4g", "data", "hoa don", "phi ngan hang", "bao hiem", "cuoc"]),
    ("Đi lại", ["grab", "be", "gojek", "taxi", "xe bus", "buyt", "xang", "do xang", "gui xe", "ve xe", "ve may bay",
                "tau", "di chuyen", "sua xe", "xe om", "ve tau", "cau duong"]),
    ("Sức khỏe", ["thuoc", "kham", "benh vien", "gym", "nha khoa", "vitamin", "massage", "xet nghiem", "suc khoe"]),
    ("Học tập", ["sach", "hoc phi", "khoa hoc", "hoc", "photo", "in an", "but", "vo", "tai lieu", "thi", "ielts", "lop"]),
    ("Giải trí", ["phim", "rap", "game", "spotify", "netflix", "youtube premium", "du lich", "karaoke", "concert", "choi",
                  "bida", "nap game", "sub", "disney"]),
    ("Ăn uống", ["an", "com", "pho", "bun", "mi", "tra sua", "ca phe", "cafe", "coffee", "nuoc", "do an", "an sang", "an trua",
                 "an toi", "an vat", "an khuya", "pizza", "burger", "ga ran", "banh", "kem", "nhau", "bia", "buffet", "quan",
                 "nha hang", "tra", "sinh to", "do uong", "tap hoa", "di cho", "thuc pham", "tra dao", "lau", "nuong"]),
    ("Mua sắm", ["mua", "ao", "quan ao", "giay", "dep", "tui", "shopee", "lazada", "tiki", "do dung", "my pham", "son",
                 "nuoc hoa", "phu kien", "dong ho", "balo", "kinh", "sale"]),
]
INCOME_KEYS = ["luong", "thuong", "nhan tien", "thu nhap", "tien thuong", "hoan tien", "ban duoc", "tien long", "cho tien",
               "duoc cho", "lai suat", "freelance"]
BLOCK_FIRST = {"tim", "search", "google", "dich", "mo", "bat", "phat", "nghe", "xem", "hoi", "tinh", "nhac", "hen",
               "nho", "luu", "note", "youtube", "map", "ban", "wiki", "tin", "anh", "hinh"}

_NOLET = r"(?![^\W\d_])"                                   # sau đơn vị không được là chữ cái
_AMT_TR = re.compile(r"(\d+(?:[.,]\d+)?)\s*(triệu|trieu|tr|m)" + _NOLET + r"\s*(\d{1,3})?")
_AMT_K = re.compile(r"(\d+(?:[.,]\d+)?)\s*(k|nghìn|nghin|ngàn|ngan)" + _NOLET)
_AMT_SEP = re.compile(r"(?<!\d)(\d{1,3}(?:[.,]\d{3})+)\s*(?:đ|d|vnd|đồng|dong)?(?![\d])")
_AMT_D = re.compile(r"(?<!\d)(\d+)\s*(?:đ|vnd|đồng|dong)" + _NOLET)
_AMT_PLAIN = re.compile(r"(?<![\d.,])(\d{4,10})(?![\d.,])")


def fmt_money(v):
    """1250000 -> '1.250.000đ'"""
    try:
        v = int(round(v))
    except (TypeError, ValueError):
        v = 0
    return f"{v:,}".replace(",", ".") + "đ"


def parse_amount(low):
    """Tìm số tiền trong câu (đã hạ chữ thường). -> (số tiền VND, (đầu, cuối), có_đơn_vị_rõ_ràng) hoặc None."""
    m = _AMT_TR.search(low)
    if m:
        v = float(m.group(1).replace(",", ".")) * 1_000_000
        rest = m.group(3)
        if rest:
            v += int(rest) * {1: 100_000, 2: 10_000, 3: 1_000}[len(rest)]
        return int(v), m.span(), True
    m = _AMT_K.search(low)
    if m:
        return int(float(m.group(1).replace(",", ".")) * 1000), m.span(), True
    m = _AMT_SEP.search(low)
    if m:
        return int(re.sub(r"[.,]", "", m.group(1))), m.span(), True
    m = _AMT_D.search(low)
    if m:
        return int(m.group(1)), m.span(), True
    m = _AMT_PLAIN.search(low)
    if m and int(m.group(1)) >= 1000:
        return int(m.group(1)), m.span(), False
    return None


def guess_category(text):
    nt = " " + norm(text) + " "
    for cat, kws in CAT_KEYS:
        for kw in kws:
            if " " + kw + " " in nt:
                return cat
    return "Khác"


def is_income(text):
    nt = " " + norm(text) + " "
    return any(" " + k + " " in nt for k in INCOME_KEYS)


_FILLER = re.compile(r"^(?:ghi|chi|tiêu|tieu|tốn|ton|mất|mat|đã|da|vừa|vua|hôm qua|hom qua|hôm kia|hom kia|hôm nay|hom nay|"
                     r"nhận|nhan|được|duoc|bị|bi)\b\s*", re.I)


def parse_expense(text, now=None):
    """'ăn trưa 45k' / 'lương 10tr' / 'grab 35k hôm qua' -> dict(kind='expense', amount, cat, note, income, ts)."""
    now = now or datetime.now()
    low = text.strip().lower()
    n = norm(low)
    words = n.split()
    if not words or words[0] in BLOCK_FIRST or n.startswith(("ghi chu", "tra cuu", "tra tu")):
        return None
    got = parse_amount(low)
    if not got:
        return None
    amount, (a, b), explicit = got
    if amount <= 0:
        return None
    income = is_income(low)
    rest = (low[:a] + " " + low[b:]).strip()
    cat = INCOME_CAT if income else guess_category(rest)
    if not (explicit or income or cat != "Khác"):
        return None
    ts = now
    if re.search(r"\b(hôm qua|hom qua)\b", low):
        ts = now - timedelta(days=1)
    elif re.search(r"\b(hôm kia|hom kia)\b", low):
        ts = now - timedelta(days=2)
    note = re.sub(r"\b(hôm qua|hom qua|hôm kia|hom kia|hôm nay|hom nay)\b", " ", rest)
    for _ in range(3):
        note = _FILLER.sub("", note.strip())
    note = re.sub(r"\s+", " ", note).strip(" ,.;:-")
    return dict(kind="expense", amount=amount, cat=cat, note=note or ("thu nhập" if income else "khoản chi"),
                income=income, ts=ts.timestamp())


def parse_command(text, now=None):
    """Nhận ra: ghi thu/chi, đặt ngân sách ('ngân sách ăn uống 2tr', 'ngân sách tháng 8tr'),
    kế hoạch ('thu nhập tháng 12tr', 'mục tiêu tiết kiệm 3tr')."""
    low = text.strip().lower()
    n = norm(low)
    if re.search(r"\b(moi thang|hang thang|dinh ky)\b", n):                      # chi định kỳ: "tiền nhà 3tr mỗi tháng ngày 5"
        low2 = re.sub(r"(chi định kỳ|định kỳ|mỗi tháng|hàng tháng)", " ", low)
        dm = re.search(r"(?:vào\s+)?(?:ngày|ngay)\s*(\d{1,2})\b", low2)
        day = int(dm.group(1)) if dm else 1
        if dm:
            low2 = low2[:dm.start()] + " " + low2[dm.end():]
        exp = parse_expense(low2, now)
        if exp and not exp["income"]:
            return dict(kind="recurring", amount=exp["amount"], cat=exp["cat"], note=exp["note"], day=max(1, min(28, day)))
        return None
    m = re.match(r"^(ngan sach|han muc|budget)\s+(.*)$", n)
    if m:
        got = parse_amount(low)
        if got:
            rest = m.group(2)
            cat = guess_category(rest)
            if "thang" in rest.split() or "tong" in rest.split() or cat == "Khác":
                cat = "total"
            return dict(kind="budget", cat=cat, amount=got[0])
        return None
    if n.startswith(("thu nhap thang", "luong thang", "thu nhap du kien")):
        got = parse_amount(low)
        if got:
            return dict(kind="plan", key="income", amount=got[0])
        return None
    if n.startswith(("muc tieu tiet kiem", "tiet kiem thang", "dat muc tieu tiet kiem")):
        got = parse_amount(low)
        if got:
            return dict(kind="plan", key="goal", amount=got[0])
        return None
    return parse_expense(text, now)


class Ledger:
    def __init__(self, path):
        self.path = Path(path)
        self.data = self._load()

    @staticmethod
    def _blank():
        return dict(entries=[], plan=dict(income=0, total_budget=0, goal=0, cats={}, recurring=[]), rewarded="", reports={})

    def _load(self):
        try:
            d = json.loads(self.path.read_text(encoding="utf-8"))
            base = self._blank()
            base["entries"] = [e for e in d.get("entries", []) if isinstance(e, dict) and "amount" in e]
            base["plan"].update(d.get("plan", {}))
            base["plan"].setdefault("cats", {})
            base["rewarded"] = d.get("rewarded", "")
            base["reports"] = d.get("reports", {})
            base["plan"].setdefault("recurring", [])
            return base
        except Exception:
            return self._blank()

    def save(self):
        try:
            self.path.write_text(json.dumps(self.data, ensure_ascii=False, indent=1), encoding="utf-8")
        except Exception:
            pass

    # ---- giao dịch
    @property
    def entries(self):
        return self.data["entries"]

    @property
    def plan(self):
        return self.data["plan"]

    def add(self, amount, cat, note="", income=False, ts=None):
        eid = int(time.time() * 1000)
        if self.entries:                                           # id phải tăng dần, kể cả khi ghi hai khoản trong cùng một mili giây
            eid = max(eid, max(x["id"] for x in self.entries) + 1)
        e = dict(id=eid, ts=float(ts or time.time()), amount=int(amount),
                 cat=INCOME_CAT if income else cat, note=note, income=bool(income))
        self.entries.append(e)
        self.save()
        return e

    def undo_last(self):
        if not self.entries:
            return None
        e = max(self.entries, key=lambda x: x["id"])
        self.entries.remove(e)
        self.save()
        return e

    def remove(self, eid):
        before = len(self.entries)
        self.data["entries"] = [e for e in self.entries if e["id"] != eid]
        if len(self.entries) != before:
            self.save()

    def month_entries(self, year, month):
        out = []
        for e in self.entries:
            d = datetime.fromtimestamp(e["ts"])
            if d.year == year and d.month == month:
                out.append(e)
        return sorted(out, key=lambda x: x["ts"], reverse=True)

    def totals(self, year, month):
        spent, income, by = 0, 0, {}
        for e in self.month_entries(year, month):
            if e.get("income"):
                income += e["amount"]
            else:
                spent += e["amount"]
                by[e["cat"]] = by.get(e["cat"], 0) + e["amount"]
        return dict(spent=spent, income=income, by_cat=by)

    def day_spent(self, d):
        s = 0
        for e in self.entries:
            if not e.get("income") and datetime.fromtimestamp(e["ts"]).date() == d:
                s += e["amount"]
        return s

    # ---- kế hoạch
    def set_budget(self, cat, amount):
        if cat == "total":
            self.plan["total_budget"] = int(amount)
        else:
            self.plan["cats"][cat] = int(amount)
        self.save()

    def set_plan(self, key, amount):
        self.plan[key] = int(amount)
        self.save()

    def forecast(self, year, month, today=None):
        """Dự báo cuối tháng + số tiền còn được tiêu mỗi ngày."""
        today = today or date.today()
        days_total = calendar.monthrange(year, month)[1]
        if (today.year, today.month) == (year, month):
            elapsed = max(1, today.day)
            left_days = max(0, days_total - today.day)
        elif (today.year, today.month) > (year, month):
            elapsed, left_days = days_total, 0
        else:
            elapsed, left_days = 1, days_total
        t = self.totals(year, month)
        projected = int(t["spent"] / elapsed * days_total) if elapsed else 0
        budget = self.plan.get("total_budget", 0)
        remain = budget - t["spent"] if budget else None
        per_day = int(remain / left_days) if (remain is not None and left_days > 0 and remain > 0) else 0
        return dict(spent=t["spent"], income=t["income"], projected=projected, budget=budget, remain=remain,
                    per_day=per_day, days_total=days_total, elapsed=elapsed, left_days=left_days)

    def suggest_503020(self):
        """Gợi ý phân bổ ngân sách từ thu nhập: 50% nhu cầu, 30% mong muốn, 20% tiết kiệm."""
        inc = self.plan.get("income", 0)
        if inc <= 0:
            return None
        needs, wants, goal = inc * 0.5, inc * 0.3, inc * 0.2
        cats = {"Ăn uống": needs * 0.45, "Nhà cửa": needs * 0.25, "Đi lại": needs * 0.12, "Hoá đơn": needs * 0.10,
                "Sức khỏe": needs * 0.08, "Mua sắm": wants * 0.4, "Giải trí": wants * 0.35, "Học tập": wants * 0.15,
                "Khác": wants * 0.10}
        return dict(total=int(needs + wants), goal=int(goal), cats={k: int(v // 1000 * 1000) for k, v in cats.items()})

    def export_csv(self, path):
        with open(path, "w", newline="", encoding="utf-8-sig") as f:
            w = csv.writer(f)
            w.writerow(["Ngày", "Loại", "Danh mục", "Ghi chú", "Số tiền (VND)"])
            for e in sorted(self.entries, key=lambda x: x["ts"]):
                w.writerow([datetime.fromtimestamp(e["ts"]).strftime("%Y-%m-%d %H:%M"), "Thu" if e.get("income") else "Chi",
                            e["cat"], e.get("note", ""), e["amount"]])

    # ---- chi định kỳ (tiền nhà, wifi... mỗi tháng một lần)
    @property
    def recurring(self):
        return self.plan.setdefault("recurring", [])

    def add_recurring(self, amount, cat, note, day):
        today = date.today()
        day = max(1, min(28, int(day)))
        last = f"{today.year}-{today.month:02d}" if day < today.day else ""      # ngày đã qua trong tháng: coi như đã ghi tay
        item = dict(id=int(time.time() * 1000), amount=int(amount), cat=cat, note=note, day=day, last=last)
        self.recurring.append(item)
        self.save()
        return item

    def remove_recurring(self, rid):
        self.plan["recurring"] = [r for r in self.recurring if r["id"] != rid]
        self.save()

    def apply_recurring(self, today=None):
        """Ghi các khoản chi định kỳ đã tới ngày (mỗi tháng một lần). -> danh sách khoản vừa ghi."""
        today = today or date.today()
        key = f"{today.year}-{today.month:02d}"
        created = []
        for r in self.recurring:
            if r.get("last") != key and today.day >= r["day"]:
                ts = datetime(today.year, today.month, r["day"], 8).timestamp()
                self.entries.append(dict(id=int(time.time() * 1000) + len(created), ts=ts, amount=r["amount"], cat=r["cat"],
                                         note=r["note"] + " (định kỳ)", income=False, recurring=r["id"]))
                r["last"] = key
                created.append(r)
        if created:
            self.save()
        return created

    # ---- báo cáo
    def period_report(self, d0, d1, label):
        ents = [e for e in self.entries if d0 <= datetime.fromtimestamp(e["ts"]).date() <= d1]
        spent = sum(e["amount"] for e in ents if not e.get("income"))
        income = sum(e["amount"] for e in ents if e.get("income"))
        by = {}
        for e in ents:
            if not e.get("income"):
                by[e["cat"]] = by.get(e["cat"], 0) + e["amount"]
        spends = [e for e in ents if not e.get("income")]
        biggest = max(spends, key=lambda x: x["amount"]) if spends else None
        days = (d1 - d0).days + 1
        p0, p1 = d0 - timedelta(days=days), d0 - timedelta(days=1)
        prev = sum(e["amount"] for e in self.entries
                   if not e.get("income") and p0 <= datetime.fromtimestamp(e["ts"]).date() <= p1)
        change = None if prev <= 0 else int(round(100 * (spent - prev) / prev))
        return dict(label=label, d0=d0, d1=d1, spent=spent, income=income, by_cat=by, biggest=biggest, days=days,
                    avg=int(spent / days) if days else 0, prev=prev, change=change, count=len(ents))


def format_report(rep, plan=None, monthly=False):
    """-> (câu ngắn cho bong bóng, bản đầy đủ nhiều dòng)."""
    fm = fmt_money
    lines = [f"{rep['label']} ({rep['d0']:%d/%m} – {rep['d1']:%d/%m})", "",
             f"Tổng chi: {fm(rep['spent'])}    Thu: {fm(rep['income'])}    Chênh lệch: {fm(rep['income'] - rep['spent'])}",
             f"Trung bình mỗi ngày: {fm(rep['avg'])}"]
    if rep["change"] is not None:
        arrow = "tăng" if rep["change"] > 0 else "giảm" if rep["change"] < 0 else "không đổi"
        lines.append(f"So với kỳ trước ({fm(rep['prev'])}): {arrow} {abs(rep['change'])}%")
    top = sorted(rep["by_cat"].items(), key=lambda x: -x[1])
    if top:
        lines += ["", "Theo danh mục:"]
        for c, v in top[:6]:
            pct = int(100 * v / rep["spent"]) if rep["spent"] else 0
            lines.append(f"  • {c}: {fm(v)} ({pct}%)")
    if rep["biggest"]:
        b = rep["biggest"]
        lines += ["", f"Khoản chi lớn nhất: {b.get('note') or b['cat']} — {fm(b['amount'])} "
                      f"({datetime.fromtimestamp(b['ts']):%d/%m})"]
    if monthly and plan:
        tb = plan.get("total_budget", 0)
        if tb > 0:
            diff = tb - rep["spent"]
            lines += ["", f"Ngân sách tháng {fm(tb)}: " + (f"còn dư {fm(diff)} 👍" if diff >= 0 else f"vượt {fm(-diff)}!")]
        over = [c for c, lim in plan.get("cats", {}).items() if lim > 0 and rep["by_cat"].get(c, 0) > lim]
        if over:
            lines.append("Danh mục vượt hạn mức: " + ", ".join(over))
        if rep["income"] > 0 and plan.get("goal", 0) > 0:
            saved = rep["income"] - rep["spent"]
            lines.append(f"Tiết kiệm {fm(saved)} / mục tiêu {fm(plan['goal'])}")
    short = f"{rep['label']}: chi {fm(rep['spent'])}"
    if rep["change"] is not None:
        short += f" ({'+' if rep['change'] > 0 else ''}{rep['change']}% so với kỳ trước)"
    if top:
        short += f". Nhiều nhất: {top[0][0]} ({fm(top[0][1])})"
    return short + ".", "\n".join(lines)


def make_report(store, kind, today=None):
    """kind: week | last_week | month | last_month -> (câu ngắn, bản đầy đủ)."""
    today = today or date.today()
    if kind in ("week", "last_week"):
        mon = today - timedelta(days=today.weekday())
        if kind == "last_week":
            mon -= timedelta(days=7)
        rep = store.period_report(mon, mon + timedelta(days=6), "Tuần này" if kind == "week" else "Tuần trước")
        return format_report(rep)
    y, m = today.year, today.month
    if kind == "last_month":
        y, m = (y - 1, 12) if m == 1 else (y, m - 1)
    d0 = date(y, m, 1)
    d1 = date(y, m, calendar.monthrange(y, m)[1])
    return format_report(store.period_report(d0, d1, f"Tháng {m}/{y}"), store.plan, monthly=True)
