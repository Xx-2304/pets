"""Kiểm tra tự động cho các phần logic thuần (không cần mở cửa sổ): nhận lệnh, sổ chi tiêu, nhắc việc, nhận diện app.
Chạy:  .venv\\Scripts\\python.exe -m unittest discover -s tests -v
"""
import os
import sys
import tempfile
import unittest
from datetime import date, datetime, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import appfinder  # noqa: E402
import appreact  # noqa: E402
import assistant  # noqa: E402
import commands  # noqa: E402
import ledger  # noqa: E402
from reading_list import ReadingList, page_url  # noqa: E402


class TestAppFinder(unittest.TestCase):
    def test_norm_strips_vietnamese_marks(self):
        self.assertEqual(appfinder.norm("Trà Sữa Đậm"), "tra sua dam")

    def test_clean_query_drops_filler(self):
        self.assertEqual(appfinder.clean_query("mở giúp mình chrome nha"), "chrome")


class TestReadingList(unittest.TestCase):
    def test_youtube_timestamp_and_persistent_reminder(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "reading_list.json"
            store = ReadingList(path)
            page = store.save("youtu.be/abc?si=A&t=12", "Bài học", 100, "1:35")
            self.assertEqual(page["url"], "https://youtu.be/abc?si=A&t=95")
            self.assertEqual(store.notify_due(99), [])
            self.assertEqual(store.notify_due(100), [page])
            reloaded = ReadingList(path)
            self.assertTrue(reloaded.pages[0]["notified"])
            self.assertEqual(reloaded.notify_due(200), [])
            reloaded.remove(page["url"])
            self.assertEqual(ReadingList(path).pages, [])

    def test_reject_nonweb_links_and_invalid_timestamp(self):
        for url, timestamp in (("file:///tmp/a", ""), ("https://user:secret@example.com", ""),
                               ("https://example.com", "1:00"), ("https://youtu.be/abc", "1:s")):
            with self.subTest(url=url, timestamp=timestamp), self.assertRaises(ValueError):
                page_url(url, timestamp)


class TestCommands(unittest.TestCase):
    CFG = {"search_url": "https://www.google.com/search?q={q}", "shortcuts": [], "macros": {"buổi sáng": ["gmail"]}}

    def route(self, text):
        return commands.route(text, self.CFG)

    def test_pet_commands(self):
        self.assertEqual(self.route("nhảy múa")["name"], "do_dance")
        self.assertEqual(self.route("cân nặng")["name"], "tell_weight")
        self.assertEqual(self.route("ngụp lặn")["name"], "do_dive")
        self.assertEqual(self.route("sổ chi tiêu")["name"], "open_ledger")

    def test_feed(self):
        r = self.route("cho ăn gà rán")
        self.assertEqual((r["kind"], r["food"]), ("feed", "garan"))

    def test_calc(self):
        self.assertIn("84", self.route("tính 12*7")["text"])

    def test_timer_vs_reminder(self):
        self.assertEqual(self.route("nhắc tôi uống nước sau 30 phút")["kind"], "timer")
        self.assertEqual(self.route("nhắc tôi nộp báo cáo lúc 15h thứ sáu")["kind"], "remind")

    def test_macro(self):
        self.assertEqual(self.route("mở buổi sáng")["kind"], "macro")

    def test_expense_routing(self):
        r = self.route("ăn trưa 45k")
        self.assertEqual((r["kind"], r["amount"], r["cat"]), ("expense", 45000, "Ăn uống"))
        self.assertEqual(self.route("ngân sách tháng 8tr")["kind"], "budget")

    def test_search_is_not_expense(self):
        r = self.route("tìm giá iphone 15 triệu")
        self.assertEqual(r["kind"], "web")


class TestLedgerParsing(unittest.TestCase):
    def test_amounts(self):
        cases = {"45k": 45000, "30 nghìn": 30000, "3tr": 3_000_000, "1tr2": 1_200_000, "1,5tr": 1_500_000,
                 "120.000": 120000, "45000": 45000, "250.000đ": 250000}
        for text, want in cases.items():
            got = ledger.parse_amount(text)
            self.assertIsNotNone(got, text)
            self.assertEqual(got[0], want, text)

    def test_expense_fields(self):
        e = ledger.parse_expense("grab 35k hôm qua", datetime(2026, 11, 21, 10))
        self.assertEqual((e["amount"], e["cat"]), (35000, "Đi lại"))
        self.assertEqual(datetime.fromtimestamp(e["ts"]).date(), date(2026, 11, 20))

    def test_income(self):
        e = ledger.parse_expense("lương 10tr")
        self.assertTrue(e["income"])
        self.assertEqual(e["cat"], ledger.INCOME_CAT)

    def test_not_expense(self):
        for t in ("mua 2 cái bánh", "mở youtube", "12*7", "ghi chú mua sữa 30k"):
            self.assertIsNone(ledger.parse_command(t), t)

    def test_tra_sua_is_not_a_search(self):
        self.assertEqual(ledger.parse_command("trà sữa 45000")["cat"], "Ăn uống")

    def test_budget_and_plan(self):
        self.assertEqual(ledger.parse_command("ngân sách ăn uống 2tr")["cat"], "Ăn uống")
        self.assertEqual(ledger.parse_command("ngân sách tháng 8tr")["cat"], "total")
        self.assertEqual(ledger.parse_command("thu nhập tháng 12tr")["key"], "income")

    def test_recurring_command(self):
        r = ledger.parse_command("tiền nhà 3tr mỗi tháng ngày 5")
        self.assertEqual((r["kind"], r["amount"], r["day"], r["cat"]), ("recurring", 3_000_000, 5, "Nhà cửa"))

    def test_fmt_money(self):
        self.assertEqual(ledger.fmt_money(1250000), "1.250.000đ")


class TestLedgerStore(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.led = ledger.Ledger(Path(self.tmp.name) / "e.json")

    def tearDown(self):
        self.tmp.cleanup()

    def test_totals_and_undo(self):
        now = datetime.now()
        self.led.add(45000, "Ăn uống", "ăn trưa")
        self.led.add(10_000_000, "", "lương", income=True)
        t = self.led.totals(now.year, now.month)
        self.assertEqual((t["spent"], t["income"]), (45000, 10_000_000))
        self.assertEqual(self.led.undo_last()["note"], "lương")
        self.assertEqual(len(self.led.entries), 1)

    def test_persistence(self):
        self.led.add(1000, "Khác", "x")
        again = ledger.Ledger(self.led.path)
        self.assertEqual(len(again.entries), 1)

    def test_forecast_and_budget(self):
        now = datetime.now()
        self.led.add(300000, "Ăn uống", "a")
        self.led.set_budget("total", 6_000_000)
        fc = self.led.forecast(now.year, now.month)
        self.assertEqual(fc["remain"], 5_700_000)

    def test_503020(self):
        self.led.set_plan("income", 10_000_000)
        sg = self.led.suggest_503020()
        self.assertEqual(sg["total"], 8_000_000)
        self.assertEqual(sg["goal"], 2_000_000)

    def test_recurring_applies_once_per_month(self):
        today = date.today()
        r = self.led.add_recurring(250000, "Hoá đơn", "wifi", 1)
        self.led.plan["recurring"][0]["last"] = ""                 # giả lập: chưa ghi tháng này
        done = self.led.apply_recurring(today)
        self.assertEqual(len(done), 1 if today.day >= 1 else 0)
        self.assertEqual(len(self.led.apply_recurring(today)), 0)  # lần hai không ghi trùng
        self.assertEqual(self.led.entries[-1]["amount"], 250000)

    def test_reports(self):
        today = date.today()
        self.led.add(100000, "Ăn uống", "a")
        self.led.add(40000, "Đi lại", "b")
        short, full = ledger.make_report(self.led, "week", today)
        self.assertIn("140.000đ", short)
        self.assertIn("Ăn uống", full)
        short_m, _ = ledger.make_report(self.led, "last_month", today)
        self.assertTrue(short_m.startswith("Tháng"))


class TestAssistant(unittest.TestCase):
    NOW = datetime(2026, 11, 21, 10, 0)           # Thứ Bảy

    def test_reminder_weekday(self):
        r = assistant.parse_reminder("nhắc tôi nộp báo cáo lúc 15h thứ sáu", self.NOW)
        self.assertEqual(datetime.fromtimestamp(r["ts"]), datetime(2026, 11, 27, 15, 0))
        self.assertEqual(r["text"], "nộp báo cáo")

    def test_reminder_daypart_and_repeat(self):
        r = assistant.parse_reminder("nhắc tôi uống thuốc 8h tối mỗi ngày", self.NOW)
        self.assertEqual(datetime.fromtimestamp(r["ts"]).hour, 20)
        self.assertEqual(r["repeat"], "daily")

    def test_relative_is_left_to_timer(self):
        self.assertIsNone(assistant.parse_reminder("nhắc tôi uống nước sau 30 phút", self.NOW))

    def test_cleanup_plan_and_undo(self):
        with tempfile.TemporaryDirectory() as d:
            base = Path(d)
            for name in ("a.jpg", "b.pdf", "c.zip", "x.crdownload"):
                (base / name).write_text("x")
                old = datetime.now().timestamp() - 3600
                os.utime(base / name, (old, old))
            plan = assistant.plan_cleanup(base)
            self.assertEqual(sorted(plan), ["Nén", "Tài liệu", "Ảnh"])
            moved, errors = assistant.do_cleanup(plan, base, base / "undo.json")
            self.assertEqual((moved, errors), (3, []))
            restored, skipped = assistant.undo_cleanup(base / "undo.json")
            self.assertEqual((restored, skipped), (3, 0))
            self.assertTrue((base / "a.jpg").exists())

    def test_browser_notice_filter(self):
        self.assertEqual(assistant.browser_name("Google Chrome", "Chrome"), "Chrome")
        self.assertEqual(assistant.browser_name("Cốc Cốc", "Browser"), "Cốc Cốc")
        self.assertIsNone(assistant.browser_name("Zalo", "com.vng.zalo"))


class TestAppReact(unittest.TestCase):
    def test_identify(self):
        cases = [("facebook - google chrome", "chrome.exe", "", "facebook"), ("youtube - cốc cốc", "browser.exe", "", "youtube"),
                 ("chatgpt", "chrome.exe", "", "chatgpt"), ("claude", "chrome.exe", "", "claude"),
                 ("họp | microsoft teams", "ms-teams.exe", "", "teams"), ("lofi | soundcloud", "chrome.exe", "", "soundcloud"),
                 ("downloads", "explorer.exe", "CabinetWClass", "folder"), ("downloads", "explorer.exe", "Shell_TrayWnd", None),
                 ("claude code", "windowsterminal.exe", "", None)]
        for title, proc, cls, want in cases:
            self.assertEqual(appreact.identify(title, proc, cls), want, title)

    def test_every_app_has_lines_for_each_pet(self):
        for key, spec in appreact.REACT.items():
            for species in ("penguin", "pig", "owl", "octopus"):
                self.assertTrue(spec["lines"].get(species), f"{key}/{species}")


if __name__ == "__main__":
    unittest.main()
