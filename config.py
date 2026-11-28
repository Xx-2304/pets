"""Cấu hình chung: môi trường Qt/DPI, import, đường dẫn, cài đặt mặc định, loài, hằng số, đồ ăn, hàm tiện ích."""
import os
import sys

# Tắt tự scale DPI của Qt để toạ độ Qt trùng toạ độ pixel thật của Win32.
os.environ["QT_ENABLE_HIGHDPI_SCALING"] = "0"
os.environ["QT_AUTO_SCREEN_SCALE_FACTOR"] = "0"
import ctypes
import ctypes.wintypes
try:
    ctypes.windll.shcore.SetProcessDpiAwareness(2)
except Exception:
    pass

import json
import math
import random
import re
import socket
import subprocess
import threading
import time
import winsound
from collections import deque, namedtuple
from datetime import datetime
from pathlib import Path

import psutil
from PyQt5 import QtCore, QtGui, QtWidgets
from PyQt5.QtCore import Qt

import appfinder
import appreact
import assistant
import commands
import ledger
import ledger_ui
import friends
import pixeloctopus
import pixelowl
import pixelpenguin
import pixelpig
import winutil

APP_NAME = "Pets"
FROZEN = bool(getattr(sys, "frozen", False))                       # đã đóng gói thành .exe (PyInstaller)
ROOT = Path(sys.executable).resolve().parent if FROZEN else Path(__file__).resolve().parent
ASSETS = (Path(getattr(sys, "_MEIPASS", ROOT)) / "assets") if FROZEN else ROOT / "assets"
DATA = Path(os.environ.get("PENGUINPET_DATA") or (ROOT / "data"))   # PENGUINPET_DATA: đổi thư mục dữ liệu (dùng cho test)
DATA.mkdir(parents=True, exist_ok=True)
IPC_NAME = "PenguinPet_panel_v1"                                  # tên kênh để lần mở lại gọi bản đang chạy
TEST_MODE = bool(os.environ.get("PENGUINPET_TEST"))                # chế độ test: không đăng ký phím tắt / khay / luồng nền
SETTINGS_FILE = DATA / "settings.json"
STATE_FILE = DATA / "state.json"
SETTINGS_PIG = DATA / "settings_pig.json"
STATE_PIG = DATA / "state_pig.json"
SETTINGS_OWL = DATA / "settings_owl.json"
STATE_OWL = DATA / "state_owl.json"
SETTINGS_OCT = DATA / "settings_octopus.json"
STATE_OCT = DATA / "state_octopus.json"

BASE_H = 120  # chiều cao sprite (px) ở kích thước "Vừa", DPI 100%
Seg = namedtuple("Seg", "y x0 x1 key left")
# Tường dọc để leo: x = toạ độ mép, y0..y1 = đoạn nhìn thấy được, side = phía pet đứng (-1 bên trái, +1 bên phải),
# hwnd = cửa sổ sở hữu (None nếu là cạnh màn hình), has_top = đỉnh tường là mặt có thể bước lên
Wall = namedtuple("Wall", "x y0 y1 side key hwnd has_top")


def subtract_interval(ivs, a, b):
    out = []
    for lo, hi in ivs:
        if b <= lo or a >= hi:
            out.append((lo, hi))
        else:
            if a > lo:
                out.append((lo, a))
            if b < hi:
                out.append((b, hi))
    return out

DEFAULT_SETTINGS = {
    "size": 1.0,
    "speed": 1.0,
    "opacity": 1.0,
    "walk_on_windows": True,
    "follow_mouse": True,
    "react_apps": True,
    "alerts": True,
    "reminders": True,
    "sound": True,
    "hide_fullscreen": True,
    "chime": True,
    "react_windows": True,
    "react_mouse": True,
    "chatty": True,
    "climb": True,
    "hotkey": "ctrl+alt+p",
    "ask_hotkey": "ctrl+alt+o",
    "panel_hotkey": "ctrl+alt+m",                            # mở Bảng điều khiển
    "search_url": "https://www.google.com/search?q={q}",
    "foodie": True,
    "desktop_icons": True,
    "desktop_meetups": [],
    "shortcut_snacks": [],
    "chrome_links": True,
    "sleepy": True,
    "sleep_after": 240,
    "friend": True,
    "friend_owl": True,
    "friend_octopus": True,
    "friend_penguin": True,
    "social_gap": 0.5,                                       # khoảng nghỉ giữa các lần các bạn tự chơi với nhau (nhỏ = nhiều hơn)
    "macros": {"buổi sáng": ["gmail", "calendar"]},          # macro mở nhanh: tên -> các mục (app / trang web / địa chỉ)
    "browser_notices": True,                                 # cú báo thông báo của trình duyệt
    "notice_detail": True,                                   # đọc cả nội dung thông báo (tắt = chỉ báo "có thông báo")
    "remind_minutes": {"water": 45, "eyes": 20, "stand": 60},
    "shortcuts": [
        {"name": "YouTube", "target": "https://www.youtube.com"},
        {"name": "Google", "target": "https://www.google.com"},
        {"name": "Máy tính", "target": "calc.exe"},
    ],
}
DEFAULT_STATE = {"hunger": 80.0, "happy": 80.0, "energy": 90.0, "notes": [], "last_seen": 0, "weight": 0.0,
                 "anger": 35.0, "coins": 0}
PIG_SETTINGS = dict(DEFAULT_SETTINGS, alerts=False, reminders=False, chime=False, react_apps=False,
                    react_windows=False, sleep_after=420)
PIG_STATE = dict(DEFAULT_STATE, weight=20.0, hunger=70.0)
# đặc điểm riêng của từng loài: tốc độ, độ nhanh đói, độ dễ béo, độ nhanh đốt mỡ
SPECIES = {
    # cánh cụt: PHẪN NỘ (hay cáu, dễ nổi cơn thịnh nộ, mắt lúc nào cũng cau có, đi hơi hầm hầm)
    "penguin": dict(name="Cánh Cụt", speed=1.12, hunger=1.0, cal=1.0, burn=1.0, tire=1.0, fly=False, lazy=False,
                    temper=True, eyes="angry"),
    "pig": dict(name="Heo Ú", speed=0.88, hunger=1.35, cal=1.3, burn=0.8, tire=1.0, fly=False, lazy=False,
                temper=False, eyes=None),
    # cú: lười (đi chậm, mau mệt, hay ngủ, hay từ chối), biết bay, béo ú
    "owl": dict(name="Cú Lười", speed=0.72, hunger=0.9, cal=1.2, burn=0.7, tire=1.8, fly=True, lazy=True,
                temper=False, eyes=None),
}
OWL_SETTINGS = dict(PIG_SETTINGS, sleep_after=100)
OWL_STATE = dict(DEFAULT_STATE, weight=35.0, hunger=75.0, energy=70.0)
# bạch tuộc: THAM LAM (gom xu, giành đồ ăn), sống dưới nước nên biết ngụp lặn
SPECIES["octopus"] = dict(name="Bạch Tuộc", speed=0.95, hunger=1.25, cal=1.1, burn=1.0, tire=1.0, fly=False,
                          lazy=False, temper=False, eyes=None, swim=True, greedy=True)
OCT_SETTINGS = dict(PIG_SETTINGS, sleep_after=300)
OCT_STATE = dict(DEFAULT_STATE, weight=15.0, coins=0)


def load_json(path, default):
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        merged = json.loads(json.dumps(default))
        merged.update(data)
        return merged
    except Exception:
        return json.loads(json.dumps(default))


def save_json(path, data):
    try:
        path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    except Exception:
        pass


def clamp(v, lo, hi):
    return max(lo, min(hi, v))


def beep_async(seq):
    def run():
        for f, d in seq:
            try:
                winsound.Beep(f, d)
            except Exception:
                pass
    threading.Thread(target=run, daemon=True).start()


def _find_chrome():
    for base in (os.environ.get("ProgramFiles", ""), os.environ.get("ProgramFiles(x86)", ""),
                 os.environ.get("LOCALAPPDATA", "")):
        p = Path(base) / "Google" / "Chrome" / "Application" / "chrome.exe"
        if base and p.exists():
            return str(p)
    return None


CHROME_PATH = _find_chrome()


def open_target(target, prefer_chrome=True):
    """Mở file/thư mục/app như bình thường; riêng đường link web thì mở bằng Chrome (nếu máy có Chrome)."""
    if prefer_chrome and CHROME_PATH and str(target).lower().startswith(("http://", "https://")):
        subprocess.Popen([CHROME_PATH, str(target)])
    else:
        os.startfile(target)


SOUNDS = {
    "click": [(988, 50), (1319, 70)],
    "happy": [(784, 60), (988, 60), (1319, 90)],
    "alert": [(660, 110), (880, 110), (660, 110)],
    "eat": [(520, 45), (440, 45), (520, 45), (440, 45)],
    "yawn": [(500, 150), (400, 200)],
    "ding": [(1047, 120), (1319, 200)],
    "knock": [(220, 55), (190, 55), (220, 55)],
    "burp": [(130, 90), (95, 150)],
}
SOUNDS_PIG = {k: [(max(110, int(f * 0.72)), d + 12) for f, d in v] for k, v in SOUNDS.items()}
SOUNDS_OCT = {k: [(min(2200, int(f * 1.15)), max(25, d - 8)) for f, d in v] for k, v in SOUNDS.items()}
SOUNDS_OWL = {k: [(max(160, int(f * 0.86)), d + 35) for f, d in v] for k, v in SOUNDS.items()}



# Biểu tượng trên desktop: (từ khoá trong tên, các câu pet sẽ nói). {n} = tên biểu tượng
ICON_QUIPS = [
    (("chrome", "edge", "firefox", "brave", "cốc cốc", "opera"),
     ["{n}! Lên mạng tìm gì thế?", "{n} nè! Mình thích lướt web cùng bạn!", "Ồ, {n}! Bạn hay mở cái này lắm nhỉ?"]),
    (("zalo", "messenger", "telegram", "discord", "viber", "skype", "slack"),
     ["{n} kìa! Có ai nhắn tin cho bạn chưa?", "Ai đang chờ bạn trả lời ở {n} đó?", "{n}: tám chuyện hả?"]),
    (("steam", "epic", "game", "league", "valorant", "minecraft", "genshin", "roblox", "dota", "csgo", "gta",
      "fortnite", "battle.net"),
     ["{n}! Rủ mình chơi với!", "Chơi {n} hả? Mình cổ vũ nè!", "{n}: nhớ nghỉ ngơi giữa các ván nha!"]),
    (("word", "excel", "powerpoint", "onenote", "outlook", "pdf", "acrobat", "office"),
     ["{n}: chuyện công việc đây rồi!", "Làm việc chăm chỉ nhé!", "{n} à? Cố lên, sắp xong rồi!"]),
    (("code", "visual studio", "pycharm", "idea", "cursor", "git", "python", "node", "android studio", "sublime",
      "notepad++"),
     ["{n}: đất của dân code!", "Ít bug thôi nha!", "Mình ngồi canh bug cho bạn nè!"]),
    (("spotify", "music", "nhạc", "zing", "vlc", "media", "youtube", "netflix", "player"),
     ["{n}: bật nhạc lên nhảy thôi!", "Mình thích nghe nhạc lắm!", "{n}! Cho mình xem với!"]),
    (("recycle", "thùng rác", "trash"),
     ["Thùng rác! Đừng vứt mình vào đó nha!", "Hôm nay bạn đã dọn rác chưa?"]),
    (("this pc", "my computer", "máy tính", "computer"),
     ["{n}: nhà của mọi thứ đây!", "Trong này chắc nhiều đồ lắm nhỉ?"]),
    (("control panel", "settings", "cài đặt", "nvidia", "driver", "wiztree", "cleaner", "defender", "antivirus"),
     ["{n}: chỗ để chỉnh máy đây!", "Bạn hay chỉnh máy hả? Giỏi ghê!"]),
    (("zoom", "teams", "meet"), ["{n}: sắp họp hả? Chúc suôn sẻ!"]),
    (("claude", "chatgpt", "gpt", "gemini", "copilot"), ["{n}: bạn AI này giỏi lắm đó!", "Mình có đối thủ rồi!"]),
]
ICON_GENERIC = ["Mình đứng trên {n} nè!", "{n} trông ngon quá!", "Ê, {n} là gì thế?",
                "Mình thích chỗ này, {n} êm ghê!", "Ghé thăm {n} một chút nha!", "{n}: có gì hay không?"]

# ---- đồ ăn: hình pixel + hiệu quả ----
FOOD_PAL = {"B": (205, 150, 80), "D": (96, 58, 32), "Y": (250, 200, 70), "R": (214, 70, 60), "W": (244, 244, 248),
            "P": (255, 170, 200), "C": (226, 172, 92), "T": (240, 214, 176), "L": (244, 208, 128),
            "S": (232, 190, 112), "G": (110, 170, 70), "U": (90, 160, 230), "O": (255, 150, 95),
            "K": (40, 40, 48), "N": (150, 100, 55)}
FOOD_ART = {
    "fish": ["..UUUU..U.", ".UUUUUUUUU", "UUKUUUUUUU", ".UUUUUUUUU", "..UUUU..U."],
    "pizza": ["NNNNNNNNNN", "NYYYYYYYYN", ".NYRYYRYN.", ".NYYYYYYN.", "..NYYRYN..", "..NYYYYN..", "...NYYN...",
              "...NRYN...", "....NN...."],
    "cookie": ["..BBBB..", ".BBDBBB.", "BBBBBDBB", "BDBBBBBB", "BBBBDBBB", "BBDBBBDB", ".BBBBBB.", "..BBBB.."],
    "icecream": ["..PPP..", ".PPPPP.", "PPPPPPP", "PPPPPPP", ".CCCCC.", "..CCC..", "..CCC..", "...C..."],
    "bread": ["..LLLLLLLL..", ".LLSLLLSLLL.", "LLLLLLLLLLLL", "LSLLLLLLSLLL", ".LLLLLLLLLL.", "..LLLLLLLL.."],
    "pho": ["..G.G.....", "WWWWWWWWWW", "WSSSGSSSSW", ".WSSSSSSW.", "..WWWWWW..", "...WWWW..."],
    "boba": [".PPPPP.", ".WWWWW.", ".TTTTT.", ".TTTTT.", ".TTTTT.", ".TDDDT.", ".TDDDT.", "..TTT.."],
    "sushi": ["..OOOOOO..", ".OOOOOOOO.", "WWWWWWWWWW", "WWWWWWWWWW", ".WWWWWWWW."],
}
FOODS = {
    "fish": dict(name="Cá", hunger=30, happy=5, say=["Cá tươi quá! Măm măm!", "Yêu cá nhất trên đời!"]),
    "pizza": dict(name="Pizza", hunger=40, happy=10, say=["Pizza! Thơm quá trời!", "Phô mai kéo sợi ngon ơi là ngon!"]),
    "cookie": dict(name="Bánh quy", hunger=12, happy=8, say=["Giòn rụm! Thêm miếng nữa!", "Bánh quy! Mình thích lắm!"]),
    "icecream": dict(name="Kem", hunger=10, happy=15, say=["Kem mát lạnh! Ngon xỉu!", "Liếm liếm... ngon quá!"],
                     after="freeze"),
    "bread": dict(name="Bánh mì", hunger=28, happy=5, say=["Bánh mì giòn tan!", "Bánh mì thịt là chân ái!"]),
    "pho": dict(name="Phở", hunger=38, happy=10, say=["Phở nóng hổi! Hít hà~", "Một bát phở là cả bầu trời!"]),
    "boba": dict(name="Trà sữa", hunger=8, happy=20, say=["Trà sữa trân châu! Nhai nhai~", "Ngọt ngào quá! Mình phê rồi!"],
                 after="hyper"),
    "sushi": dict(name="Sushi", hunger=30, happy=8, say=["Sushi! Cá sống ngon ghê!", "Cuộn cuộn ngon tuyệt!"]),
}
FOOD_ART["banhtrang"] = ["..LLLLLL..", ".LLRLLGLL.", "LLLLYLLLRL", "LGLLLLLLLL", "LLLRLLGLLL", ".LLLLYLLL.", "..LLLLLL.."]
FOODS["banhtrang"] = dict(name="Bánh tráng", hunger=14, happy=14,
                          say=["Bánh tráng trộn! Chua chua cay cay!", "Giòn rụm, ăn hoài không ngán!"])
FOOD_ART["micay"] = ["..Y.Y.....", "WWWWWWWWWW", "WRYRRYRRYW", ".WRYRRYRW.", "..WWWWWW..", "...WWWW..."]
FOODS["micay"] = dict(name="Mì cay", hunger=36, happy=12, after="spicy",
                      say=["Mì cay! Thơm lừng!", "Mì cay cấp độ 7 luôn!"])
FOOD_ART["garan"] = ["..NNNN....", ".NNYNNN...", "NNNNNYN...", "NYNNNNN...", "NNNNNNN...", ".NNNNN....", "..NNN.....",
                     "...WW.....", "....WW....", ".....WW..."]
FOODS["garan"] = dict(name="Gà rán", hunger=34, happy=14,
                      say=["Gà rán giòn rụm! Thơm phức!", "Chân gà! Mình mê quá!"])
FOOD_ART["coin"] = ["..YYY..", ".YYTYY.", "YYTYYYY", "YYYYYYY", "YYYYYSY", ".YYYSY.", "..YYY.."]
FOODS["coin"] = dict(name="Đồng xu", hunger=0, happy=8, say=["Xu!"])
FOOD_CAL = {"fish": 3, "pizza": 8, "cookie": 4, "icecream": 5, "bread": 5, "pho": 5, "boba": 6, "sushi": 4,
            "banhtrang": 3, "micay": 7, "garan": 9}                       # mỗi món làm pet béo thêm bao nhiêu

# ---- béo lên: cân nặng 0..100 -> 4 mức (hysteresis để không nhảy qua lại)
FAT_EXTRA = (0.0, 1.3, 2.6, 3.9)                      # độ phình thêm của thân ở từng mức
FAT_LABELS = ("Thon gọn", "Mũm mĩm", "Tròn vo", "Béo ú")
FAT_UP, FAT_DOWN = (12, 30, 55), (9, 26, 50)


def level_for(weight, cur=0):
    lv = cur
    while lv < 3 and weight >= FAT_UP[lv]:
        lv += 1
    while lv > 0 and weight < FAT_DOWN[lv - 1]:
        lv -= 1
    return lv


# từ khoá (đã bỏ dấu) cho biết trên màn hình đang có chuyện ăn uống
FOOD_WORDS = ("pizza", "burger", "pho", "banh", "buffet", "recipe", "kfc", "lotteria", "mcdonald", "highlands",
              "starbucks", "foody", "grabfood", "shopeefood", "am thuc", "do an", "an vat", "nau an", "mon ngon",
              "cong thuc", "nha hang", "quan an", "tra sua", "thuc don", "restaurant", "sushi", "nuong",
              "bun bo", "mi cay", "ga ran")


def has_food_words(text):
    t = " " + appfinder.norm(text) + " "
    return any(" " + k + " " in t for k in FOOD_WORDS)


NAMED_KEYS = {"space": 0x20, "enter": 0x0D, "tab": 0x09, "esc": 0x1B, "home": 0x24, "end": 0x23,
              "insert": 0x2D, "delete": 0x2E, "pageup": 0x21, "pagedown": 0x22}


def parse_hotkey(spec):
    """'ctrl+alt+p' -> (modifiers, virtual-key) cho RegisterHotKey, hoặc None nếu sai cú pháp."""
    mods, vk = 0, None
    for tok in [t.strip().lower() for t in spec.split("+") if t.strip()]:
        if tok in ("ctrl", "control"):
            mods |= 0x2
        elif tok == "alt":
            mods |= 0x1
        elif tok == "shift":
            mods |= 0x4
        elif tok in ("win", "windows"):
            mods |= 0x8
        elif len(tok) == 1 and tok.isalnum():
            vk = ord(tok.upper())
        elif tok in NAMED_KEYS:
            vk = NAMED_KEYS[tok]
        elif tok.startswith("f") and tok[1:].isdigit() and 1 <= int(tok[1:]) <= 12:
            vk = 0x70 + int(tok[1:]) - 1
        else:
            return None
    return (mods, vk) if vk is not None else None



# ---- khung chat riêng cho từng pet: màu theo màu pet + huy hiệu (mặt pet vẽ pixel) ở góc ----
BUBBLE_THEME = {
    "penguin": dict(border=(52, 58, 82), fill=(228, 233, 246), text=(34, 38, 60), badge_bg=(176, 188, 214),
                    icon={"G": (92, 98, 112), "W": (250, 248, 246), "K": (28, 24, 32), "O": (255, 166, 48)}),
    "pig": dict(border=(186, 92, 128), fill=(255, 230, 238), text=(92, 40, 64), badge_bg=(255, 196, 214),
                icon={"P": (255, 178, 196), "D": (222, 120, 152), "K": (60, 30, 44), "S": (255, 214, 224), "N": (170, 70, 104)}),
    "owl": dict(border=(108, 72, 46), fill=(250, 238, 212), text=(78, 50, 30), badge_bg=(232, 206, 160),
                icon={"B": (150, 104, 68), "C": (246, 226, 188), "Y": (255, 206, 70), "K": (30, 24, 28), "O": (244, 170, 52)}),
    "octopus": dict(border=(92, 50, 140), fill=(242, 230, 254), text=(66, 34, 104), badge_bg=(214, 178, 240),
                    icon={"V": (176, 108, 214), "W": (252, 250, 255), "K": (30, 22, 40), "M": (120, 40, 70)}),
}
BADGE_ART = {
    "penguin": [".GGGGG.", "GGGGGGG", "GWKGKWG", "GWWWWWG", "GWWOWWG", ".GWWWG.", "..GGG.."],
    "pig": ["D.....D", "DPPPPPD", "PPPPPPP", "PKPPPKP", "PPSSSPP", "PPSNSPP", ".PPPPP."],
    "owl": ["B.....B", "BBBBBBB", "BYKBKYB", "BYYBYYB", "BBBOBBB", ".BCCCB.", "..BBB.."],
    "octopus": ["..VVV..", ".VVVVV.", "VWKVKWV", "VVVVVVV", "VVVMVVV", "V.V.V.V", ".V.V.V."],
}
