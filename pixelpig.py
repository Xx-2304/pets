"""Vẽ heo con mũm mĩm bằng pixel art. Dùng cùng bảng tham số / bảng động tác với pixelpenguin
(nên mọi động tác của chim cánh cụt heo đều làm được): "cánh" lw/rw = hai chân trước, "mỏ" beak = miệng.
Chạy `python pixelpig.py` để xuất bảng xem trước ra data/sheet_pig.png.
"""
import math
from pathlib import Path

import numpy as np

import pixelpenguin as pp
from pixelpenguin import W, H, CX, GROUND, XC, YC, ell, NOISE2, LOGICAL_H, PAD_T, PAD_B  # noqa: F401

ANIMS = pp.ANIMS
DEFAULTS = pp.DEFAULTS
# co người lại trước khi cuộn: nheo mắt, ngồi thụp xuống, hai chân trước ôm vào (chỉ heo dùng)
ANIMS.setdefault("tuck", [
    (dict(eyes="squint", beak=0, cheek=1, sit=1, squash=0.5, lw=14, rw=14), 0.25),
    (dict(eyes="squint", beak=0, cheek=1, sit=1, squash=1.3, lw=4, rw=4), 0.25),
])

# ---- bảng màu heo hồng ----
OUT = (66, 36, 52)
P_HI, P_MID, P_LO, P_DK = (255, 218, 226), (255, 186, 202), (244, 154, 178), (214, 120, 150)
BELLY, BELLY_LO = (255, 232, 238), (252, 208, 220)
SNOUT, SNOUT_HI, SNOUT_LO = (255, 150, 172), (255, 184, 198), (228, 116, 148)
NOSTRIL = (150, 54, 86)
EAR_IN = (236, 122, 154)
HOOF, HOOF_HI = (150, 86, 104), (184, 120, 134)
CHEEK = (255, 126, 150)
EYE, SHINE = pp.EYE, pp.SHINE
TEAR, MOUTH = pp.TEAR, pp.MOUTH
TONGUE = (240, 108, 122)
HOT = (255, 118, 112)


def draw(*, body_only=False, **kw):
    p = dict(DEFAULTS)
    p.update(kw)
    if p["curl"]:
        return _draw_curl(p)
    A = np.zeros((H, W, 4), np.uint8)

    def fill(mask, c):
        A[mask] = (c[0], c[1], c[2], 255)

    sq = p["squash"]
    sit = p["sit"]
    ry = (16.4 if sit else 18.7) - sq * 1.3
    rx0 = (16.4 if sit else 15.2) + sq * 0.9 + p["fat"]       # heo tròn hơn chim
    bottom = GROUND + p["by"]
    cy = bottom - ry
    top = cy - ry
    v = (YC - cy) / ry
    rowrx = rx0 * (1 + 0.05 * v)
    fxo, fyo = p["hx"], p["hy"] * 0.7

    # ---------- thân (cả đầu) ----------
    d = ((XC - CX) / rowrx) ** 2 + v ** 2
    h_cy = top + 10.4
    dh = ell(CX, h_cy, 14.9, 11.4)
    vh = (YC - h_cy) / 11.4
    body = (d <= 1.0 + 0.03 * NOISE2) | (dh <= 1.0 + 0.03 * NOISE2)
    if body_only:
        return body
    shade = np.minimum(d + 0.30 * v - 0.10 * ((XC - CX) / rowrx),
                       dh + 0.30 * vh - 0.10 * ((XC - CX) / 14.9))
    fill(body & (shade >= 1.1), P_DK)
    fill(body & (shade < 1.1), P_LO)
    fill(body & (shade < 0.8), P_MID)
    fill(body & (shade < 0.38), P_HI)

    # ---------- bụng nhạt ----------
    b_ry = (8.6 if sit else 10.4) - sq * 1.0
    b_cy = bottom - 1.3 - b_ry
    v2 = (YC - b_cy) / b_ry
    b_rx = rx0 * (1 + 0.05 * v) - 2.2
    d2 = ((XC - CX) / b_rx) ** 2 + v2 ** 2
    belly = (d2 <= 1.0 + 0.02 * NOISE2) & body
    fill(belly, BELLY)
    fill(belly & (d2 + 0.35 * v2 > 0.85), BELLY_LO)

    fc = top + 13.4 + fyo                       # tâm mặt (hàng của mắt)

    if p["hot"]:                                # ăn cay: cả mặt đỏ ửng
        hot_area = body & (ell(CX + fxo, fc + 2.2, 12.0, 8.6) <= 1.0)
        fill(hot_area, HOT)

    # ---------- tai cụp (rũ xuống hai bên đầu, vẽ đè lên đầu) ----------
    ta = math.radians(70)
    EL = 7.0
    for side in (-1, 1):
        bx_ = CX + side * 8.2 + fxo * 0.7
        by0 = top + 3.6 + fyo * 0.4
        ax, ay = side * math.sin(ta), math.cos(ta)          # trục tai: chúc xuống và ra ngoài
        nx, ny = -ay, ax
        uu = (XC - bx_) * ax + (YC - by0) * ay
        vv = (XC - bx_) * nx + (YC - by0) * ny

        def ear_mask(g):
            t = np.clip(uu / EL, 0, 1)
            half = (3.4 * (1 - t ** 1.7) ** 0.6 + g) * (uu >= -1.2 - g) * (uu <= EL + g * 0.6)
            return (np.abs(vv) <= half) & (uu >= -1.2 - g) & (uu <= EL + g * 0.6)

        ring, em = ear_mask(1.0), ear_mask(0.0)
        fill(ring, P_DK)
        fill(em, P_LO)
        fill(em & (uu < 2.2), P_MID)                                         # gốc tai sáng (chỗ gập)
        inner = em & (uu > 1.8) & (uu < EL - 1.4) & (np.abs(vv) <= 0.5 * 3.4 * (1 - (np.clip(uu / EL, 0, 1)) ** 1.7) ** 0.6)
        fill(inner, EAR_IN)
        fill(em & (np.abs(uu - 2.2) < 0.5) & (np.abs(vv) < 2.6), P_DK)       # nếp gập
        fill(em & (vv * side > 1.4) & (uu > 2.6), P_DK)                       # mép dưới tối

    # ---------- chân trước ----------
    def arm(side, ang):
        a = math.radians(ang)
        px, py = CX + side * rx0 * 0.88, top + 17.8
        ax, ay = side * math.sin(a), math.cos(a)
        nx, ny = -ay, ax
        L, R = 10.6, 3.4
        for ring, (LL, RR) in enumerate(((L + 1.6, R + 1.0), (L, R))):
            sh_ = 0.8 if ring == 0 else 0.0
            ccx, ccy = px + ax * (LL / 2 - sh_), py + ay * (LL / 2 - sh_)
            u = (XC - ccx) * ax + (YC - ccy) * ay
            vv = (XC - ccx) * nx + (YC - ccy) * ny
            sh = (u / (LL / 2)) ** 2 + (vv / RR) ** 2
            m = sh <= 1.0
            if ring == 0:
                fill(m, P_DK)
            else:
                fill(m, P_MID)
                fill(m & (sh < 0.45) & (vv * side > -0.3), P_HI)
                fill(m & (u > LL / 2 * 0.52), HOOF)              # móng guốc ở đầu chân
                fill(m & (u > LL / 2 * 0.52) & (vv * side < 0), HOOF_HI)

    arm(-1, p["lw"])
    arm(+1, p["rw"])

    # ---------- má hồng ----------
    cr = 3.0 if p["cheek"] else 2.6
    for s in (-1, 1):
        fill(ell(CX + fxo + s * 9.0, fc + 3.6, cr, 1.8) <= 1.0, CHEEK)

    # ---------- mắt ----------
    eyes = p["eyes"]
    if eyes == "open" and p["blink"]:
        eyes = "blink"
    ey = int(fc - 0.2 + p["pdy"]) + 0.5
    for s in (-1, 1):
        ex = round(CX + fxo + s * 5.6 + p["pdx"])
        e_open = eyes in ("open", "wide", "sad", "half", "angry") or (eyes == "wink" and s == -1)
        if e_open:
            rx_e, ry_e = (2.2, 3.2) if eyes == "wide" else (2.0, 2.5)
            m = ell(ex, ey, rx_e, ry_e) <= 1.0
            fill(m, EYE)
            hx_ = int(ex + 0.3)
            hy_ = int(ey - ry_e + 1.9)
            A[hy_, hx_] = SHINE + (255,)
            if eyes == "half":
                fill(m & (YC < ey - 0.2), P_MID)
            if eyes == "angry":
                tin = (XC - ex) * (-s)
                fill(m & (YC < ey - 1.6 + 0.9 * tin), P_MID)
                brow = (np.abs(YC - (ey - 2.4 + 0.9 * tin)) <= 0.55) & (np.abs(XC - ex) <= 2.6)
                fill(brow, EYE)
            if eyes == "sad":
                for k in range(3):
                    yy = int(ey - 4 + (k if s == -1 else 2 - k) * 0.7)
                    xx = int(ex - 1.5 + k)
                    A[yy, xx] = P_DK + (255,)
            if p["tear"] and s == 1:
                A[int(ey + ry_e + 0.5), int(ex)] = TEAR + (255,)
                A[int(ey + ry_e + 1.5), int(ex)] = TEAR + (255,)
        elif eyes == "squint":                                  # nheo mắt: ">" bên trái, "<" bên phải
            pts = ((-1, -1), (0, -1), (1, 0), (0, 1), (-1, 1)) if s < 0 else ((1, -1), (0, -1), (-1, 0), (0, 1), (1, 1))
            for dx, dy in pts:
                A[int(ey + dy), int(ex + dx)] = EYE + (255,)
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

    # ---------- mõm + miệng ----------
    bx = CX + fxo
    bo = p["beak"]
    sy = fc + 4.2 - 0.35 * bo
    if bo > 0:
        mo = ell(bx, fc + 6.2 + 0.5 * bo, 3.6, 0.9 + 0.7 * bo) <= 1.0
        fill(mo, MOUTH)
        if bo >= 3:
            fill(ell(bx, fc + 6.8 + 0.9 * bo, 1.9, 0.9) <= 1.0, TONGUE)
    sn = ell(bx, sy, 5.2, 3.5)
    snm = sn <= 1.0
    fill(snm, SNOUT)
    fill(snm & (YC < sy - 1.2), SNOUT_HI)
    fill(snm & (YC > sy + 1.9), SNOUT_LO)
    for s in (-1, 1):                          # hai lỗ mũi
        nxp = int(bx + s * 1.8 - (1 if s < 0 else 0))
        A[int(sy - 0.7), nxp] = NOSTRIL + (255,)
        A[int(sy + 0.3), nxp] = NOSTRIL + (255,)

    # ---------- chân (móng guốc) ----------
    for side, off in ((-1, p["lf"]), (+1, p["rf"])):
        fx = CX + side * (5.8 if sit else 6.5) + off[0]
        fy = bottom - 0.1 + off[1]
        dd = ell(fx, fy, 3.7, 1.9)
        m = dd <= 1.0
        fill(m, HOOF)
        fill(m & (YC < fy - 0.5), HOOF_HI)
        xi = int(fx)
        for yy in range(int(fy), int(fy + 1.8)):
            if 0 <= yy < H and A[yy, xi, 3]:
                A[yy, xi] = OUT + (255,)

    # ---------- viền ----------
    a = A[..., 3] > 0
    n = np.zeros_like(a)
    n[1:, :] |= a[:-1, :]
    n[:-1, :] |= a[1:, :]
    n[:, 1:] |= a[:, :-1]
    n[:, :-1] |= a[:, 1:]
    A[n & ~a] = OUT + (255,)
    return A


def curl_radius(fat=0.0):
    return 15.0 + 0.55 * fat


def _draw_curl(p):
    """Heo cuộn tròn thành quả bóng hồng (theo hình tham khảo): thân tròn trơn, hai vành tai gập trên mặt bóng, mặt lệch
    một bên với mắt nheo > <, má hồng và cái mõm nhỏ; khi lăn cả quả bóng xoay nên mặt lúc hiện lúc khuất."""
    A = np.zeros((H, W, 4), np.uint8)

    def fill(mask, c):
        A[mask] = (c[0], c[1], c[2], 255)

    R = curl_radius(p["fat"])
    bottom = GROUND + p["by"]
    cy = bottom - R
    d = ((XC - CX) ** 2 + (YC - cy) ** 2) / (R * R)
    body = d <= 1.0 + 0.025 * NOISE2
    shade = d + 0.30 * (YC - cy) / R - 0.10 * (XC - CX) / R
    fill(body & (shade >= 1.1), P_DK)
    fill(body & (shade < 1.1), P_LO)
    fill(body & (shade < 0.8), P_MID)
    fill(body & (shade < 0.38), P_HI)
    # hai tai gập: vành hồng đậm in lên mặt bóng
    for ex_, ey_, rx_, ry_ in ((-0.52, -0.56, 4.2, 3.4), (0.50, -0.60, 3.8, 3.2)):
        e = ell(CX + ex_ * R, cy + ey_ * R, rx_, ry_)
        fill(body & (e <= 1.0) & (e > 0.46), EAR_IN)
        fill(body & (e <= 0.46), P_MID)
    # mặt lệch xuống dưới bên phải
    fx, fy = CX + 0.34 * R, cy + 0.20 * R
    for s in (-1, 1):
        fill(body & (ell(fx + s * 7.2, fy + 2.4, 2.6, 1.7) <= 1.0), CHEEK)
        ex = int(round(fx + s * 4.4))
        for dx, dy in ((-1, -1), (0, -1), (1, 0), (0, 1), (-1, 1)) if s < 0 else ((1, -1), (0, -1), (-1, 0), (0, 1), (1, 1)):
            A[int(fy - 1.4 + dy), ex + dx] = EYE + (255,)           # mắt nheo ">" bên trái, "<" bên phải
    sn = ell(fx, fy + 2.6, 3.9, 2.7)
    snm = (sn <= 1.0) & body
    fill(snm, SNOUT)
    fill(snm & (YC < fy + 1.6), SNOUT_HI)
    fill(snm & (YC > fy + 3.8), SNOUT_LO)
    for s in (-1, 1):
        nxp = int(fx + s * 1.6 - (1 if s < 0 else 0))
        A[int(fy + 2.0), nxp] = NOSTRIL + (255,)
        A[int(fy + 2.9), nxp] = NOSTRIL + (255,)
    pp._outline(A, OUT)
    return A

def build_all(fat_extra=0.0):
    out = {}
    for name, frames in ANIMS.items():
        if name == "slide":                                    # chỉ cánh cụt trượt băng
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
    names = ["idle", "walk", "sit", "sleep", "happy", "eat", "stuffed", "spicy", "dance", "climb", "surprised", "sad"]
    scale = 4
    sheet = Image.new("RGBA", (len(names) * W * scale, 2 * H * scale), (92, 132, 190, 255))
    d = ImageDraw.Draw(sheet)
    for fat_row, fe in enumerate((0.0, 3.9)):
        an = build_all(fe)
        for c, nm in enumerate(names):
            im = Image.fromarray(an[nm][0][0], "RGBA").resize((W * scale, H * scale), Image.NEAREST)
            sheet.alpha_composite(im, (c * W * scale, fat_row * H * scale))
            d.text((c * W * scale + 4, fat_row * H * scale + 4), nm, fill=(255, 255, 255, 255))
    (root / "data").mkdir(exist_ok=True)
    sheet.save(root / "data" / "sheet_pig.png")
    print("saved", sheet.size)
