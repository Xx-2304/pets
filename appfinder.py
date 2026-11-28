"""Tìm ứng dụng theo tên người dùng gõ: desktop, Start Menu, lối tắt riêng, thư mục hệ thống thông dụng."""
import os
import re
import time
import unicodedata
from pathlib import Path

# từ "thừa" trong câu nhờ, ví dụ "mở giúp mình chrome nha"
STOP = {"mo", "open", "chay", "bat", "run", "start", "launch", "giup", "dum", "ho", "cho", "minh", "toi", "to",
        "nha", "di", "nhe", "app", "ung", "dung", "phan", "mem", "chuong", "trinh", "len", "the"}

# (các cách gọi, tên hiển thị, đích mở)
SPECIAL = [
    (("this pc", "may tinh", "computer", "my computer", "pc"), "This PC", "shell:MyComputerFolder"),
    (("recycle bin", "thung rac"), "Recycle Bin", "shell:RecycleBinFolder"),
    (("control panel", "bang dieu khien"), "Control Panel", "control.exe"),
    (("downloads", "download", "tai xuong"), "Downloads", "shell:Downloads"),
    (("documents", "tai lieu"), "Documents", "shell:Personal"),
    (("desktop", "man hinh nen"), "Desktop", "shell:Desktop"),
]

_cache = {"t": 0.0, "items": []}


def norm(s):
    """Bỏ dấu tiếng Việt, hạ chữ thường, chỉ giữ chữ-số-khoảng trắng."""
    s = s.replace("đ", "d").replace("Đ", "D")
    s = unicodedata.normalize("NFD", s)
    s = "".join(c for c in s if unicodedata.category(c) != "Mn")
    return re.sub(r"[^a-z0-9 ]+", " ", s.lower()).strip()


def clean_query(query):
    toks = [t for t in norm(query).split() if t not in STOP]
    return " ".join(toks)


def _scan(base, recursive, src, out):
    try:
        if not base.exists():
            return
        if recursive:
            for root, _dirs, files in os.walk(base):
                for f in files:
                    p = Path(root) / f
                    if p.suffix.lower() in (".lnk", ".url", ".appref-ms"):
                        out.append(dict(name=p.stem, path=str(p), src=src))
        else:
            for p in base.iterdir():
                if p.name.lower() == "desktop.ini":
                    continue
                out.append(dict(name=p.stem if p.is_file() else p.name, path=str(p), src=src))
    except OSError:
        pass


def _items():
    now = time.time()
    if now - _cache["t"] < 60 and _cache["items"]:
        return _cache["items"]
    home = Path(os.path.expanduser("~"))
    out = []
    for d in (home / "Desktop", Path(os.environ.get("PUBLIC", r"C:\Users\Public")) / "Desktop",
              home / "OneDrive" / "Desktop"):
        _scan(d, False, 1, out)
    for d in (Path(os.environ.get("APPDATA", "")) / "Microsoft/Windows/Start Menu/Programs",
              Path(os.environ.get("PROGRAMDATA", "")) / "Microsoft/Windows/Start Menu/Programs"):
        _scan(d, True, 2, out)
    _cache.update(t=now, items=out)
    return out


def search(query, shortcuts=(), limit=5):
    """Các kết quả theo thứ tự so khớp của lệnh mở ứng dụng."""
    q = clean_query(query)
    if not q:
        return []
    ranked = []
    for names, title, target in SPECIAL:
        if q in names:
            ranked.append(((110, 0, 0), dict(name=title, path=target)))
    cands = _items() + [dict(name=s["name"], path=s["target"], src=0) for s in shortcuts]
    toks = q.split()
    for c in cands:
        n = norm(c["name"])
        if not n:
            continue
        words = n.split()
        if n == q:
            score = 100
        elif n.startswith(q) and (len(q) >= 3 or len(q) == len(n)):
            score = 80
        elif len(q) >= 3 and any(w.startswith(q) for w in words):      # khớp đầu một từ trong tên (không khớp giữa từ)
            score = 60
        elif all(len(t) >= 3 for t in toks) and all(any(w.startswith(t) for w in words) for t in toks):
            score = 40
        else:
            continue
        key = (score, -c["src"], -len(n))        # điểm cao > nguồn gần (desktop, lối tắt) > tên ngắn
        ranked.append((key, c))
    paths = set()
    results = []
    for _, c in sorted(ranked, key=lambda row: row[0], reverse=True):
        if c["path"] not in paths:
            paths.add(c["path"])
            results.append(dict(name=c["name"], path=c["path"]))
            if len(results) >= limit:
                break
    return results


def find(query, shortcuts=()):
    matches = search(query, shortcuts, limit=1)
    return matches[0] if matches else None
