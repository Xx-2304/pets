"""Dựng nghệ thuật Cú từ các ảnh tham khảo của người dùng (tools/owl_refs/ref10..19.png).

* ref10 là dáng đứng yên: dựng thành ô ảnh mẫu `assets/owl-idle-reference.png` (4 ô giống nhau: mắt được vẽ lại lúc chạy).
* ref13, 18, 12, 16, 11, 14, 17 là các GIAI ĐOẠN xoè cánh (từ khép nhẹ tới giương cao). Mỗi ảnh được căn về cùng cỡ với dáng đứng yên
  (theo vị trí hai mắt rồi tinh chỉnh theo hình đầu), bỏ hiệu ứng xanh / lá rơi / thân, giữ lại đúng hai cánh. Kết quả nằm ở
  `assets/rig/owl/stage_<tên>_{l,r}.png` (mảng rộng hơn ô thân) cùng thông tin trong rig.json (`stages`, `stage_canvas`).
* Màu lông được đẩy sang cam hơn (HSV), bụng kem, mắt, mỏ, chân giữ nguyên.

Chạy: `python tools\\owl_art.py` (dựng lại ảnh mẫu + các lớp bộ khung + các giai đoạn cánh). Cần chạy lại sau khi sửa SPECS["owl"].
"""
import colorsys
import json
import sys
from collections import deque
from pathlib import Path

import numpy as np
from PIL import Image, ImageFilter

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
REFS = Path(__file__).resolve().parent / "owl_refs"
TW, TH = 1212, 1100                          # cỡ một ô ảnh mẫu (như ảnh mẫu cũ, nên cỡ pet không đổi)
IDLE = 10
STAGE_REFS = {"13": 13, "18": 18, "12": 12, "16": 16, "11": 11, "14": 14, "17": 17}       # tên giai đoạn -> số ảnh
MX, MY_TOP, MY_BOT = 900, 330, 120           # lề quanh ô thân của mảng cánh (px ở độ phân giải ô ảnh mẫu)
CW, CH = TW + 2 * MX, TH + MY_TOP + MY_BOT
FX = 1.12                                    # nới ngang toàn bộ hình cú (cho mũm mĩm); chiều cao giữ nguyên
N_COLORS = 64
TINT = dict(hue=27.0, hue_mix=0.5, sat_gain=1.15, sat_add=0.03)          # đẩy lông từ nâu sang cam


def load(n):
    """Đọc ảnh tham khảo, lọc trung vị 5x5 để bỏ nhiễu hạt (ảnh gốc không phải pixel-art sạch) mà vẫn giữ cạnh vuông."""
    im = Image.open(REFS / f"ref{n}.png").convert("RGB").filter(ImageFilter.MedianFilter(5))
    return np.asarray(im).astype(np.int32)


def fg_mask(rgb):
    return rgb.max(axis=2) >= 8


def _shift(a, dy, dx):
    out = np.zeros_like(a)
    h, w = a.shape[:2]
    out[max(0, dy):h + min(0, dy), max(0, dx):w + min(0, dx)] = a[max(0, -dy):h - max(0, dy), max(0, -dx):w - max(0, dx)]
    return out


def dilate(m, n):
    for _ in range(n):
        m = m | _shift(m, 1, 0) | _shift(m, -1, 0) | _shift(m, 0, 1) | _shift(m, 0, -1)
    return m


def label(mask):
    """Đánh nhãn thành phần liền nhau (4 hướng). -> (nhãn, {nhãn: số điểm})."""
    h, w = mask.shape
    lab = np.zeros((h, w), np.int32)
    sizes = {}
    n = 0
    for y0, x0 in zip(*np.nonzero(mask)):
        if lab[y0, x0]:
            continue
        n += 1
        q = deque([(y0, x0)])
        lab[y0, x0] = n
        cnt = 0
        while q:
            y, x = q.popleft()
            cnt += 1
            for yy, xx in ((y + 1, x), (y - 1, x), (y, x + 1), (y, x - 1)):
                if 0 <= yy < h and 0 <= xx < w and mask[yy, xx] and not lab[yy, xx]:
                    lab[yy, xx] = n
                    q.append((yy, xx))
        sizes[n] = cnt
    return lab, sizes


def keep_big(mask, frac=0.08, shrink=4):
    """Giữ các cụm điểm lớn (>= frac x cụm lớn nhất): bỏ lá / lông rơi lẻ loi. Gán nhãn trên ảnh thu nhỏ cho nhanh."""
    small = mask[::shrink, ::shrink]
    lab, sizes = label(small)
    if not sizes:
        return mask
    big = max(sizes.values())
    ok = np.zeros(max(sizes) + 1, bool)
    for k, v in sizes.items():
        ok[k] = v >= frac * big
    keep_small = ok[lab] & (lab > 0)
    keep = np.kron(keep_small, np.ones((shrink, shrink), bool))[:mask.shape[0], :mask.shape[1]]
    return mask & keep


# ---------------------------------------------------------------- căn chỉnh các ảnh về dáng đứng yên
def eyes(rgb):
    """Tâm hai mắt (vòng hổ phách) -> (trái, phải) mỗi bên (x, y)."""
    r, g, b = rgb[..., 0], rgb[..., 1], rgb[..., 2]
    fgy = np.nonzero(fg_mask(rgb).any(axis=1))[0]
    top, bot = fgy.min(), fgy.max()
    amber = (r > 235) & (g > 140) & (g < 215) & (b < 75)
    ys, xs = np.nonzero(amber)
    sel = ys < top + 0.62 * (bot - top)
    ys, xs = ys[sel], xs[sel]
    mid = np.median(xs)
    ok = np.abs(xs - mid) > 35                              # bỏ mỏ ở giữa
    xs, ys = xs[ok], ys[ok]
    L, R = xs < mid, xs >= mid
    return (xs[L].mean(), ys[L].mean()), (xs[R].mean(), ys[R].mean())


class Ref:
    """Một ảnh tham khảo + phép biến đổi về hệ toạ độ của ảnh dáng đứng yên (scale, dx, dy)."""

    def __init__(self, n):
        self.n = n
        self.rgb = load(n)
        self.fg = fg_mask(self.rgb)
        el, er = eyes(self.rgb)
        self.eye = ((el[0] + er[0]) / 2, (el[1] + er[1]) / 2)
        self.sep = er[0] - el[0]


IDLE_REF = None


def idle():
    global IDLE_REF
    if IDLE_REF is None:
        IDLE_REF = Ref(IDLE)
        ys, xs = np.nonzero(IDLE_REF.fg)
        IDLE_REF.box = (xs.min(), xs.max(), ys.min(), ys.max())
        IDLE_REF.f = TH / (IDLE_REF.box[3] - IDLE_REF.box[2] + 1)
        IDLE_REF.cx = (IDLE_REF.box[0] + IDLE_REF.box[1]) / 2
    return IDLE_REF


def refine(ref):
    """Tinh chỉnh (scale, dx, dy) của ảnh `ref` sao cho hình đầu khớp hình đầu của dáng đứng yên (độ giống mặt nạ)."""
    i0 = idle()
    s0 = i0.sep / ref.sep
    x0, x1, y0, y1 = i0.box
    wy0, wy1 = y0, int(i0.eye[1] + 30)                          # chỉ xét vùng đầu (trên vai: chưa có cánh)
    wx0, wx1 = int(i0.eye[0] - 290), int(i0.eye[0] + 290)
    ys, xs = np.mgrid[wy0:wy1:3, wx0:wx1:3]
    tmpl = i0.fg[ys, xs]
    H, W = ref.fg.shape

    def score(s, dx, dy):
        px = np.rint(ref.eye[0] + (xs - i0.eye[0] - dx) / s).astype(int)
        py = np.rint(ref.eye[1] + (ys - i0.eye[1] - dy) / s).astype(int)
        ok = (px >= 0) & (px < W) & (py >= 0) & (py < H)
        got = np.zeros(px.shape, bool)
        got[ok] = ref.fg[py[ok], px[ok]]
        return (got == tmpl).mean()

    best = (score(s0, 0, 0), s0, 0, 0)
    for s in np.arange(s0 * 0.93, s0 * 1.07, s0 * 0.005):
        for dy in range(-14, 15, 2):
            for dx in range(-14, 15, 2):
                sc = score(s, dx, dy)
                if sc > best[0]:
                    best = (sc, s, dx, dy)
    sc, s, dx, dy = best
    for dy2 in range(dy - 2, dy + 3):
        for dx2 in range(dx - 2, dx + 3):
            sc2 = score(s, dx2, dy2)
            if sc2 > best[0]:
                best = (sc2, s, dx2, dy2)
    ref.fit = best
    return best


def to_canvas(ref, size, origin, s, dx, dy, mode):
    """Dựng ảnh `ref` (mảng RGB) lên mảng `size` = (rộng, cao) trong hệ toạ độ ô ảnh mẫu cộng lề `origin` = (ox, oy)."""
    i0 = idle()
    f = i0.f
    ox, oy = origin
    ax, ay = 1.0 / (f * FX * s), 1.0 / (f * s)
    cx = ref.eye[0] + (i0.cx - i0.eye[0] - dx - (ox + TW / 2) / (f * FX)) / s
    cy = ref.eye[1] + (i0.box[2] - i0.eye[1] - dy - oy / f) / s
    data = (ax, 0, cx, 0, ay, cy)
    return data


def warp(img, size, data, resample):
    return img.transform(size, Image.AFFINE, data, resample=resample)


# ---------------------------------------------------------------- bảng màu và màu cam
def build_palette(samples, n=N_COLORS):
    """Bảng màu chung (median cut) từ các điểm lông / bụng / mắt... của mọi ảnh."""
    pix = np.concatenate(samples).astype(np.uint8)
    if len(pix) > 600000:
        pix = pix[np.random.default_rng(3).choice(len(pix), 600000, replace=False)]
    im = Image.fromarray(pix.reshape(-1, 1, 3), "RGB")
    q = im.quantize(n, method=Image.MEDIANCUT, dither=Image.NONE)
    pal = np.array(q.getpalette()[:3 * n], np.uint8).reshape(-1, 3)
    return np.vstack([pal, [[24, 22, 22], [255, 255, 255], [48, 29, 16]]]).astype(np.uint8)      # thêm đồng tử đen, điểm sáng trắng, viền tối (median cut hay gộp mất)


def snap(rgb, pal):
    """Mỗi điểm lấy màu gần nhất trong bảng màu (xử lý theo khối để đỡ tốn bộ nhớ)."""
    flat = rgb.reshape(-1, 3).astype(np.int32)
    out = np.empty(len(flat), np.int32)
    p = pal.astype(np.int32)
    for i in range(0, len(flat), 200000):
        d = ((flat[i:i + 200000, None, :] - p[None, :, :]) ** 2).sum(axis=2)
        out[i:i + 200000] = d.argmin(axis=1)
    return pal[out].reshape(rgb.shape).astype(np.uint8)


def tint_color(c):
    """Lông nâu -> cam: chỉ đổi các màu nâu / da bò (tông 10 - 42 độ, độ bão hoà vừa), giữ nguyên kem, vàng hổ phách, cam đậm của mỏ, viền tối."""
    r, g, b = (v / 255.0 for v in c)
    h, s, v = colorsys.rgb_to_hsv(r, g, b)
    hd = h * 360.0
    if 10.0 <= hd <= 42.0 and 0.25 <= s <= 0.76 and 0.22 <= v <= 0.97:
        hd = hd + (TINT["hue"] - hd) * TINT["hue_mix"]
        s = min(0.92, s * TINT["sat_gain"] + TINT["sat_add"])
        r, g, b = colorsys.hsv_to_rgb(hd / 360.0, s, v)
        return tuple(int(round(x * 255)) for x in (r, g, b))
    return tuple(int(x) for x in c)


def tint_palette(pal):
    return np.array([tint_color(c) for c in pal], np.uint8)


# ---------------------------------------------------------------- dựng
def cool_mask(rgb):
    """Hiệu ứng xanh / trắng của ảnh mẫu (b >= r): loại bỏ, nới 2 điểm cho hết quầng viền."""
    r, g, b = rgb[..., 0], rgb[..., 1], rgb[..., 2]
    return dilate((b >= r - 8) & (rgb.max(axis=2) > 30), 2)


def build_reference(pal):
    """Ô ảnh mẫu dáng đứng yên: ref10 căn vào ô TW x TH (cao vừa khít, giữ tỉ lệ, canh giữa)."""
    i0 = idle()
    img = Image.fromarray(i0.rgb.astype(np.uint8), "RGB")
    data = to_canvas(i0, (TW, TH), (0, 0), 1.0, 0.0, 0.0, "idle")
    # ánh xạ ô ảnh mẫu: toạ độ ô = (x - cx) * f + TW/2, (y - y0) * f -> data dựng cho idle với s = 1 (mắt trùng chính nó)
    rgb = np.asarray(warp(img, (TW, TH), data, Image.BICUBIC)).astype(np.int32)
    mask = np.asarray(warp(Image.fromarray((i0.fg * 255).astype(np.uint8), "L"), (TW, TH), data, Image.NEAREST)) > 127
    snapped = tint_palette_apply(rgb, pal)
    out = np.zeros((TH, TW, 4), np.uint8)
    out[..., :3] = snapped
    out[..., 3] = np.where(mask, 255, 0)
    out[~mask] = 0
    return out


def tint_palette_apply(rgb, pal):
    return snap(rgb, tint_palette(pal))


def build_stage(ref, pal, sil):
    """Cánh của một giai đoạn: ảnh `ref` căn về hệ toạ độ ô ảnh mẫu (cộng lề), bỏ hiệu ứng xanh / lá rơi / phần thân (`sil` = hình bóng thân
    + chân của bộ khung trên mảng cánh). Trả (mảng RGBA cỡ CW x CH)."""
    sc, s, dx, dy = refine(ref)
    data = to_canvas(ref, (CW, CH), (MX, MY_TOP), s, dx, dy, "stage")
    src = ref.fg & ~cool_mask(ref.rgb)
    rgb = np.asarray(warp(Image.fromarray(ref.rgb.astype(np.uint8), "RGB"), (CW, CH), data, Image.BICUBIC)).astype(np.int32)
    mask = np.asarray(warp(Image.fromarray((src * 255).astype(np.uint8), "L"), (CW, CH), data, Image.NEAREST)) > 127
    mask &= ~sil
    # vùng đầu: bóng đầu của ảnh giai đoạn lệch vài điểm so với đầu của dáng đứng yên -> bỏ mọi điểm sát đầu ở các hàng trên vai (không có cánh ở đó)
    head_rows = np.zeros_like(mask)
    head_rows[:MY_TOP + int(0.40 * TH)] = True
    mask &= ~(dilate(sil, 12) & head_rows)
    mask = keep_big(mask)
    out = np.zeros((CH, CW, 4), np.uint8)
    out[..., :3] = snap(rgb, tint_palette(pal))
    out[..., 3] = np.where(mask, 255, 0)
    out[~mask] = 0
    print(f"  ảnh {ref.n}: scale {s:.3f} dx {dx} dy {dy} khớp {sc:.3f}")
    return out


def save_stages(pal, refs):
    """Dựng và ghi các giai đoạn cánh vào assets/rig/owl, cập nhật rig.json."""
    import rig_build
    layers, meta = rig_build.load_layers("owl")
    sil_tile = (layers["body_open"][..., 3] > 0) | (layers["foot_l"][..., 3] > 0) | (layers["foot_r"][..., 3] > 0)
    sil = np.zeros((CH, CW), bool)
    sil[MY_TOP:MY_TOP + TH, MX:MX + TW] = sil_tile
    out_dir = ROOT / "assets" / "rig" / "owl"
    for old in out_dir.glob("stage_*.png"):
        old.unlink()
    stages = {}
    for key, ref in refs.items():
        img = build_stage(ref, pal, sil)
        entry = {}
        for side, (c0, c1) in (("l", (0, MX + TW // 2)), ("r", (MX + TW // 2, CW))):
            part = np.zeros_like(img)
            part[:, c0:c1] = img[:, c0:c1]
            ys, xs = np.nonzero(part[..., 3])
            if not len(xs):
                continue
            x0, x1, y0, y1 = xs.min(), xs.max() + 1, ys.min(), ys.max() + 1
            name = f"stage_{key}_{side}"
            Image.fromarray(part[y0:y1, x0:x1], "RGBA").save(out_dir / f"{name}.png", optimize=True)
            entry[side] = dict(file=name, x=int(x0 - MX), y=int(y0 - MY_TOP))          # góc trên-trái trong hệ toạ độ ô thân
        stages[key] = entry
    meta = json.loads((out_dir / "rig.json").read_text(encoding="utf-8"))
    meta["stages"] = stages
    (out_dir / "rig.json").write_text(json.dumps(meta, indent=1), encoding="utf-8")
    return stages


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    i0 = idle()
    refs = {k: Ref(n) for k, n in STAGE_REFS.items()}
    samples = [i0.rgb[i0.fg].reshape(-1, 3)]
    for r in refs.values():
        keep = r.fg & ~cool_mask(r.rgb)
        samples.append(r.rgb[keep].reshape(-1, 3))
    pal = build_palette(samples)
    print("bảng màu:", len(pal), "màu")
    tile = build_reference(pal)
    sheet = Image.new("RGBA", (TW * 4, TH), (0, 0, 0, 0))
    for i in range(4):
        sheet.paste(Image.fromarray(tile, "RGBA"), (i * TW, 0))
    sheet.save(ROOT / "assets" / "owl-idle-reference.png", optimize=True)
    print("đã ghi assets/owl-idle-reference.png")
    import rig_build
    rig_build.save_layers("owl")
    print("đã dựng lại các lớp bộ khung của cú")
    stages = save_stages(pal, refs)
    print("giai đoạn cánh:", ", ".join(stages))
    return pal, refs


if __name__ == "__main__":
    main()

