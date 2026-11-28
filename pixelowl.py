"""Vẽ cú mèo béo ú bằng pixel art. Dùng chung bảng tham số / bảng động tác với pixelpenguin
(lw/rw = hai cánh, beak = miệng) nên mọi động tác đều có; thêm động tác "fly" (bay) có hai cánh vỗ.
Chạy `python pixelowl.py` để xuất bảng xem trước ra data/sheet_owl.png.
"""
import math
from pathlib import Path

import numpy as np

import pixelpenguin as pp
from pixelpenguin import W, H, CX, GROUND, XX, YY, XC, YC, ell, NOISE, NOISE2, LOGICAL_H, PAD_T, PAD_B  # noqa: F401

DEFAULTS = pp.DEFAULTS
IDLE_REFERENCE = "owl-idle-reference.png"
IDLE_HEIGHT = 42
BODY_SCALE = 1.035       # hệ số thân riêng của loài (1.0 = chuẩn chung 32n x 38n); cú theo ảnh mẫu đã cùng cỡ
MOUTH_V = 0.47         # độ cao của mỏ trên ảnh mẫu (0 = đỉnh, 1 = đáy): chỗ gắn các chi tiết ăn uống
CANVAS_SPAN = 2.6      # bề rộng khung vẽ (tính theo bề cao pet): cánh giương hết cỡ (giai đoạn giơ cao) khi bay vẫn không chạm mép

# động tác bay: hai cánh vỗ theo các giai đoạn trong ảnh tham khảo (giá trị cánh -> giai đoạn xem rig_poses.OWL_STAGES): giơ cao (17) -> giơ chéo (14)
# -> xoè rộng (11) -> xoè ngang (16) -> xoè chéo xuống (12) rồi ngược lại; chân giữ nguyên như dáng đứng (dùng chung bảng với chim/heo, nhưng chỉ cú dùng)
pp.ANIMS.setdefault("fly", [
    (dict(lw=152, rw=152, by=-2), .055),
    (dict(lw=138, rw=138, by=-2), .055),
    (dict(lw=120, rw=120, by=-1), .055),
    (dict(lw=100, rw=100, by=0), .055),
    (dict(lw=78, rw=78, by=0), .055),
    (dict(lw=100, rw=100, by=0), .055),
    (dict(lw=120, rw=120, by=-1), .055),
    (dict(lw=138, rw=138, by=-2), .055),
])
ANIMS = pp.ANIMS | {
    # bay gắp bạn: vỗ cánh như bay nhưng hai chân duỗi xuống, móng xoè ra để gắp (khác "fly" là chân đứng yên)
    "fly_carry": [(dict(kw, lf=(0, 1.0), rf=(0, 1.0)), dur) for kw, dur in pp.ANIMS["fly"]],
    # (ngủ: dùng chung bảng "sleep" của heo và cánh cụt, nên cùng tư thế ngồi gọn, đầu cúi, thở nhẹ)
    # ngủ gật khi ngồi (cú lười): mắt lim dim, đầu gục dần rồi giật mình ngẩng lên, cánh xoè ra một nhịp
    "nod": [
        (dict(eyes="half", hy=0.5, lw=20, rw=20), .8),
        (dict(eyes="sleep", hy=1.8, lw=18, rw=18), .8),
        (dict(eyes="sleep", hy=3.2, lw=16, rw=16, squash=.2), .9),
        (dict(eyes="sleep", hy=3.9, lw=16, rw=16, squash=.3), .8),
        (dict(eyes="wide", hy=-1.5, beak=1, lw=58, rw=58, squash=-.9), .22),
        (dict(eyes="half", hy=0, lw=24, rw=24), .6),
    ],
    # cất cánh: đứng yên -> khép nhẹ -> hạ chếch -> xoè chéo -> xoè ngang -> xoè rộng -> giơ chéo -> giơ cao (đúng các giai đoạn trong ảnh tham khảo,
    # kèm mây bụi, lông vũ, sao, lá - xem Pet._burst_fx)
    "takeoff": [
        (dict(eyes="open", lw=24, rw=24, squash=.2), .07),
        (dict(eyes="open", lw=40, rw=40, squash=.4), .07),
        (dict(eyes="open", lw=58, rw=58, squash=.4), .07),
        (dict(eyes="open", lw=78, rw=78, squash=.1), .07),
        (dict(eyes="open", lw=100, rw=100, by=-1, squash=-.3), .07),
        (dict(eyes="open", lw=120, rw=120, by=-1, squash=-.4), .07),
        (dict(eyes="open", lw=138, rw=138, by=-2, squash=-.5), .07),
        (dict(eyes="open", lw=152, rw=152, by=-2, squash=-.5), .07),
    ],
    # hạ cánh: giơ cao -> thu dần qua các giai đoạn -> khép lại, ngồi xuống
    "landing": [
        (dict(eyes="open", lw=152, rw=152, by=-2), .065),
        (dict(eyes="open", lw=138, rw=138, by=-2), .065),
        (dict(eyes="open", lw=120, rw=120, by=-1), .065),
        (dict(eyes="open", lw=100, rw=100, by=-1), .065),
        (dict(eyes="open", lw=78, rw=78, by=0), .065),
        (dict(eyes="open", lw=58, rw=58, squash=.5), .065),
        (dict(eyes="open", lw=40, rw=40, squash=.5), .065),
        (dict(eyes="open", lw=24, rw=24, squash=.3), .065),
    ],
    # dang cánh (menu): xoè ra qua các giai đoạn, giữ, khép lại
    "spread": [
        (dict(eyes="open", lw=24, rw=24), .12),
        (dict(eyes="open", lw=40, rw=40, squash=.3), .08),
        (dict(eyes="open", lw=62, rw=62, squash=.2), .08),
        (dict(eyes="open", lw=100, rw=100, by=-1), .10),
        (dict(eyes="open", lw=138, rw=138, by=-2), .12),
        (dict(eyes="happy", lw=152, rw=152, by=-2), .30),
        (dict(eyes="happy", lw=152, rw=152, by=-2, beak=1), .30),
        (dict(eyes="open", lw=138, rw=138, by=-2), .12),
        (dict(eyes="open", lw=100, rw=100, by=-1), .10),
        (dict(eyes="open", lw=62, rw=62), .08),
        (dict(eyes="open", lw=40, rw=40), .08),
        (dict(eyes="open", lw=24, rw=24), .12),
    ],    "shortcut_wipe": [
        (dict(eyes="half", hx=1, hy=1, lw=24, rw=76), .19),
        (dict(eyes="happy", hx=-1, hy=1, lw=24, rw=99), .22),
        (dict(eyes="happy", hx=0, lw=24, rw=62), .23),
    ],
}

# ---- bảng màu cú nâu ----
OUT = (48, 29, 16)
B_HI, B_MID, B_LO, B_DK = (215, 157, 111), (194, 133, 83), (163, 101, 62), (120, 70, 43)
CREAM, CREAM_LO, SPECK = (255, 231, 199), (245, 200, 152), (211, 153, 105)
DISC, DISC_RIM = (255, 231, 199), (246, 207, 166)
AMBER, AMBER_LO = (255, 196, 49), (255, 157, 18)
IRIS = (255, 204, 58)
BEAK, BEAK_LO = (255, 165, 25), (232, 128, 15)
TALON, TALON_LO = (255, 191, 41), (238, 139, 14)
CHEEK = (238, 152, 122)
HOT = (252, 168, 146)
EYE, SHINE = pp.EYE, pp.SHINE
TEAR, MOUTH = pp.TEAR, pp.MOUTH


def draw(*, body_only=False, **kw):
    p = dict(DEFAULTS)
    p.update(kw)
    A = np.zeros((H, W, 4), np.uint8)

    def fill(mask, c):
        A[mask] = (c[0], c[1], c[2], 255)

    sq = p["squash"]
    sit = p["sit"]
    ry = (16.4 if sit else 18.7) - sq * 1.3
    rx0 = (16.2 if sit else 15.0) + sq * 0.9 + p["fat"]      # thân dưới gọn hơn đầu: dáng chibi đầu tròn thân bé
    bottom = GROUND + p["by"]
    cy = bottom - ry
    top = cy - ry
    v = (YC - cy) / ry
    rowrx = rx0 * (1 + 0.05 * v)
    fxo, fyo = p["hx"], p["hy"] * 0.7

    # ---------- chỏm lông tai (vẽ trước, đầu đè lên gốc) ----------
    t = math.radians(12)
    for side in (-1, 1):
        ecx = CX + side * 10.5 + fxo * 0.5
        ecy = top + 3.4 + fyo * 0.4
        dxe, dye = XC - ecx, YC - ecy
        ax, ay = side * math.sin(t), -math.cos(t)
        nx, ny = math.cos(t), side * math.sin(t)
        uu = dxe * ax + dye * ay
        vv = dxe * nx + dye * ny
        half = 3.7 * (1 - (uu + 3.8) / 10.8)
        ear = (uu >= -3.8) & (uu <= 7.0) & (np.abs(vv) <= np.maximum(half, 0))
        fill(ear, B_LO)
        fill(ear & (vv * side > 0.6), B_DK)
        fill(ear & (vv * side < -0.4) & (uu > -1.0), B_MID)

    # ---------- thân + đầu ----------
    d = ((XC - CX) / rowrx) ** 2 + v ** 2
    h_rx, h_ry = 15.35, 12.7                          # vòm đầu tròn và đầy như cánh cụt/heo (trước 14.8 x 11.3 hơi dẹt, đỉnh phẳng)
    h_cy = top - 0.9 + h_ry                          # giữ nguyên đỉnh đầu
    dh = (np.abs(XC - CX) / h_rx) ** 2.35 + (np.abs(YC - h_cy) / h_ry) ** 2.35
    vh = (YC - h_cy) / h_ry
    body = (d <= 1.0 + 0.035 * NOISE) | (dh <= 1.0 + 0.035 * NOISE)
    if body_only:
        return body
    shade = np.minimum(d + 0.30 * v - 0.10 * ((XC - CX) / rowrx),
                       dh + 0.30 * vh - 0.10 * ((XC - CX) / h_rx))
    fill(body & (shade >= 1.1), B_DK)
    fill(body & (shade < 1.1), B_LO)
    fill(body & (shade < 0.8), B_MID)
    fill(body & (shade < 0.38), B_HI)
    fill(body & (NOISE2 > 0.84) & (shade < 1.0), B_HI)
    fill(body & (NOISE2 < -0.84) & (shade < 0.9), B_LO)

    # ---------- bụng kem có đốm lông ----------
    b_ry = (10.5 if sit else 12.3) - sq * 1.0
    b_cy = bottom - 1.0 - b_ry
    v2 = (YC - b_cy) / b_ry
    b_rx = rowrx - 2.0
    d2 = ((XC - CX) / b_rx) ** 2 + v2 ** 2
    belly = (d2 <= 1.0 + 0.02 * NOISE2) & body
    fill(belly, CREAM)
    belly_shade = d2 + 0.35 * v2
    fill(belly & (belly_shade > 0.75), (250, 216, 178))
    fill(belly & (belly_shade > 1.0), CREAM_LO)
    Y0 = YY - PAD_T                                  # toạ độ hàng theo khung logic cũ -> chấm lông không bị lệch pha khi đệm thêm hàng
    speck = (((XX + 2 * ((Y0 // 3) % 2)) % 4) == 0) & ((Y0 % 3) == 1)
    fill(belly & speck & (v2 > -0.6), SPECK)

    fc = top + 13.4 + fyo                       # hàng của mắt

    # ---------- mặt hình trái tim (hai đĩa lông) ----------
    l1 = ell(CX + fxo - 5.1, fc + 0.8, 6.9, 6.4)
    l2 = ell(CX + fxo + 5.1, fc + 0.8, 6.9, 6.4)
    bridge = (np.abs(XC - CX - fxo) <= 6.0) & (YC >= fc - 1.0) & (YC <= fc + 6.5)
    disc = ((l1 <= 1.0) | (l2 <= 1.0) | bridge) & body
    fill(disc, DISC)
    fill(disc & (np.minimum(l1, l2) > 0.74) & (np.abs(XC - CX - fxo) > 6.2), DISC_RIM)
    if p["hot"]:
        fill(disc & (np.minimum(l1, l2) <= 0.74), HOT)

    # ---------- cánh: mái chèo tròn đầy có vằn lông (theo ảnh mẫu) ----------
    def wing(side, ang):
        a = math.radians(ang * (0.6 + 0.4 * min(1.0, ang / 90.0)))       # buông xuôi thì ép sát thân, giơ lên thì xoè đủ góc
        px, py = CX + side * rx0 * 0.89, top + 17.8
        ax, ay = side * math.sin(a), math.cos(a)
        nx, ny = -ay, ax
        L, R = 12.9, 5.35
        u = (XC - px) * ax + (YC - py) * ay + 0.8          # u: dọc cánh từ vai xuống mút, vv: ngang cánh
        vv = (XC - px) * nx + (YC - py) * ny

        def wmask(g):                                       # siêu elip: cánh tròn đầy, đầu hơi vuông
            return (np.abs((u - L / 2) / (L / 2 + g)) ** 2.7 + np.abs(vv / (R + g)) ** 2.7) <= 1.0

        ring = wmask(1.0)
        m = wmask(0.0)
        fill(ring, B_DK)
        fill(m, B_LO)
        fill(m & (u < 0.62 * L) & (vv * side > -2.2), B_MID)                             # lông phủ sáng phía vai
        fill(m & (u < 0.34 * L) & (vv * side > -0.6), B_HI)
        fill(m & (np.abs(u - 0.46 * L) < 0.55) & (u >= 0), B_DK)                          # hàng lông phủ xếp vảy
        fill(m & (u > 0.5 * L) & (np.abs(np.abs(vv) - 0.45 * R) < 0.5), B_DK)             # hai vệt lông bay
        fill(m & (u > 0.5 * L) & (np.abs(vv) < 0.45), B_DK)
        fill(m & (u > L - 1.6), B_DK)                                                    # mút cánh sẫm

    wing(-1, p["lw"])
    wing(+1, p["rw"])

    # ---------- má ----------
    if p["cheek"]:
        for s in (-1, 1):
            fill(ell(CX + fxo + s * 10.6, fc + 3.4, 2.3, 1.5) <= 1.0, CHEEK)

    # ---------- mắt to tròn ----------
    eyes = p["eyes"]
    if eyes == "open" and p["blink"]:
        eyes = "blink"
    ey = int(fc - 0.4 + p["pdy"]) + 0.5
    for s in (-1, 1):
        ex = round(CX + fxo + s * 5.4)
        e_open = eyes in ("open", "wide", "sad", "half", "angry") or (eyes == "wink" and s == -1)
        if e_open:
            rr = 0.5 if eyes == "wide" else 0.0
            fill(ell(ex, ey, 3.9 + rr, 4.1 + rr) <= 1.0, AMBER_LO)
            fill((ell(ex, ey, 3.9 + rr, 4.1 + rr) <= 1.0) & (YC < ey + 1.0), AMBER)
            iris = ell(ex, ey, 3.0 + rr, 3.2 + rr) <= 1.0
            fill(iris, IRIS)
            pupil = ell(ex + p["pdx"] * 0.5, ey + p["pdy"] * 0.4, 2.25 + rr * 0.5, 2.45 + rr * 0.5) <= 1.0
            fill(pupil, EYE)
            A[int(ey - 2.0), int(ex - 1.0)] = SHINE + (255,)
            if eyes == "half":
                lid = (ell(ex, ey, 3.9, 4.1) <= 1.0) & (YC < ey)
                fill(lid, DISC)
            if eyes == "angry":
                tin = (XC - ex) * (-s)
                lid = (ell(ex, ey, 3.9, 4.1) <= 1.0) & (YC < ey - 1.8 + 1.0 * tin)
                fill(lid, B_LO)
                brow = (np.abs(YC - (ey - 2.8 + 1.0 * tin)) <= 0.6) & (np.abs(XC - ex) <= 3.4)
                fill(brow, B_DK)
            if eyes == "sad":
                for k in range(3):
                    yy = int(ey - 5 + (k if s == -1 else 2 - k) * 0.7)
                    A[yy, int(ex - 1.5 + k)] = B_DK + (255,)
            if p["tear"] and s == 1:
                A[int(ey + 4.6), int(ex)] = TEAR + (255,)
                A[int(ey + 5.6), int(ex)] = TEAR + (255,)
        elif eyes == "blink":
            for k in range(-2, 3):
                A[int(ey + 0.5), int(ex + k)] = EYE + (255,)
        elif eyes == "sleep":
            for k, dy in zip(range(-2, 3), (0, 1, 1, 1, 0)):
                A[int(ey + dy), int(ex + k)] = EYE + (255,)
        elif eyes in ("happy", "wink"):
            for k, dy in zip(range(-2, 3), (1, 0, 0, 0, 1)):
                A[int(ey + dy), int(ex + k)] = EYE + (255,)
        elif eyes == "dizzy":
            for k in range(-2, 3):
                A[int(ey - 2 + k + 1), int(ex + k)] = EYE + (255,)
                A[int(ey + 2 - k - 1), int(ex + k)] = EYE + (255,)

    # ---------- mỏ nhỏ cong ----------
    bx = CX + fxo
    by_ = fc + 3.6 - 0.3 * p["beak"]
    if p["beak"] > 0:
        fill(ell(bx, by_ + 1.6 + 0.5 * p["beak"], 1.9, 0.6 + 0.6 * p["beak"]) <= 1.0, MOUTH)
    bk = ell(bx, by_, 1.9, 2.5)
    fill(bk <= 1.0, BEAK)
    fill((bk <= 1.0) & (YC > by_ + 0.8), BEAK_LO)
    fill((bk <= 1.0) & (YC < by_ - 1.2), (255, 206, 100))

    # ---------- chân có vuốt ----------
    for side, off in ((-1, p["lf"]), (+1, p["rf"])):
        fx = CX + side * (5.8 if sit else 6.5) + off[0]
        fy = bottom - 0.1 + off[1]
        dd = (np.abs(XC - fx) / 3.7) ** 4 + (np.abs(YC - fy) / 1.45) ** 4
        m = dd <= 1.0
        fill(m, TALON)
        fill(m & (YC > fy + 0.7), TALON_LO)
        for k in (-1.3, 1.3):
            xi = int(fx + k)
            for yy in range(int(fy - 0.2), int(fy + 1.8)):
                if 0 <= yy < H and A[yy, xi, 3]:
                    A[yy, xi] = TALON_LO + (255,)

    pp._outline(A, OUT)
    return A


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
    names = ["idle", "walk", "sit", "sleep", "happy", "eat", "fly", "fly", "dance", "surprised", "sad"]
    idx = [0, 0, 0, 0, 0, 0, 0, 2, 0, 0, 0]
    scale = 4
    sheet = Image.new("RGBA", (len(names) * W * scale, 2 * H * scale), (92, 132, 190, 255))
    d = ImageDraw.Draw(sheet)
    for row, fe in enumerate((0.0, 3.9)):
        an = build_all(fe)
        for c, (nm, i) in enumerate(zip(names, idx)):
            im = Image.fromarray(an[nm][i][0], "RGBA").resize((W * scale, H * scale), Image.NEAREST)
            sheet.alpha_composite(im, (c * W * scale, row * H * scale))
            d.text((c * W * scale + 4, row * H * scale + 4), nm, fill=(255, 255, 255, 255))
    (root / "data").mkdir(exist_ok=True)
    sheet.save(root / "data" / "sheet_owl.png")
    print("saved", sheet.size)
