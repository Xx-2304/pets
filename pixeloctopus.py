"""Vẽ bạch tuộc tím mũm mĩm bằng pixel art. Dùng chung bảng tham số / bảng động tác với pixelpenguin:
lw/rw = hai xúc tu to hai bên (giơ lên được), lf/rf = nhấc các xúc tu dưới đáy khi bước, beak = miệng.
Có kiểu mắt riêng eyes="coin" (đồng xu vàng xoay + lấp lánh, lúc bắt được xu) dùng cho động tác "greedy".
Chạy `python pixeloctopus.py` để xuất bảng xem trước ra data/sheet_octopus.png.
"""
import math
from pathlib import Path

import numpy as np

import pixelpenguin as pp
from pixelpenguin import W, H, CX, GROUND, XC, YC, ell, NOISE2, LOGICAL_H, PAD_T, PAD_B  # noqa: F401

DEFAULTS = pp.DEFAULTS
IDLE_REFERENCE = "octopus-idle-reference.png"
IDLE_HEIGHT = 41      # chiều cao ô ảnh: xúc tu ngoe nguẩy thò thêm ~2 px nên con vật đo được vẫn thấp hơn cú đúng tỉ lệ thiết kế
BODY_SCALE = 1.11
MOUTH_V = 0.628          # độ cao của miệng trên ảnh mẫu (0 = đỉnh, 1 = đáy): chỗ gắn các chi tiết ăn uống
CANVAS_SPAN = 2.3     # bề rộng khung vẽ (tính theo bề cao pet): tay giang hết cỡ khi béo nhất vẫn không chạm mép

# động tác tham lam (bắt được xu): hai mắt thành đồng xu vàng XOAY tròn (đầy -> hẹp -> mỏng như cạnh xu -> hẹp), lấp lánh,
# hai tay giơ lên xoa xoa, người nảy nhẹ
pp.ANIMS["greedy"] = [
    (dict(eyes="coin", spin=spin, beak=2, cheek=1, lw=arm, rw=arm, hy=hy), 0.11)
    for spin, arm, hy in ((0, 72, 1), (1, 66, 0), (2, 60, 1), (1, 66, 0))
]
def _crawl(run=False):
    """Bò bằng hai cụm xúc tu: 6 khung, mỗi cụm lần lượt nhấc lên rồi đặt xuống, thân nhấp nhô nhẹ, hai tay đưa qua lại."""
    lift = 2.6 if run else 2.0
    swing = 10.0 if run else 6.0
    out = []
    for k in range(6):
        a = 2.0 * math.pi * k / 6
        left, right = max(0.0, math.sin(a)), max(0.0, math.sin(a + math.pi))
        out.append((dict(lf=(0.8 * left, -lift * left), rf=(-0.8 * right, -lift * right), lw=18 + swing * math.sin(a),
                         rw=18 - swing * math.sin(a), by=0.8 * abs(math.sin(a)), hx=0.5 * math.sin(a)), 0.06 if run else 0.093))
    return out


ANIMS = pp.ANIMS | {
    # xúc tu mềm cần nhiều khung hơn để sóng gợn liền mạch: đứng yên và ngồi 4 khung (cùng tổng thời gian), bước và chạy 6 khung
    "idle": [(dict(), .35), (dict(hy=.5, lw=21, rw=21), .35), (dict(hy=1, lw=19, rw=19), .35), (dict(hy=.5, lw=21, rw=21), .35)],
    "sit": [(dict(sit=True, lw=8, rw=8), .4), (dict(sit=True, lw=8, rw=8, hy=.5), .4),
            (dict(sit=True, lw=8, rw=8, hy=1), .4), (dict(sit=True, lw=8, rw=8, hy=.5), .4)],
    "walk": _crawl(False),
    "run": _crawl(True),
    # (ngủ: dùng chung bảng "sleep" của heo và cánh cụt, nên cùng tư thế ngồi gọn, đầu cúi, thở nhẹ)
    "shortcut_hold": [
        (dict(eyes="open", beak=2, cheek=1, lw=101, rw=33, hy=1), .16),
        (dict(eyes="half", beak=0, cheek=1, lw=115, rw=40, hy=2), .16),
    ],
    "surf": [
        (dict(eyes="open", cheek=1, lw=left, rw=right, eye_lift=1.4, surf_smile=True), 0.18)
        for left, right in ((122, 122), (136, 124), (130, 130), (124, 136))
    ],
}

def _more_frames(anims, minimum=6):
    """Các động tác hoạt động của bạch tuộc có ít khung (vd. happy 2 khung): lặp dãy khung cho đủ `minimum` để xúc tu ngoe nguẩy, duỗi ra
    và vươn tới các hướng khác nhau ở mỗi lượt lặp (pha của xúc tu tính theo vị trí khung - xem rig_poses.lively_bends), không giữ một dáng."""
    import rig_poses
    for name in rig_poses.OCT_ACTIVE + ("surf",):
        frames = anims.get(name)
        if frames and name not in ("walk", "run") and len(frames) < minimum:
            anims[name] = list(frames) * -(-minimum // len(frames))
    return anims


ANIMS = _more_frames(ANIMS)

# ---- bảng màu tím (lấy theo ảnh mẫu) ----
OUT = (52, 16, 82)
O_RING = (87, 36, 126)                                   # viền tối quanh tay / xúc tu
O_EDGE, O_LO, O_MID, O_MID2, O_HI = (139, 60, 176), (171, 86, 205), (197, 114, 231), (201, 120, 234), (222, 155, 239)
O_DK = O_RING                                            # (tên cũ, dùng cho nét sầu/giận)
FACE, FACE_LO = (244, 210, 251), (229, 168, 243)
BELLY, BELLY_LO, BELLY_DOT = FACE, FACE_LO, (206, 150, 232)
SUCKER = (252, 226, 246)
SPOT = (231, 182, 235)
CHEEK = (255, 141, 177)
GOLD, GOLD_LO, GOLD_HI = (255, 206, 64), (214, 150, 24), (255, 244, 170)
COIN_RIM = (226, 160, 28)
EYE, SHINE = pp.EYE, pp.SHINE
TEAR, MOUTH = pp.TEAR, (146, 22, 21)
HOT = (255, 150, 140)

TOTAL_H = 35.5         # từ chóp xoăn trên đầu tới đáy xúc tu (khung gốc: đỉnh = hàng 0)
SUPER = 2.5            # độ "vuông" của đầu: đầu tròn rộng, vai đầy


def draw(*, body_only=False, **kw):
    """Bạch tuộc tím mập tròn theo ảnh mẫu: đầu tròn rộng, mặt tròn sáng lớn, hai tay phình ép sát thân (giơ lên được),
    hai cục xúc tu to phía trước có khe giữa. lw/rw = tay, lf/rf = nhấc xúc tu khi bước."""
    p = dict(DEFAULTS)
    p.update(kw)
    A = np.zeros((H, W, 4), np.uint8)

    def fill(mask, c):
        A[mask] = (c[0], c[1], c[2], 255)

    sq = p["sq"] if "sq" in p else p["squash"]
    sit = p["sit"]
    bottom = GROUND + p["by"]
    total = (33.0 if sit else TOTAL_H) - 2.6 * sq
    top = bottom - total                                   # hàng 0 của ảnh mẫu (đỉnh chóp xoăn)
    rx = (17.1 if sit else 16.3) + sq * 0.9 + p["fat"]
    ry = (total - 3.3) / 2                                 # đầu cao từ top+3.3 tới sát đáy
    cy = top + 3.3 + ry
    sc = rx / 16.3
    fxo, fyo = p["hx"], p["hy"] * 0.7
    fc = top + 17.4 + fyo                                  # hàng của mắt
    v = (YC - cy) / ry
    d = (np.abs(XC - CX) / rx) ** SUPER + np.abs(v) ** SUPER
    body = d <= 1.0 + 0.02 * NOISE2
    if body_only:
        return body

    def tentacle(pts, ring=True):
        """Quét một dải tròn theo đường cong pts [(x, y, bán kính)]: viền tối, nền tím, bóng dưới-phải, giác hút lấp lánh."""
        allm = np.zeros((H, W), bool)
        inner = np.zeros((H, W), bool)
        high = np.zeros((H, W), bool)
        rg = np.zeros((H, W), bool)
        for x, y, r in pts:
            allm |= ell(x, y, r, r) <= 1.0
            inner |= ell(x - 0.9, y - 0.8, r, r) <= 1.0
            if ring:
                rg |= ell(x, y, r + 1.0, r + 1.0) <= 1.0
            if r > 2.2:
                high |= ell(x - 0.9, y - 1.1, r * 0.5, r * 0.45) <= 1.0
        if ring:
            fill(rg, O_RING)
        fill(allm, O_MID)
        fill(allm & ~inner, O_LO)
        fill(allm & high & inner, O_MID2)
        for x, y, r in pts[2:len(pts) - 1:3]:             # chấm giác hút lấp lánh
            if r > 2.4:
                A[int(y - 0.6), int(x - 0.6)] = SUCKER + (255,)

    # ---------- đầu / thân: siêu elip tròn rộng ----------
    shade = d + 0.30 * v - 0.10 * ((XC - CX) / rx)
    fill(body, O_EDGE)
    fill(body & (shade < 1.08), O_LO)
    fill(body & (shade < 0.92), O_MID)
    fill(body & (shade < 0.68), O_MID2)
    fill(body & (shade < 0.44), (214, 145, 237))
    fill(body & (shade < 0.20), O_HI)
    for sx_, sy_, rx_, ry_ in ((-8.2, 8.0, 3.0, 1.6), (-3.0, 5.6, 2.4, 1.2), (6.4, 7.4, 2.0, 1.2)):
        fill((ell(CX + sx_ + fxo * 0.3, top + sy_, rx_, ry_) <= 1.0) & body & (shade < 0.8), SPOT)     # vệt sáng trên đầu
    # chóp xoăn nhỏ trên đỉnh đầu
    tx = int(CX + 1.5 + fxo * 0.3)
    for dx_, dy_, c in ((0, 0, O_MID2), (1, 0, O_MID2), (2, 0, O_MID),
                        (-1, 1, O_MID2), (0, 1, O_HI), (1, 1, O_MID2), (2, 1, O_MID), (3, 1, O_LO),
                        (-1, 2, O_MID), (0, 2, O_MID), (1, 2, O_MID), (2, 2, O_LO), (3, 2, O_LO)):
        A[int(top + 0.6 + dy_), tx + dx_] = c + (255,)
    # ---------- mặt tròn sáng ----------
    fcy = top + 21.0 + fyo
    dfc = (np.abs(XC - CX - fxo) / (10.2 * min(sc, 1.1))) ** 2.65 + (np.abs(YC - fcy) / 7.5) ** 2.35
    disc = (dfc <= 1.0) & body
    fill(disc, FACE)
    fill(disc & (dfc > 0.72) & (YC > fcy - 2.0), FACE_LO)
    fill(disc & (dfc > 0.9), O_HI)
    for dx, dy in ((0, 0), (-4, 3), (4, 3), (-6, 5), (6, 5)):
        A[round(fc + dy), round(CX + fxo + dx)] = (205, 127, 231, 255)
    if p["hot"]:
        fill(disc, HOT)

    # ---------- hai tay phình ép sát thân ----------
    def arm(side, ang):
        a = math.radians(ang * (0.2 + 0.8 * min(1.0, ang / 90.0) ** 1.5))   # buông xuôi thì ép sát thân, giơ lên thì xoè đủ góc
        ax, ay = side * math.sin(a), math.cos(a)
        nx, ny = -ay, ax
        px, py = CX + side * (rx * 0.80), top + 19.4
        Lc = 9.4 - 1.05 * p["fat"]                      # béo lên thì tay ngắn lại, không vượt khung khi giơ ngang
        pts = []
        for k in range(15):
            s = k / 14.0
            lat = 2.25 * math.sin(s * math.pi * 1.55) + 0.6 * s
            r = 3.7 + 0.95 * math.sin(s * math.pi * 0.8) + 0.3 * math.sin(s * 11)       # nhỏ ở vai, phình tròn ở đầu tay, mép lượn sóng       # mép tay lượn sóng như đám mây
            pts.append((px + ax * s * Lc + nx * lat * side, py + ay * s * Lc + ny * lat * side, r))
        tentacle(pts)

    arm(-1, p["lw"])
    arm(+1, p["rw"])

    # ---------- hai cục xúc tu to phía trước ----------
    for side in (-1, 1):
        lift = p["lf"] if side < 0 else p["rf"]
        pts = []
        for k in range(13):
            s = k / 12.0
            bend = math.sin(math.pi * s)
            reach = 3.2 + 5.4 * s + 0.6 * bend
            x = CX + side * reach * sc + lift[0] * s ** 1.5
            curl = 0.55 * math.sin(2 * math.pi * s) + 1.05 * s ** 3
            y = bottom - 4.6 + curl + lift[1] * (0.3 * bend + s ** 2)
            pts.append((x, y, 3.05 + 0.55 * bend - 0.3 * s))
        tentacle(pts)
    fill(body & (np.abs(XC - CX) < 0.9) & (YC > bottom - 9.0) & (YC < bottom - 0.4), O_RING)     # khe tối giữa hai cục

    # ---------- má hồng ----------
    cr = 3.0 if p["cheek"] else 2.5
    for s in (-1, 1):
        dx = np.abs(XC - CX - fxo - s * 9.8)
        dy = np.abs(YC - fc - 3.6)
        fill((dx <= cr) & (dy < 1.45) & (dx + dy <= cr + 0.75), CHEEK)

    # ---------- mắt hạt đen to + một điểm sáng ----------
    eyes = p["eyes"]
    if eyes == "open" and p["blink"]:
        eyes = "blink"
    ey = int(fc - 0.2 + p["pdy"] - p.get("eye_lift", 0)) + 0.5
    for s in (-1, 1):
        ex = round(CX + fxo + s * 5.9 + p["pdx"])
        e_open = eyes in ("open", "wide", "sad", "half", "angry") or (eyes == "wink" and s == -1)
        if eyes == "coin":
            _coin_eye(A, ex, ey, s, p.get("spin", 0))
        elif e_open:
            rx_e, ry_e = (2.3, 3.2) if eyes == "wide" else (2.1, 2.55)
            m = ell(ex, ey, rx_e, ry_e) <= 1.0
            fill(m, EYE)
            A[int(ey - ry_e + 1.7), int(ex + 0.7)] = SHINE + (255,)
            if eyes == "half":
                fill(m & (YC < ey - 0.2), O_MID)
            if eyes == "angry":
                tin = (XC - ex) * (-s)
                fill(m & (YC < ey - 1.6 + 0.9 * tin), O_MID)
                fill((np.abs(YC - (ey - 2.4 + 0.9 * tin)) <= 0.55) & (np.abs(XC - ex) <= 2.8), EYE)
            if eyes == "sad":
                for k in range(3):
                    A[int(ey - 4.2 + (k if s == -1 else 2 - k) * 0.7), int(ex - 1.5 + k)] = O_RING + (255,)
            if p["tear"] and s == 1:
                A[int(ey + ry_e + 0.5), int(ex)] = TEAR + (255,)
                A[int(ey + ry_e + 1.5), int(ex)] = TEAR + (255,)
        elif eyes == "blink":
            for k in range(-2, 2):
                A[int(ey + 0.5), int(ex + k)] = EYE + (255,)
        elif eyes == "sleep":
            for k, dy in zip(range(-2, 2), (0, 1, 1, 0)):
                A[int(ey + dy), int(ex + k)] = EYE + (255,)
        elif eyes in ("happy", "wink"):
            for k, dy in zip(range(-2, 2), (1, 0, 0, 1)):
                A[int(ey + dy), int(ex + k)] = EYE + (255,)
        elif eyes == "dizzy":
            for k in range(-2, 2):
                A[int(ey - 1.5 + k + 1), int(ex + k)] = EYE + (255,)
                A[int(ey + 1.5 - k - 1), int(ex + k)] = EYE + (255,)

    # ---------- miệng nhỏ xíu ----------
    bx = CX + fxo
    by_ = fc + 5.1
    bo = p["beak"]
    if p.get("surf_smile"):
        for dx, dy in ((-2, 0), (-1, 1), (0, 1), (1, 1), (2, 0)):
            A[int(by_ - 5.0 + dy), int(bx + dx)] = MOUTH + (255,)
    elif bo > 0:
        fill(ell(bx, by_ + 0.3 * bo, 1.5 + 0.45 * bo, 0.9 + 0.55 * bo) <= 1.0, MOUTH)
        if bo >= 3:
            fill(ell(bx, by_ + 0.9 * bo, 1.5, 0.8) <= 1.0, (240, 110, 130))
    else:
        for k, dy in ((-1, 0), (0, 1), (1, 0)):
            A[int(by_ + dy), int(bx + k)] = MOUTH + (255,)

    pp._outline(A, OUT)
    return A


def _coin_eye(A, ex, ey, side, spin):
    """Mắt đồng xu vàng đang xoay: spin 0 = xu đầy, 1 = xu hẹp, 2 = xu mỏng như cạnh xu; kèm tia lấp lánh."""
    rx = (3.4, 2.2, 1.0)[spin]
    ry = 3.5
    ring = ell(ex, ey, rx + 0.7, ry + 0.7) <= 1.0
    disc = ell(ex, ey, rx, ry) <= 1.0
    A[ring] = GOLD_LO + (255,)
    A[disc] = GOLD + (255,)
    if spin < 2:
        A[disc & (YC < ey - 0.8) & (XC < ex - 0.3 * rx)] = GOLD_HI + (255,)       # vệt sáng phía trên
        A[disc & (YC > ey + 1.8)] = GOLD_LO + (255,)                               # bóng đáy xu
    if spin == 0:                                                                  # viền gờ trong của đồng xu
        rim = (ell(ex, ey, rx - 0.9, ry - 0.9) <= 1.0) & (ell(ex, ey, rx - 1.9, ry - 1.9) > 1.0)
        A[rim & (YC >= ey - 0.8)] = COIN_RIM + (255,)
        A[int(ey + 0.5), int(ex)] = GOLD_HI + (255,)
    elif spin == 1:
        A[(np.abs(XC - ex) < 0.5) & (np.abs(YC - ey) < ry - 1.2)] = COIN_RIM + (255,)
    else:
        A[disc] = GOLD_HI + (255,)
        A[(np.abs(XC - ex) < 0.5) & disc] = GOLD_LO + (255,)
    sx, sy = int(ex + side * 5), int(ey - 5)                                       # tia lấp lánh ngoài mi
    if spin == 1:
        A[sy, sx] = SHINE + (255,)
    else:
        for dx, dy in ((0, 0), (1, 0), (-1, 0), (0, 1), (0, -1)):
            A[sy + dy, sx + dx] = SHINE + (255,) if (dx, dy) == (0, 0) else GOLD_HI + (255,)


def build_all(fat_extra=0.0):
    out = {}
    for name, frames in ANIMS.items():
        if name in ("curl", "tuck", "slide"):                                  # chỉ heo biết cuộn tròn
            continue
        lst = []
        for kw, dur in frames:
            kw = dict(kw, fat=kw.get("fat", 0.0) + fat_extra)
            lst.append((draw(**kw), draw(blink=True, **kw), dur))
        out[name] = lst
    return out


if __name__ == "__main__":
    from PIL import Image, ImageDraw
    root = Path(__file__).resolve().parent
    names = ["idle", "walk", "sit", "sleep", "happy", "eat", "greedy", "dance", "surprised", "sad", "spicy"]
    scale = 4
    sheet = Image.new("RGBA", (len(names) * W * scale, 2 * H * scale), (92, 132, 190, 255))
    d = ImageDraw.Draw(sheet)
    for row, fe in enumerate((0.0, 3.9)):
        an = build_all(fe)
        for c, nm in enumerate(names):
            im = Image.fromarray(an[nm][0][0], "RGBA").resize((W * scale, H * scale), Image.NEAREST)
            sheet.alpha_composite(im, (c * W * scale, row * H * scale))
            d.text((c * W * scale + 4, row * H * scale + 4), nm, fill=(255, 255, 255, 255))
    (root / "data").mkdir(exist_ok=True)
    sheet.save(root / "data" / "sheet_octopus.png")
    print("saved", sheet.size)
