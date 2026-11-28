"""Vẽ chim cánh cụt pixel art bằng code, dựng theo bộ phận để dễ điều khiển từng động tác.

Mỗi khung hình = một dict tham số (đầu, thân, cánh, chân, mắt, mỏ...). Muốn thêm/sửa
động tác chỉ cần sửa bảng ANIMS ở cuối file.
Chạy `python pixelpenguin.py` để xuất bảng xem trước ra data/sheet.png.
"""
import math
from pathlib import Path

import numpy as np

LOGICAL_H = 46         # chiều cao khung "logic" ban đầu: dùng để tính hệ số phóng to và chiều cao pet
PAD_T, PAD_B = 9, 3   # hàng trống thêm phía trên / dưới để các động tác (nhảy, vươn, bị kéo...) không bị cắt hay chạm mép khung
W, H = 66, LOGICAL_H + PAD_T + PAD_B   # kích thước lưới pixel của một khung (rộng thêm để pet béo vẫn không bị cắt cánh)
CX = 33.0              # trục đối xứng
GROUND = 41.6 + PAD_T  # đáy thân (chân nhô ra dưới đáy một chút)

# ---- bảng màu (lấy theo ảnh tham khảo) ----
OUT = (38, 40, 50)
G_HI, G_MID, G_LO, G_DK = (138, 144, 156), (104, 109, 122), (76, 80, 94), (56, 59, 72)
W_HI, W_MID, W_LO = (255, 253, 250), (240, 235, 231), (210, 204, 206)
OR, OR_HI, OR_LO, OR_DK = (255, 166, 48), (255, 206, 108), (226, 122, 30), (178, 84, 24)
PINK = (255, 168, 186)
EYE, SHINE = (26, 22, 30), (255, 255, 255)
TEAR = (130, 200, 255)
MOUTH = (150, 50, 44)

YY, XX = np.mgrid[0:H, 0:W]
XC, YC = XX + 0.5, YY + 0.5

DEFAULTS = dict(
    by=0.0,          # dịch cả thân theo chiều dọc (nảy)
    squash=0.0,      # >0 : bẹp xuống, <0 : kéo dài
    hx=0.0, hy=0.0,  # dịch đầu so với thân
    eyes="open",     # open blink happy sleep wide sad dizzy wink half
    pdx=0.0,         # lệch tròng mắt (nhìn trái/phải)
    pdy=0.0,         # lệch tròng mắt (nhìn lên: âm / xuống: dương)
    beak=0,          # 0 ngậm, 1-3 há
    lw=24.0, rw=24.0,  # góc cánh trái/phải: 0 buông thẳng, 90 giang ngang, 180 giơ lên
    lf=(0.0, 0.0), rf=(0.0, 0.0),  # chân trái/phải (dx, dy)
    cheek=0,         # 1: má hồng to
    fat=0.0,         # làm thân tròn/phình hơn (no căng bụng, béo lên)
    hot=0,           # 1: mặt đỏ ửng (ăn cay)
    sit=False,
    tear=False,
    blink=False,
    curl=0,          # 1: cuộn tròn thành quả bóng (để lăn)
    slide=0,         # 1: nằm sấp trượt băng (chỉ cánh cụt)
)


def ell(cx, cy, rx, ry):
    return ((XC - cx) / rx) ** 2 + ((YC - cy) / ry) ** 2


def _noise(seed):
    # sinh theo khung logic rồi đệm thêm hàng trống: nhiễu trên thân giữ đúng vị trí cũ nên nét lông không đổi
    base = np.random.RandomState(seed).uniform(-1, 1, (LOGICAL_H, W))
    return np.pad(base, ((PAD_T, PAD_B), (0, 0)), mode="wrap")


NOISE = _noise(7)     # nhiễu cố định -> viền lông xù ổn định giữa các khung
NOISE2 = _noise(11)


def draw(*, body_only=False, **kw):
    """Chim mũm mĩm dạng quả trứng: đầu liền thân, mặt trắng hình tim liền bụng trắng (đo theo ảnh gốc)."""
    p = dict(DEFAULTS)
    p.update(kw)
    if p.get("slide"):
        return _draw_slide(p)
    A = np.zeros((H, W, 4), np.uint8)

    def fill(mask, c):
        A[mask] = (c[0], c[1], c[2], 255)

    sq = p["squash"]
    sit = p["sit"]
    ry = (16.4 if sit else 18.7) - sq * 1.3
    rx0 = (15.4 if sit else 14.2) + sq * 0.9 + p["fat"]
    bottom = GROUND + p["by"]
    cy = bottom - ry
    top = cy - ry
    v = (YC - cy) / ry                         # -1 đỉnh ... +1 đáy
    rowrx = rx0 * (1 + 0.05 * v)               # thân hơi phình ở dưới
    fxo, fyo = p["hx"], p["hy"] * 0.7          # quay/gật đầu = dịch khuôn mặt trên khối tròn

    # ---------- thân xám (cả đầu) ----------
    d = ((XC - CX) / rowrx) ** 2 + v ** 2
    # đầu: một vòm tròn to ghép lên thân
    h_cy = top + 10.4
    dh = ell(CX, h_cy, 13.9, 11.0)
    vh = (YC - h_cy) / 11.0
    body = (d <= 1.0 + 0.035 * NOISE) | (dh <= 1.0 + 0.035 * NOISE)
    if body_only:
        return body
    shade = np.minimum(d + 0.30 * v - 0.10 * ((XC - CX) / rowrx),
                       dh + 0.30 * vh - 0.10 * ((XC - CX) / 13.9))
    fill(body & (shade >= 1.1), G_DK)
    fill(body & (shade < 1.1), G_LO)
    fill(body & (shade < 0.8), G_MID)
    fill(body & (shade < 0.38), G_HI)
    fill(body & (NOISE2 > 0.88) & (shade < 1.0), G_HI)      # lông xù li ti
    fill(body & (NOISE2 < -0.88) & (shade < 0.9), G_LO)

    # ---------- bụng trắng ----------
    b_ry = (8.4 if sit else 10.0) - sq * 1.0
    b_cy = bottom - 1.3 - b_ry
    v2 = (YC - b_cy) / b_ry
    b_rx = rx0 * (1 + 0.05 * v) - 1.9
    d2 = ((XC - CX) / b_rx) ** 2 + v2 ** 2
    belly = d2 <= 1.0 + 0.02 * NOISE
    s2 = d2 + 0.35 * v2
    fill(belly, W_HI)
    fill(belly & (s2 > 0.75), W_MID)
    fill(belly & (s2 > 1.0), W_LO)

    # ---------- mặt trắng (hai thùy tim) ----------
    fc = top + 13.4 + fyo                      # tâm mặt
    l1 = ell(CX + fxo - 4.9, fc, 6.7, 6.2)
    l2 = ell(CX + fxo + 4.9, fc, 6.7, 6.2)
    bridge = (np.abs(XC - CX - fxo) <= 8.5) & (YC >= fc) & (YC <= b_cy)
    face = ((l1 <= 1.0) | (l2 <= 1.0) | bridge) & body
    fill(face, W_HI)
    rim = face & (np.minimum(l1, l2) > 0.7) & (YC < fc + 3.5) & (np.abs(XC - CX - fxo) > 5.5)
    fill(rim, W_MID)
    if p["hot"]:                                             # ăn cay: mặt đỏ ửng (chỉ phần mặt, không tô xuống ngực)
        hot_area = (((l1 <= 1.0) | (l2 <= 1.0)) | (face & (YC < fc + 4))) & body
        fill(hot_area, (255, 172, 160))
        fill(hot_area & rim, (250, 152, 142))

    # ---------- cánh (nhỏ, úp sát hai bên) ----------
    def wing(side, ang):
        a = math.radians(ang)
        px, py = CX + side * rx0 * 0.86, top + 17.4
        ax, ay = side * math.sin(a), math.cos(a)
        nx, ny = -ay, ax
        L, R = 12.0, 3.1
        for ring, (LL, RR) in enumerate(((L + 1.6, R + 1.0), (L, R))):
            sh_ = 0.8 if ring == 0 else 0.0
            ccx, ccy = px + ax * (LL / 2 - sh_), py + ay * (LL / 2 - sh_)
            u = (XC - ccx) * ax + (YC - ccy) * ay
            vv = (XC - ccx) * nx + (YC - ccy) * ny
            sh = (u / (LL / 2)) ** 2 + (vv / RR) ** 2
            m = sh <= 1.0
            if ring == 0:
                fill(m, G_DK)
            else:
                fill(m, G_MID)
                fill(m & (sh < 0.45) & (vv * side > -0.3), G_HI)
                inner = (((u - 0.28 * LL / 2) / (0.62 * LL / 2)) ** 2 + ((vv - side * RR * 0.50) / (RR * 0.52)) ** 2) <= 1.0
                fill(m & inner & (u > -1), W_HI)

    wing(-1, p["lw"])
    wing(+1, p["rw"])

    # ---------- má hồng ----------
    cr = 2.8 if p["cheek"] else 2.4
    for s in (-1, 1):
        fill(ell(CX + fxo + s * 8.0, fc + 2.0, cr, 1.6) <= 1.0, PINK)

    # ---------- mắt ----------
    eyes = p["eyes"]
    if eyes == "open" and p["blink"]:
        eyes = "blink"
    ey = int(fc - 0.2 + p["pdy"]) + 0.5        # căn mắt vào giữa ô pixel -> bầu dục 4x5 tròn trịa
    for s in (-1, 1):
        ex = round(CX + fxo + s * 5.2 + p["pdx"])
        e_open = eyes in ("open", "wide", "sad", "half", "angry") or (eyes == "wink" and s == -1)
        if e_open:
            rx_e, ry_e = (2.2, 3.2) if eyes == "wide" else (2.0, 2.5)
            m = ell(ex, ey, rx_e, ry_e) <= 1.0
            fill(m, EYE)
            hx_ = int(ex + 0.3)
            hy_ = int(ey - ry_e + 1.9)
            A[hy_, hx_] = SHINE + (255,)
            if eyes == "half":
                fill(m & (YC < ey - 0.2), W_HI)
            if eyes == "angry":
                tin = (XC - ex) * (-s)                       # >0: phía trong, hướng vào giữa mặt
                fill(m & (YC < ey - 1.6 + 0.9 * tin), W_HI)  # mí trên xụ xuống phía trong
                brow = (np.abs(YC - (ey - 2.4 + 0.9 * tin)) <= 0.55) & (np.abs(XC - ex) <= 2.6)
                fill(brow, EYE)
            if eyes == "sad":
                for k in range(3):
                    yy = int(ey - 4 + (k if s == -1 else 2 - k) * 0.7)
                    xx = int(ex - 1.5 + k)
                    A[yy, xx] = G_DK + (255,)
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

    # ---------- mỏ ----------
    bx, by_ = CX + fxo, fc + 1.5
    bo = p["beak"]
    if bo == 0:
        dd = ell(bx, by_, 2.9, 1.7)
        fill(dd <= 1.0, OR)
        fill((dd <= 1.0) & (YC < by_ - 0.6), OR_HI)
        fill((dd <= 1.0) & (YC > by_ + 0.5), OR_LO)
    else:
        up = ell(bx, by_ - 0.6, 2.9, 1.3)
        lo = ell(bx, by_ + 0.8 + bo, 2.3, 1.2)
        inner = (np.abs(XC - bx) <= 2.2) & (YC > by_ - 0.6) & (YC < by_ + 0.8 + bo)
        fill(inner, MOUTH)
        fill(up <= 1.0, OR)
        fill((up <= 1.0) & (YC < by_ - 1.3), OR_HI)
        fill(lo <= 1.0, OR_LO)

    # ---------- chân (nhỏ, ở sát đáy, ba ngón) ----------
    for side, off in ((-1, p["lf"]), (+1, p["rf"])):
        fx = CX + side * (5.6 if sit else 6.3) + off[0]
        fy = bottom - 0.1 + off[1]
        dd = ell(fx, fy, 3.9, 1.9)
        m = dd <= 1.0
        fill(m, OR)
        fill(m & (YC < fy - 0.6), OR_HI)
        fill(m & (YC > fy + 0.8), OR_LO)
        for k in (-1.3, 1.3):                       # khe giữa các ngón
            xi = int(fx + k)
            for yy in range(int(fy - 0.2), int(fy + 1.8)):
                if 0 <= yy < H and A[yy, xi, 3]:
                    A[yy, xi] = OR_LO + (255,)

    # ---------- viền ngoài 1px ----------
    a = A[..., 3] > 0
    n = np.zeros_like(a)
    n[1:, :] |= a[:-1, :]
    n[:-1, :] |= a[1:, :]
    n[:, 1:] |= a[:, :-1]
    n[:, :-1] |= a[:, 1:]
    A[n & ~a] = OUT + (255,)
    return A


def _outline(A, color):
    a = A[..., 3] > 0
    n = np.zeros_like(a)
    n[1:, :] |= a[:-1, :]
    n[:-1, :] |= a[1:, :]
    n[:, 1:] |= a[:, :-1]
    n[:, :-1] |= a[:, 1:]
    A[n & ~a] = color + (255,)


def _draw_slide(p):
    """Dựng dáng trượt theo đường viền ảnh mẫu, với màu của sprite đứng."""
    A = np.zeros((H, W, 4), np.uint8)
    fat = p["fat"]
    # Toạ độ trong ảnh mẫu, lật để hướng mặc định của sprite là sang phải.
    x = 550 - (XC - CX) / 0.056
    x = np.where(x > 550, 550 + (x - 550) / (1 + fat * 0.023), x)
    y = 945 + (YC - GROUND - p["by"] + p["squash"] * 0.35) / 0.056

    def contour(*points):
        inside = np.zeros((H, W), dtype=bool)
        for (ax, ay), (bx, by) in zip(points, points[1:] + points[:1]):
            if ay != by:
                inside ^= ((ay > y) != (by > y)) & (x < ax + (bx - ax) * (y - ay) / (by - ay))
        return inside

    def oval(cx, cy, rx, ry):
        return ((x - cx) / rx) ** 2 + ((y - cy) / ry) ** 2 <= 1

    def fill(mask, color):
        A[mask] = color + (255,)

    # Chân và cánh xa nằm sau thân.
    for foot, highlight in (
        (contour((728, 500), (751, 478), (799, 478), (813, 492), (842, 504), (845, 548), (815, 558), (751, 533)),
         oval(777, 499, 46, 26)),
        (contour((880, 601), (900, 574), (939, 571), (960, 596), (985, 605), (1008, 644), (1005, 691), (976, 719), (946, 731), (906, 679)),
         oval(933, 615, 51, 46)),
    ):
        fill(foot, OR)
        fill(foot & highlight, OR_HI)
        fill(foot & (y > 673), OR_LO)

    far_wing = contour((103, 852), (120, 809), (157, 779), (212, 769), (237, 797),
                       (265, 874), (251, 900), (182, 914), (133, 906), (103, 885))
    fill(far_wing, G_LO)
    fill(far_wing & (y < 904 - 0.47 * x), G_MID)
    fill(far_wing & (y > 891), W_LO)

    # Đỉnh trán cao và tròn, đường sống lưng xuôi dần về phía hai chân.
    body = contour((224, 768), (231, 678), (256, 600), (294, 550), (346, 507),
                   (415, 475), (498, 450), (605, 450), (674, 475), (725, 506),
                   (781, 544), (825, 579), (873, 608), (912, 655), (937, 713),
                   (943, 765), (924, 820), (882, 864), (817, 897), (728, 917),
                   (611, 928), (490, 929), (366, 921), (299, 899), (251, 857))
    fill(body, G_LO)
    lit = contour((227, 668), (271, 574), (343, 511), (430, 490), (516, 480),
                  (591, 481), (658, 503), (704, 556), (738, 644), (747, 744),
                  (722, 818), (645, 905), (304, 927), (208, 831))
    fill(body & lit, G_MID)
    fill(body & lit & oval(472, 680, 256, 181), G_HI)
    fill(body & lit & (y < 630) & (NOISE2 < -0.83), G_LO)
    fill(body & contour((732, 878), (807, 852), (885, 817), (924, 786),
                        (936, 817), (897, 865), (830, 900), (749, 920)), W_MID)

    fold = contour((715, 502), (733, 506), (760, 550), (780, 603), (792, 632),
                   (780, 636), (758, 598), (740, 555))
    fold_tip = contour((786, 643), (797, 638), (805, 690), (792, 690))
    fill(body & (fold | fold_tip), OUT)

    face = body & contour((248, 757), (257, 699), (285, 664), (313, 652),
                          (344, 617), (385, 616), (411, 634), (440, 665),
                          (463, 676), (493, 650), (526, 626), (565, 616),
                          (607, 617), (638, 643), (668, 685), (693, 730),
                          (704, 778), (677, 828), (640, 876), (602, 912),
                          (497, 924), (382, 921), (322, 900), (277, 863), (251, 815))
    fill(face, W_HI)
    fill(face & (y > 898 - 0.00038 * (x - 464) ** 2), W_LO)

    for ex, cheek_x in ((351, 295), (558, 622)):
        fill(face & oval(cheek_x, 790, 37, 26), PINK)
        if p["blink"] or p["eyes"] in ("blink", "sleep", "happy"):
            fill(face & (np.abs(x - ex) < 32) & (np.abs(y - 745) < 10), EYE)
        else:
            eye = face & oval(ex, 746, 36, 42)
            fill(eye, EYE)
            fill(eye & oval(ex + 7, 729, 11, 12), SHINE)

    beak = face & oval(450, 784, 51, 30)
    fill(beak, OR)
    fill(beak & (y > 790), OR_LO)
    fill(beak & oval(443, 773, 24, 9), OR_HI)

    # Cánh gần xoè ra cạnh má, viền dưới sáng như khi đứng.
    wing = contour((609, 874), (653, 832), (695, 796), (733, 768), (779, 768),
                   (812, 794), (824, 832), (819, 870), (786, 908), (739, 939),
                   (677, 945), (628, 937), (604, 919))
    fill(wing, OUT)
    inner = wing & contour((625, 880), (666, 840), (705, 804), (743, 780), (779, 781),
                           (803, 804), (810, 834), (805, 864), (776, 895), (731, 926),
                           (677, 931), (637, 924), (621, 911))
    fill(inner, G_LO)
    fill(inner & (y < 1065 - 0.27 * x), G_MID)
    fill(inner & (y > 1110 - 0.27 * x), W_LO)
    _outline(A, OUT)
    return A


# ======================================================================
#  BẢNG ĐỘNG TÁC:  tên -> danh sách (tham số, thời gian mỗi khung (giây))
# ======================================================================
def _walk(run=False):
    lift = 3.0 if run else 2.0
    sw = 38 if run else 24
    bob = 1.0
    t = 0.09 if run else 0.14
    lean = 1.5 if run else 0.6
    return [
        (dict(lf=(1, -lift), lw=sw, rw=12, hx=lean, by=0), t),
        (dict(by=bob, lw=18, rw=18, hx=lean * 0.5), t),
        (dict(rf=(-1, -lift), lw=12, rw=sw, hx=lean, by=0), t),
        (dict(by=bob, lw=18, rw=18, hx=lean * 0.5), t),
    ]


ANIMS = {
    # đứng yên, thở nhẹ
    "idle": [(dict(), 0.7), (dict(hy=1, lw=19, rw=19), 0.7)],
    "look_l": [(dict(hx=-2, pdx=-1.2), 0.5), (dict(hx=-2, pdx=-1.2, hy=1), 0.5)],
    "look_r": [(dict(hx=2, pdx=1.2), 0.5), (dict(hx=2, pdx=1.2, hy=1), 0.5)],
    "walk": _walk(False),
    "run": _walk(True),
    "sit": [(dict(sit=True, lw=8, rw=8), 0.8), (dict(sit=True, lw=8, rw=8, hy=1), 0.8)],
    "sleep": [
        (dict(sit=True, eyes="sleep", hy=3, hx=1, lw=6, rw=6, squash=0), 1.0),
        (dict(sit=True, eyes="sleep", hy=3.8, hx=1, lw=6, rw=6, squash=0.3), 1.0),
    ],
    "happy": [
        (dict(eyes="happy", beak=1, cheek=1, lw=100, rw=100, by=-1), 0.14),
        (dict(eyes="happy", beak=1, cheek=1, lw=130, rw=130, by=0), 0.14),
    ],
    "wave": [
        (dict(eyes="open", beak=0, cheek=1, rw=125, lw=14, hx=-1), 0.16),
        (dict(eyes="happy", beak=1, cheek=1, rw=150, lw=14, hx=-1), 0.16),
    ],
    "eat": [
        (dict(beak=3, eyes="happy", hy=-1, lw=22, rw=22), 0.16),
        (dict(beak=0, eyes="happy", hy=2, lw=14, rw=14), 0.16),
        (dict(beak=2, eyes="happy", hy=0, lw=22, rw=22), 0.16),
        (dict(beak=0, eyes="blink", hy=2, cheek=1), 0.16),
    ],
    "stretch": [
        (dict(beak=3, eyes="sleep", lw=165, rw=165, squash=-1.0, by=0), 0.30),
        (dict(beak=3, eyes="sleep", lw=170, rw=170, squash=-1.4, by=0), 0.45),
        (dict(beak=1, eyes="half", lw=60, rw=60), 0.25),
    ],
    "jump": [(dict(eyes="wide", beak=1, lw=150, rw=150, squash=-1.5, lf=(-1, -3), rf=(1, -3)), 0.5)],
    "fall": [
        (dict(eyes="wide", beak=2, lw=125, rw=125, squash=-0.8, lf=(-1, -1), rf=(1, 0)), 0.10),
        (dict(eyes="wide", beak=2, lw=140, rw=140, squash=-0.8, lf=(-1, 0), rf=(1, -1)), 0.10),
    ],
    "land": [(dict(eyes="blink", lw=45, rw=45, squash=2.2, beak=0), 0.2)],
    "drag": [
        (dict(eyes="wide", beak=2, lw=75, rw=110, squash=-1.0, lf=(1, 2), rf=(-1, 3)), 0.09),
        (dict(eyes="wide", beak=2, lw=110, rw=75, squash=-1.0, lf=(-1, 3), rf=(1, 2)), 0.09),
    ],
    "dizzy": [
        (dict(eyes="dizzy", hx=-1.5, lw=30, rw=30, beak=1), 0.22),
        (dict(eyes="dizzy", hx=1.5, lw=34, rw=34, beak=1, hy=1), 0.22),
    ],
    "sad": [
        (dict(eyes="sad", hy=2, lw=6, rw=6, tear=True), 1.0),
        (dict(eyes="sad", hy=2.8, lw=5, rw=5), 1.0),
    ],
    "hungry": [
        (dict(eyes="sad", hy=1, beak=1, lw=10, rw=10), 0.5),
        (dict(eyes="sad", hy=1.8, beak=0, lw=12, rw=12), 0.5),
    ],
    # ---- ham ăn ----
    "spicy": [       # ăn cay: mặt đỏ, há mỏ, hai cánh quạt quạt
        (dict(eyes="wide", beak=3, hot=1, cheek=1, lw=135, rw=55, squash=-0.3), 0.14),
        (dict(eyes="dizzy", beak=3, hot=1, cheek=1, lw=55, rw=135, hx=1), 0.14),
    ],
    "beg": [         # xin ăn: ngồi, mắt long lanh nhìn lên, hai cánh chắp lại
        (dict(sit=True, eyes="wide", beak=1, cheek=1, lw=25, rw=25, pdy=-1.0), 0.45),
        (dict(sit=True, eyes="wide", beak=0, cheek=1, lw=28, rw=28, hy=1, pdy=-1.0), 0.45),
    ],
    "stuffed": [     # no căng bụng: bụng phình to, hai cánh xoa bụng
        (dict(sit=True, fat=1.7, eyes="happy", cheek=1, lw=45, rw=45), 0.8),
        (dict(sit=True, fat=1.9, eyes="happy", cheek=1, lw=48, rw=48, hy=1), 0.8),
    ],
    # ---- chơi với app ----
    "peek": [        # ló đầu (pet vẽ cắt nửa dưới, như đang thò lên từ sau mép cửa sổ)
        (dict(eyes="open", hx=-2, pdx=-1.2, cheek=1, lw=60, rw=60), 0.7),
        (dict(eyes="open", hx=2, pdx=1.2, cheek=1, lw=60, rw=60), 0.7),
        (dict(eyes="happy", cheek=1, beak=1, lw=100, rw=100), 0.5),
    ],
    "knock": [       # gõ cửa
        (dict(eyes="open", hy=2, rw=95, lw=22, squash=0.3), 0.11),
        (dict(eyes="open", hy=0, rw=60, lw=22), 0.11),
    ],
    "kick": [        # đá bóng
        (dict(rf=(3, -3), lw=70, rw=30, eyes="happy", beak=1, hx=1, cheek=1, squash=-0.4), 0.2),
    ],
    # ---- bám tường (khung vẽ cho trường hợp tường nằm bên PHẢI pet; bên trái thì lật ngang) ----
    "climb": [
        (dict(rw=170, lw=30, hx=1.5, pdx=1.0, pdy=-1.0, lf=(0, -2), by=0), 0.16),
        (dict(rw=140, lw=60, hx=1.5, pdx=1.0, pdy=-1.0, by=-1), 0.16),
        (dict(rw=120, lw=40, hx=1.5, pdx=1.0, pdy=-1.0, rf=(0, -2), by=0), 0.16),
        (dict(rw=150, lw=70, hx=1.5, pdx=1.0, pdy=-1.0, by=-1), 0.16),
    ],
    "cling": [
        (dict(rw=160, lw=30, hx=1.5, pdx=1.0, pdy=-1.0, lf=(0, -1)), 0.8),
        (dict(rw=160, lw=30, hx=1.5, pdx=1.0, pdy=-1.0, lf=(0, -1), hy=1), 0.8),
    ],
    # ---- động tác mới ----
    "surprised": [   # giật mình: mắt to, cánh giơ lên, run run
        (dict(eyes="wide", beak=2, lw=135, rw=135, squash=-1.2, hx=-1, lf=(-1, -2), rf=(1, -2)), 0.07),
        (dict(eyes="wide", beak=2, lw=135, rw=135, squash=-1.2, hx=1, lf=(-1, -2), rf=(1, -2)), 0.07),
    ],
    "angry": [       # giận: lông mày xụ, run bần bật, cánh siết chặt
        (dict(eyes="angry", beak=0, lw=14, rw=14, squash=0.5, hy=1, hx=-1), 0.06),
        (dict(eyes="angry", beak=0, lw=14, rw=14, squash=0.5, hy=1, hx=1), 0.06),
    ],
    "dance": [       # nhảy múa: lắc cánh và chân luân phiên
        (dict(eyes="happy", beak=1, cheek=1, lw=105, rw=40, by=-1, hx=-1, lf=(0, -2)), 0.16),
        (dict(eyes="happy", beak=1, cheek=1, lw=70, rw=70, by=0), 0.16),
        (dict(eyes="happy", beak=1, cheek=1, lw=40, rw=105, by=-1, hx=1, rf=(0, -2)), 0.16),
        (dict(eyes="happy", beak=1, cheek=1, lw=70, rw=70, by=0), 0.16),
    ],
    "peck": [        # mổ mổ (bắt con trỏ)
        (dict(eyes="open", beak=2, hy=3, lw=30, rw=30, squash=0.4), 0.10),
        (dict(eyes="open", beak=0, hy=0, lw=22, rw=22), 0.10),
    ],
    "twirl": [       # xoay người (giả lập bằng cách quay mặt qua lại)
        (dict(eyes="open", hx=-4, pdx=-1.5, lw=95, rw=95, squash=-0.6), 0.09),
        (dict(eyes="blink", hx=0, lw=110, rw=110, squash=-1.0), 0.09),
        (dict(eyes="open", hx=4, pdx=1.5, lw=95, rw=95, squash=-0.6), 0.09),
        (dict(eyes="blink", hx=0, lw=110, rw=110, squash=-1.0), 0.09),
    ],
    "laugh": [       # cười ha hả
        (dict(eyes="happy", beak=3, hy=2, cheek=1, lw=45, rw=45, squash=0.3), 0.12),
        (dict(eyes="happy", beak=2, hy=0.5, cheek=1, lw=32, rw=32), 0.12),
    ],
    "slide": [(dict(slide=1, eyes="open", cheek=1), 0.16), (dict(slide=1, eyes="open", by=-0.6, squash=0.6, cheek=1), 0.16)],      # nằm sấp trượt băng (chỉ cánh cụt)
    "curl": [(dict(curl=1), 0.5)],      # cuộn tròn thành quả bóng (khi lăn, pet.py xoay khung này)
    "think": [       # nghĩ ngợi: nhìn lên, một cánh chống cằm
        (dict(eyes="open", pdx=1.5, pdy=-1.2, hx=1.5, rw=70, lw=22), 0.7),
        (dict(eyes="open", pdx=1.5, pdy=-1.2, hx=1.5, hy=1, rw=72, lw=22), 0.7),
    ],
}


def build_all(fat_extra=0.0, default_eyes="open"):
    """-> {tên: [(ndarray RGBA, ndarray RGBA nháy mắt, thời gian), ...]}. fat_extra: độ béo cộng thêm cho mọi khung.
    default_eyes: kiểu mắt cho các khung không chỉ định mắt ("angry" = lúc nào cũng cau có)."""
    out = {}
    for name, frames in ANIMS.items():
        if name in ("curl", "tuck"):                                  # chỉ heo biết cuộn tròn rồi lăn
            continue
        lst = []
        for kw, dur in frames:
            kw = dict(kw, fat=kw.get("fat", 0.0) + fat_extra)
            explicit = "eyes" in kw
            a = draw(**dict(kw, eyes=kw["eyes"] if explicit else default_eyes))
            b = draw(blink=True, **dict(kw, eyes=kw["eyes"] if explicit else "open"))
            lst.append((a, b, dur))
        out[name] = lst
    return out


if __name__ == "__main__":
    from PIL import Image
    root = Path(__file__).resolve().parent
    anims = build_all()
    scale = 4
    cols = max(len(v) for v in anims.values())
    sheet = Image.new("RGBA", (cols * W * scale + 120, len(anims) * H * scale), (92, 132, 190, 255))
    from PIL import ImageDraw
    d = ImageDraw.Draw(sheet)
    for r, (name, frames) in enumerate(anims.items()):
        d.text((4, r * H * scale + 6), name, fill=(255, 255, 255, 255))
        for c, (a, _, _) in enumerate(frames):
            im = Image.fromarray(a, "RGBA").resize((W * scale, H * scale), Image.NEAREST)
            sheet.alpha_composite(im, (120 + c * W * scale, r * H * scale))
    (root / "data").mkdir(exist_ok=True)
    sheet.save(root / "data" / "sheet.png")
    print("saved", sheet.size)

