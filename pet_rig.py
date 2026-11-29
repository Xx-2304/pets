"""Dựng khung hình cho Cú và Bạch Tuộc từ các LỚP đã tách (xem rig_build.py): thân, cánh/tay, chân/xúc tu, má hồng.

Mỗi chi là một "chuỗi cong": xoay quanh khớp, giãn theo trục rồi uốn theo ba đoạn cung tròn. Điểm ảnh của khung được tính
ngược (từ khung hình về ảnh mẫu độ phân giải cao), nên mép chi sắc nét và không rách khi xoay hay uốn.
Cử chỉ từng loài nằm ở rig_poses.py; thân (nghiêng, nhún, gật đầu, há mỏ) giữ cách biến dạng của bản cũ.
"""
import math

import numpy as np
from PIL import Image, ImageDraw
from PyQt5 import QtGui

import rig_build
import rig_poses

K = 3                                           # độ phân giải ảnh nguồn so với ảnh hiển thị
IDLE_LIKE = ("idle", "look_l", "look_r")        # đứng yên: giữ nguyên ảnh mẫu, không co giãn ngang
GROUNDED = ("walk", "run", "idle", "look_l", "look_r")      # hạ cả hình xuống để chân luôn chạm mặt đất
EYE_VARIANT = ("open", "blink", "left", "right")
EYE_ROW = {"owl": .385, "octopus": .49}          # độ cao của hai mắt trên ảnh mẫu (0 = đỉnh, 1 = đáy)
OCT_MOUTH_SRC = .665                             # độ cao miệng "v" trong ảnh mẫu bạch tuộc
OCT_MOUTH_SHIFT = .038                           # nâng miệng bạch tuộc lên cao hơn ảnh mẫu (tỉ lệ chiều cao ô ảnh)
MOUTH_ROW = {"owl": .56, "octopus": OCT_MOUTH_SRC - OCT_MOUTH_SHIFT}        # độ cao của dưới mỏ (cú) / miệng (bạch tuộc) trên ảnh mẫu
EYE_BLACK = (26, 22, 30, 255)
EDGE_DARK = {"owl": (56, 28, 14), "octopus": (92, 44, 128)}    # màu viền tối của từng loài (bạch tuộc: tím nhạt hơn màu gốc (52,16,82) để viền không nặng)
OCT_OUTLINE_SRC = (52, 16, 82)                                  # màu viền gốc trong hình vẽ bạch tuộc, được đổi sang EDGE_DARK khi nạp lớp
HEAD_NARROW = {"octopus": 0.04}                                 # thu hẹp nhẹ phần đầu (nửa trên): đầu đỡ bè nhưng thân, tay giữ nguyên bề ngang
ASPECT = {"octopus": 1.03, "owl": 1.024}                                   # sprite cao hơn ảnh mẫu một chút (giữ bề ngang)
OWL_SHOULDER_V = .473                                          # độ cao vai cú trên ô ảnh mẫu (các giai đoạn cánh bám theo vai khi đầu nghiêng / cúi)
_CACHE = {}


def _octopus_palette(layers):
    """Bảng màu chung của bạch tuộc: gom màu của thân, tay và cụm xúc tu dưới (median cut, ~20 màu)."""
    if "octopus_palette" not in _CACHE:
        parts = [layers[n][layers[n][..., 3] >= 128][:, :3] for n in ("arm_l", "tentacle_l")]
        src = np.concatenate(parts)
        qimg = Image.fromarray(src.reshape(-1, 1, 3), "RGB").quantize(18, method=Image.MEDIANCUT)
        pal = np.array(qimg.getpalette()[:54], np.int32).reshape(-1, 3)
        # giữ chấm sáng lấp lánh (ít điểm nên median cut gộp mất) và màu viền
        _CACHE["octopus_palette"] = np.vstack([pal, [[252, 236, 252], list(OCT_OUTLINE_SRC)]])
    return _CACHE["octopus_palette"]


def _erode(mask, n):
    for _ in range(n):
        mask = mask & _shift(mask, 1, 0) & _shift(mask, -1, 0) & _shift(mask, 0, 1) & _shift(mask, 0, -1)
    return mask


def _dilate(mask, n):
    for _ in range(n):
        mask = mask | _shift(mask, 1, 0) | _shift(mask, -1, 0) | _shift(mask, 0, 1) | _shift(mask, 0, -1)
    return mask


def _octopus_face(a, wk, hk):
    """Mặt bạch tuộc gọn hơn ảnh mẫu: xoá các chấm tím nhỏ quanh miệng (nhìn như bộ râu) và nâng miệng "v" lên cao một chút."""
    yy, xx = np.mgrid[0:hk, 0:wk]
    r, g, b = (a[..., i].astype(int) for i in range(3))
    solid = a[..., 3] > 0
    box = (np.abs(xx / wk - .5) < .14) & (yy / hk > .455) & (yy / hk < .715)
    face = np.median(a[int(.575 * hk):int(.605 * hk), int(.47 * wk):int(.53 * wk), :3].reshape(-1, 3), axis=0).astype(int)
    dark = solid & (r < 90) & (g < 90) & (b < 100)                           # đồng tử và viền mắt
    near_dark = _dilate(dark, max(3, round(wk / 60)))                        # điểm sáng trong mắt nằm sát đồng tử
    mouth = box & solid & ((r - g) > 55) & ((r - b) > 45) & (g < 150) & ~near_dark
    off = np.abs(r - face[0]) + np.abs(g - face[1]) + np.abs(b - face[2])
    dots = box & solid & ~near_dark & ~mouth & (off > 36)
    grow = max(1, round(wk / 200))
    wipe = _dilate(dots, grow + 1) | _dilate(mouth, grow + 1)
    wipe &= box & solid & ~near_dark
    dy = int(round(OCT_MOUTH_SHIFT * hk))
    rows, cols = np.nonzero(mouth)
    keep = a[rows, cols].copy()
    a[wipe, :3] = face.astype(np.uint8)
    a[rows - dy, cols] = keep                                                # miệng "v" dời lên


def _drop_small_blobs(mask, limit):
    """Bỏ các cụm điểm (liền nhau theo 8 hướng) nhỏ hơn `limit` điểm khỏi mặt nạ."""
    # dựng lại từ "lõi": phần nào của mặt nạ không nối với một điểm lõi (cách mép >= 2 điểm) thì là mảnh nhỏ / mỏng rời -> bỏ. Nhanh hơn nhiều so với đánh nhãn từng cụm.
    core = _erode(mask, 2)
    if not core.any():
        return mask
    rec = core
    for _ in range(80):
        grown = (_dilate(rec, 1) | _shift(_shift(rec, 1, 1), 0, 0)) & mask
        if (grown == rec).all():
            break
        rec = grown | rec
    return rec | (mask & _dilate(rec, 1))


def _palette_of(arr):
    """Các màu có trong một lớp (điểm đặc), dạng mảng (n, 3)."""
    px = arr[arr[..., 3] > 0][:, :3].astype(np.int32)
    code = np.unique((px[:, 0] << 16) | (px[:, 1] << 8) | px[:, 2])
    return np.stack([code >> 16, (code >> 8) & 255, code & 255], axis=1).astype(np.int32)


def _owl_layers(layers, meta, wk, hk):
    """Cú theo ảnh tham khảo của người dùng: các lớp đã là pixel-art sạch (bảng màu cố định, viền, bóng, chấm bụng vẽ sẵn) nên chỉ thu nhỏ
    rồi ép từng điểm về đúng bảng màu của lớp đó, không tạo thêm khối bóng hay đổi màu. Các giai đoạn cánh (`stage_*`) có cỡ riêng
    (cánh vươn ra ngoài ô thân), thu nhỏ cùng hệ số và nhớ vị trí góc trên-trái (toạ độ ô thân đã thu nhỏ) trong meta["stage_pos"]."""
    tw, th = meta["size"]
    kx, ky = wk / tw, hk / th
    out = {}
    for name, arr in layers.items():
        w, h = (max(1, round(arr.shape[1] * kx)), max(1, round(arr.shape[0] * ky))) if name.startswith("stage_") else (wk, hk)
        im = Image.fromarray(arr, "RGBA").convert("RGBa").resize((w, h), Image.LANCZOS).convert("RGBA")
        a = np.asarray(im).copy()
        solid = a[..., 3] >= 128                                  # pixel art: viền luôn nhị phân
        a[~solid] = 0
        a[solid, 3] = 255
        if solid.any():
            pal = _palette_of(arr)
            px = a[solid][:, :3].astype(np.int32)
            a[solid, :3] = pal[((px[:, None, :] - pal[None, :, :]) ** 2).sum(axis=2).argmin(axis=1)].astype(np.uint8)
        out[name] = a
    pos = {e["file"]: (int(round(e["x"] * kx)), int(round(e["y"] * ky)))
           for ent in meta.get("stages", {}).values() for e in ent.values()}
    return out, dict(meta, stage_pos=pos)


def _scaled_layers(species, wk, hk):
    key = (species, wk, hk)
    if key not in _CACHE:
        layers, meta = rig_build.load_layers(species)
        if species == "owl":
            _CACHE[key] = _owl_layers(layers, meta, wk, hk)
            return _CACHE[key]
        out = {}
        for name, arr in layers.items():
            im = Image.fromarray(arr, "RGBA").convert("RGBa").resize((wk, hk), Image.LANCZOS).convert("RGBA")
            a = np.asarray(im).copy()
            solid = a[..., 3] >= 128                                  # pixel art: viền luôn nhị phân
            a[~solid] = 0
            a[solid, 3] = 255
            if species == "octopus":
                # co giãn Lanczos pha trộn màu nên nhoè / nhiễu: ép từng điểm về bảng màu chung của bạch tuộc (~20 màu), rồi đổi viền gốc sang
                # màu viền nhạt hơn
                if name.startswith(("arm", "tentacle")):              # chỉ tay và xúc tu (nhiều sắc độ, dễ nhiễu); thân, mặt, má giữ nguyên màu
                    pal = _octopus_palette(layers)
                    px = a[solid][:, :3].astype(np.int32)
                    a[solid, :3] = pal[((px[:, None, :] - pal[None, :, :]) ** 2).sum(axis=2).argmin(axis=1)].astype(np.uint8)
                near = solid & (np.abs(a[..., :3].astype(int) - np.array(OCT_OUTLINE_SRC)).sum(axis=2) < 60)
                a[near, :3] = EDGE_DARK["octopus"]
                if name.startswith("body"):
                    _octopus_face(a, wk, hk)
            out[name] = a
        _CACHE[key] = (out, meta)
    return _CACHE[key]


def _shift(a, dy, dx):
    """Dịch mảng (không quấn vòng): phần tràn ra ngoài bị bỏ, phần trống điền 0."""
    out = np.zeros_like(a)
    h, w = a.shape[:2]
    out[max(0, dy):h + min(0, dy), max(0, dx):w + min(0, dx)] = a[max(0, -dy):h - max(0, dy), max(0, -dx):w - max(0, dx)]
    return out


def despeckle(patch):
    """Lọc điểm màu lẻ loi trên một chi (xúc tu, tay): điểm nằm giữa các điểm khác mà gần như không có láng giềng cùng màu thì bị
    thay bằng màu trung bình của xung quanh. Khi uốn cong, lấy mẫu lại làm các chi tiết 1 điểm (giác mút, hoạ tiết bóng) vỡ thành
    điểm sáng / tối rời rạc gây nhiễu. Viền ngoài và các nét liền mạch (có láng giềng cùng màu) không bị đụng tới."""
    a = (patch[..., 3] > 0).astype(np.int32)
    rgb = patch[..., :3].astype(np.int32)
    same = np.zeros(a.shape, np.int32)
    total = np.zeros(a.shape, np.int32)
    acc = np.zeros(rgb.shape, np.int32)
    for dy in (-1, 0, 1):
        for dx in (-1, 0, 1):
            if not (dy or dx):
                continue
            nb_a = _shift(a, dy, dx)
            nb_rgb = _shift(rgb, dy, dx)
            same += (nb_a > 0) & (np.abs(rgb - nb_rgb).sum(axis=2) < 70)
            total += nb_a
            acc += nb_rgb * nb_a[..., None]
    bad = (a > 0) & (same <= 1) & (total >= 5)                    # nằm giữa mảng đặc (không phải đầu mút hay viền)
    patch[bad, :3] = (acc[bad] // total[bad][:, None]).astype(np.uint8)
    return patch


def _fill_enclosed(draw, patch):
    """Lỗ khuyết kín trong một chi (vùng trống không thông ra ngoài - lấy mẫu hụt khi uốn / xoay mạnh): tô lại bằng màu trung bình của các
    điểm chi xung quanh (lấn dần từ mép lỗ vào giữa). Trả mặt nạ chi sau khi lấp."""
    h, w = draw.shape
    reach = 14                                                   # lỗ "kín" = cả bốn hướng (trái, phải, trên, dưới) đều gặp chi trong vòng 14 điểm
    cols = np.broadcast_to(np.arange(w)[None, :], (h, w))
    rows = np.broadcast_to(np.arange(h)[:, None], (h, w))
    big = 10 ** 6
    near_l = np.maximum.accumulate(np.where(draw, cols, -big), axis=1)
    near_r = np.minimum.accumulate(np.where(draw, cols, big)[:, ::-1], axis=1)[:, ::-1]
    near_u = np.maximum.accumulate(np.where(draw, rows, -big), axis=0)
    near_d = np.minimum.accumulate(np.where(draw, rows, big)[::-1], axis=0)[::-1]
    holes = (~draw & (cols - near_l <= reach) & (near_r - cols <= reach) & (rows - near_u <= reach) & (near_d - rows <= reach))
    if not holes.any():
        return draw
    filled = draw.copy()
    todo = holes.copy()
    for _ in range(12):
        if not todo.any():
            break
        cnt = np.zeros(draw.shape, np.int32)
        acc = np.zeros(patch.shape[:2] + (3,), np.int32)
        for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            nb = _shift(filled, dy, dx)
            cnt += nb
            acc += _shift(patch[..., :3], dy, dx).astype(np.int32) * nb[..., None]
        now = todo & (cnt > 0)
        if not now.any():
            break
        patch[now, :3] = (acc[now] // cnt[now][:, None]).astype(np.uint8)
        patch[now, 3] = 255
        filled |= now
        todo &= ~now
    return filled


def fill_slits(pixels, passes=3, need=6):
    """Lấp khe hở mảnh (rộng 1 - 2 điểm, thẳng hay chéo) và lỗ khuyết nhỏ trong thân / xúc tu: điểm trống có từ `need` láng giềng (trên 8 hướng)
    đã có màu thì tô bằng màu trung bình của các láng giềng đó. Khe này sinh ra khi xúc tu xoay / uốn nên lấy mẫu hụt vài điểm; chỗ trũng
    thật giữa hai múi (hở ra ngoài, chỉ ~3 - 5 láng giềng) không bị đụng tới."""
    ys, xs = np.nonzero(pixels[..., 3])
    if not len(ys):
        return pixels
    full, pixels = pixels, pixels[max(0, ys.min() - 2):ys.max() + 3, max(0, xs.min() - 2):xs.max() + 3]     # chỉ xử lý vùng chứa hình (view, ghi thẳng vào khung)
    for _ in range(passes):
        al = (pixels[..., 3] > 0).astype(np.int32)
        rgb = pixels[..., :3].astype(np.int32)
        n8 = np.zeros(al.shape, np.int32)
        acc = np.zeros(rgb.shape, np.int32)
        for dy in (-1, 0, 1):
            for dx in (-1, 0, 1):
                if dy or dx:
                    nb = _shift(al, dy, dx)
                    n8 += nb
                    acc += _shift(rgb, dy, dx) * nb[..., None]
        n4 = sum(_shift(al, dy, dx) for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)))
        gap = (al == 0) & ((n8 >= need) | ((n4 >= 3) & (n8 >= need - 1)))     # khe kín, hoặc túi chỉ hở một phía
        if not gap.any():
            break
        pixels[gap, :3] = (acc[gap] // n8[gap][:, None]).astype(np.uint8)
        pixels[gap, 3] = 255
    return full


def clean_pixels(pixels):
    """Quét pixel lỗi trên khung đã dựng: bỏ điểm cô lập (chỉ dính tối đa 1 điểm liền kề) và lấp lỗ 1 px bị bao kín bốn phía
    (do lấy mẫu khi uốn chi) bằng màu trung bình của bốn điểm quanh nó."""
    al0 = (pixels[..., 3] > 0).astype(np.uint8)                   # cụm rời <= 5 điểm, không có gì khác trong vòng 2 điểm (mảnh vụn sau khi uốn / khía lông)
    cnt5 = sum(_shift(al0, dy, dx) for dy in range(-2, 3) for dx in range(-2, 3))
    pixels[(al0 > 0) & (cnt5 <= 5)] = 0
    for _ in range(3):                                            # lặp: bỏ điểm cô lập và cả cụm nhỏ rời (mọi điểm đều dính ít láng giềng)
        al = pixels[..., 3] > 0
        n8 = sum(_shift(al.astype(np.uint8), dy, dx) for dy in (-1, 0, 1) for dx in (-1, 0, 1) if dy or dx)
        tiny = al & (n8 <= 2)
        near_tiny = sum(_shift(tiny.astype(np.uint8), dy, dx) for dy in (-1, 0, 1) for dx in (-1, 0, 1) if dy or dx)
        stray = (tiny & ((n8 - near_tiny) == 0)) | (al & (n8 <= 1))          # cụm nhỏ rời, và gai 1 px bám vào mép
        if not stray.any():
            break
        pixels[stray] = 0
    al = pixels[..., 3] > 0
    n4 = sum(_shift(al.astype(np.uint8), dy, dx) for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)))
    hole = ~al & (n4 == 4)
    if hole.any():
        acc = sum(_shift(pixels[..., :3].astype(np.int32), dy, dx) for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)))
        pixels[hole, :3] = (acc[hole] // 4).astype(np.uint8)
        pixels[hole, 3] = 255
    return pixels


class _Limb:
    """Một chi đã cắt khỏi ảnh: khớp (pivot), trục nghỉ, các giới hạn dọc/ngang theo trục."""

    def __init__(self, name, arr, info, wk, hk, origin=(0, 0)):
        """`origin` = toạ độ (cột, hàng) của gốc ảnh thân trong mảng `arr`: cánh quạt lông vũ vươn xa ngoài khung thân nên được vẽ trên mảng rộng hơn."""
        self.name, self.kind, self.side = name, info["kind"], info["side"]
        self.p0 = np.array([info["pivot"][0] * wk, info["pivot"][1] * hk], float)
        a = np.array(info["axis"], float)
        self.a = a / np.hypot(*a)
        self.n = np.array([-self.a[1], self.a[0]])
        ys, xs = np.nonzero(arr[..., 3])
        self.img = arr[ys.min():ys.max() + 1, xs.min():xs.max() + 1].copy()
        ys, xs = ys - origin[1], xs - origin[0]
        self.x0, self.y0 = int(xs.min()), int(ys.min())
        rel = np.stack([xs + .5 - self.p0[0], ys + .5 - self.p0[1]], 1)
        s, t = rel @ self.a, rel @ self.n
        self.smin, self.smax = float(s.min()), float(s.max())
        self.tmin, self.tmax = float(t.min()), float(t.max())
        self.reach = float(np.hypot(rel[:, 0], rel[:, 1]).max())
        # mép sát thân (điểm gần trục giữa ảnh nhất): cánh thu mảnh lại / nở to ra quanh mép này nên không để lộ khe hở với thân
        near = np.argsort(np.abs(xs + .5 - wk / 2))[:max(20, len(xs) // 20)]
        self.t_in = float(t[near].mean()) if self.kind == "wing" else 0.0
        if self.kind == "wing":                                   # đầu cánh xa nhất (s lớn nhất) ở từng độ lệch ngang: để khía kẽ lông vũ ở rìa
            bins = np.floor(t - self.tmin).astype(int)
            end = np.full(int(bins.max()) + 2, -1e9)
            np.maximum.at(end, bins, s)
            self.end_s = end


def _arc_inverse(q, z0, phi, k, lo, hi):
    """Điểm q (số phức) -> (độ dài dọc cung, độ lệch ngang, hợp lệ) trong một đoạn cung xuất phát tại z0, hướng phi, độ cong k."""
    e0 = complex(math.cos(phi), math.sin(phi))
    if abs(k) < 1e-5:
        w = (q - z0) / e0
        sigma, t = w.real, w.imag
    else:
        c = z0 + 1j * e0 / k
        w = (q - c) / (1j * e0)
        sgn = 1.0 if k > 0 else -1.0
        t = 1.0 / k - sgn * np.abs(w)
        sigma = np.angle(-sgn * w) / k
    return sigma, t, (sigma >= lo) & (sigma <= hi)


class Rig:
    def __init__(self, species, size, baseline, height, fat):
        self.species, self.fat = species, fat
        self.outline_px = 1                                        # bề dày viền vẽ lại quanh tay / xúc tu (px khung hình): mảnh như viền của heo, cánh cụt
        self.cw, self.ch = size
        self.baseline, self.height = baseline, height
        _, meta0 = rig_build.load_layers(species)
        tw, th = meta0["size"]
        self.width = round(tw * height / th / ASPECT.get(species, 1.0))      # ASPECT > 1: sprite cao hơn ảnh mẫu, bề ngang giữ nguyên
        self.hk, self.wk = height * K, self.width * K
        self.layers, self.meta = _scaled_layers(species, self.wk, self.hk)
        self.limbs = {n: _Limb(n, self.layers[n], info, self.wk, self.hk) for n, info in self.meta["limbs"].items()}
        self.z = self.meta["z"]
        self.stage_pos = self.meta.get("stage_pos", {})            # cú: góc trên-trái từng giai đoạn cánh (xem _owl_layers)
        self.cache, self.face_cache = {}, {}
        self._limb_cache, self._warp_cache = {}, {}
        self._yy, self._xx = np.indices((self.ch, self.cw), dtype=np.float32)
        self.gestures = rig_poses.GESTURES[species]
        self.eyes = self._find_eyes()
        body = self.layers["body_open"]
        fy = .37 if species == "owl" else .60                      # chỗ trán / má mịn giữa hai mắt: lấy màu mi mắt và màu xoá mắt
        patch = body[int((fy - .02) * self.hk):int((fy + .02) * self.hk), int(.48 * self.wk):int(.52 * self.wk), :3]
        self.face_color = tuple(int(v) for v in np.median(patch.reshape(-1, 3), axis=0))
        self.lid_line = (76, 48, 28) if species == "owl" else (52, 16, 82)

    def _lid(self, pen, side):
        """Mi mắt rủ xuống che nửa trên mắt (lim dim / buồn ngủ): một mảng màu mặt và một vạch viền mi."""
        cx, cy, hw, hh = self.eyes[side]
        reach = max(hw, hh) * (1.95 if self.species == "owl" else 1.3)        # cú có vòng vàng quanh mắt nên mi phải rộng hơn
        edge = cy - hh * 0.05
        w = max(2, round(max(hw, hh) * .16))
        pen.rectangle((cx - reach, cy - reach * 1.08, cx + reach, edge), fill=self.face_color + (255,))
        pen.rectangle((cx - reach, edge - w * .5, cx + reach, edge + w * .5), fill=self.lid_line + (255,))

    def _closed_eye(self, pen, side, style):
        """Mắt nhắm vẽ sạch bằng một cung cong, thay ô "nhắm mắt" của ảnh mẫu (có viền vuông mờ và vạch lạ quanh mắt): che hẳn mắt cũ
        bằng màu mặt rồi vẽ cung. style: "sleep" = cung "◡" hiền kèm sợi mi (và má hồng cho cú), "blink" = cung mảnh (nháy mắt),
        "happy" = cung "◠" (mắt cười)."""
        cx, cy, hw, hh = self.eyes[side]
        big = max(hw, hh)
        owl = self.species == "owl"
        reach = big * (1.9 if owl else 1.45)
        pen.ellipse((cx - reach, cy - reach * 1.05, cx + reach, cy + reach * 1.05), fill=self.face_color + (255,))
        a = big * 0.9                                                        # vạch ngắn như mắt nhắm của heo và cánh cụt (rộng ~4 ô, dày 1 ô)
        w = max(3, round(big * .24))
        dark = (82, 50, 30, 255) if owl else (58, 24, 70, 255)
        if style == "happy":
            pen.arc((cx - a, cy - a * .95 + a * .5, cx + a, cy + a * .95 + a * .5), 196, 344, fill=dark, width=w)
            return
        pen.arc((cx - a, cy - a * .95, cx + a, cy + a * .95), 24, 156, fill=dark, width=w)

    def _find_eyes(self):
        """Tâm và nửa kích thước (px nguồn) của hai mắt đen trên ảnh mẫu: {-1: (x, y, nửa rộng, nửa cao), 1: ...}."""
        body = self.layers["body_open"]
        r, g, b, a = (body[..., i].astype(int) for i in range(4))
        ys, xs = np.mgrid[0:self.hk, 0:self.wk]
        cv = EYE_ROW[self.species]                                   # chỉ tìm quanh hàng mắt: viền đầu / thân không được lọt vào vùng dò
        zone = (np.abs(ys / self.hk - cv) < .10) & (np.abs(xs / self.wk - .5) > .04) & (np.abs(xs / self.wk - .5) < .24)
        dark = (a > 0) & (r < 70) & (g < 70) & (b < 80) & zone
        if self.species == "owl":                                     # đồng tử cú đen trung tính; viền, đốm lông nâu có r > b nhiều
            dark &= (np.abs(r - b) < 14)
        out = {}
        for side in (-1, 1):
            m = dark & ((xs < self.wk / 2) if side < 0 else (xs >= self.wk / 2))
            if self.species == "owl" and m.any():                  # chỉ lấy ĐỒNG TỬ: cụm liền nhau gần vị trí mắt dự kiến (đốm lông tối ở má không được lọt vào)
                py, px = np.nonzero(m)
                k = np.argmin((px - self.wk * (.5 + side * .145)) ** 2 + (py - self.hk * .385) ** 2)
                grown = np.zeros_like(m)
                grown[py[k], px[k]] = True
                for _ in range(self.hk // 3):
                    nxt = _dilate(grown, 1) & m
                    if (nxt == grown).all():
                        break
                    grown = nxt
                m = grown
            yy, xx = np.nonzero(m)
            if len(yy):
                out[side] = (float(xx.mean()), float(yy.mean()), (xx.max() - xx.min() + 1) / 2, (yy.max() - yy.min() + 1) / 2)
            else:
                out[side] = (self.wk * (.5 + side * .145), self.hk * .49, self.hk * .05, self.hk * .05)
        return out

    def _coin_eye(self, im, pen, side, spin):
        """Mắt đồng xu vàng đang xoay: xu đầy -> hẹp -> mỏng như cạnh xu -> hẹp, kèm tia lấp lánh. Che hẳn mắt đen bên dưới."""
        cx, cy, hw, hh = self.eyes[side]
        base = self.layers["body_open"]
        face = tuple(int(v) for v in np.median(base[int(.58 * self.hk):int(.62 * self.hk), int(.48 * self.wk):int(.52 * self.wk), :3].reshape(-1, 3), axis=0))
        big = max(hw, hh) * 1.38
        pen.ellipse((cx - hw - 3, cy - hh - 3, cx + hw + 3, cy + hh + 3), fill=face + (255,))      # xoá mắt đen
        k = K / 3.0
        rx = max(1.4 * k, big * (1.0, 0.62, 0.26)[spin])
        gold, dark, light, rim = (255, 205, 62, 255), (190, 118, 18, 255), (255, 244, 170, 255), (232, 160, 28, 255)
        w = max(2, round(big * .16))
        pen.ellipse((cx - rx - w, cy - big - w, cx + rx + w, cy + big + w), fill=dark)
        pen.ellipse((cx - rx, cy - big, cx + rx, cy + big), fill=gold)
        if spin == 0:                                                       # mặt xu: gờ viền trong và vệt sáng
            pen.ellipse((cx - rx * .68, cy - big * .68, cx + rx * .68, cy + big * .68), outline=rim, width=max(1, round(big * .12)))
            pen.rectangle((cx - rx * .55, cy - big * .62, cx - rx * .2, cy - big * .35), fill=light)
            pen.rectangle((cx - w / 2, cy - big * .28, cx + w / 2, cy + big * .30), fill=rim)
        elif spin == 1:                                                     # xu nghiêng: có đường gờ giữa
            pen.rectangle((cx - rx * .75, cy - big * .7, cx - rx * .25, cy - big * .38), fill=light)
            pen.rectangle((cx - w / 3, cy - big * .8, cx + w / 3, cy + big * .8), fill=rim)
        else:                                                               # cạnh xu: một vạch vàng sáng
            pen.rectangle((cx - rx, cy - big * .85, cx + rx, cy + big * .85), fill=light)
            pen.rectangle((cx - rx * .2, cy - big * .85, cx + rx * .2, cy + big * .85), fill=rim)
        sx, sy, arm = cx + side * (big + 2 * k * 3), cy - big - 1.5 * k * 3, max(2.5 * k * 3, big * .5)       # tia lấp lánh ngoài mi
        if spin != 1:
            pen.rectangle((sx - arm, sy - w / 2, sx + arm, sy + w / 2), fill=(255, 255, 255, 255))
            pen.rectangle((sx - w / 2, sy - arm, sx + w / 2, sy + arm), fill=(255, 255, 255, 255))
        pen.rectangle((sx - w, sy - w, sx + w, sy + w), fill=light)

    # ---------------------------------------------------------------- biểu cảm (cùng bộ từ vựng với heo và cánh cụt)
    def _dark(self):
        return (82, 50, 30, 255) if self.species == "owl" else (58, 24, 70, 255)

    def _wide_eye(self, pen, side):
        """Mắt tròn to khi ngạc nhiên / sợ: đồng tử đen to có điểm sáng (như heo và cánh cụt)."""
        cx, cy, hw, hh = self.eyes[side]
        pen.ellipse((cx - hw * 1.3, cy - hh * 1.32, cx + hw * 1.3, cy + hh * 1.32), fill=EYE_BLACK)
        pen.rectangle((cx - hw * .15, cy - hh * .9, cx + hw * .4, cy - hh * .4), fill=(255, 255, 255, 255))

    def _x_eye(self, pen, side):
        """Mắt chữ X khi chóng mặt: che hẳn mắt cũ bằng màu mặt (nếu không nét X chìm vào đồng tử đen) rồi vẽ X."""
        cx, cy, hw, hh = self.eyes[side]
        big = max(hw, hh)
        reach = big * (1.9 if self.species == "owl" else 1.45)
        pen.ellipse((cx - reach, cy - reach * 1.05, cx + reach, cy + reach * 1.05), fill=self.face_color + (255,))
        a = big * .85
        w = max(3, round(big * .28))
        for sl in (-1, 1):
            pen.line((cx - a, cy - sl * a, cx + a, cy + sl * a), fill=self._dark(), width=w)

    def _brow(self, pen, side, mood):
        """Lông mày: buồn = đầu mày phía trong nhướn lên; giận = mi trên cắt chéo xuống phía trong kèm nét mày đậm."""
        cx, cy, hw, hh = self.eyes[side]
        big = max(hw, hh)
        w = max(3, round(big * .26))
        outer, inner = cx + side * big * 1.5, cx - side * big * 1.5
        if mood == "sad" and self.species == "owl":                          # cú không có lông mày: buồn chỉ có mắt long lanh và giọt lệ
            return
        if mood == "sad":
            pen.line((cx + side * big * 1.15, cy - big * 1.55, cx - side * big * 1.0, cy - big * 2.25), fill=self._dark(), width=w)
            return
        reach = big * (1.95 if self.species == "owl" else 1.5)
        top = cy - reach * 1.2
        lid = [(outer, top), (inner, top), (inner, cy - big * .15), (outer, cy - big * 1.15)]     # mi che nửa trên phía trong
        pen.polygon(lid, fill=self.face_color + (255,))
        if self.species != "owl":                                         # cú giận chỉ bằng mi cắt chéo, không vẽ nét lông mày
            pen.line((outer, cy - big * 1.2, inner, cy - big * .25), fill=self._dark(), width=w + 1)

    def _cute_eye(self, pen, side, index, wide=False):
        """Mắt cú theo ảnh tham khảo: viền hổ phách có nấc cam, đồng tử đen lớn, điểm sáng trắng góc trên-trái. Nhìn thẳng thì giữ nguyên mắt của
        ảnh; liếc trái / phải thì lấp đồng tử cũ bằng màu hổ phách rồi vẽ đồng tử dịch ngang; mắt tròn (ngạc nhiên) thì đồng tử nở to hơn."""
        cx, cy, hw, hh = self.eyes[side]
        shift = {2: -1, 3: 1}.get(index, 0)
        if not shift and not wide:
            return
        pen.rectangle((cx - hw - 1, cy - hh - 1, cx + hw + 1, cy + hh + 1), fill=(250, 190, 44, 255))
        k = 1.12 if wide else 1.0
        px = cx + shift * hw * 0.30
        pen.rectangle((px - hw * k, cy - hh * k, px + hw * k, cy + hh * k), fill=(26, 26, 26, 255))
        pen.rectangle((px - hw * .6, cy - hh * .85, px - hw * .1, cy - hh * .45), fill=(252, 252, 252, 255))
    def _tear(self, pen, side):
        cx, cy, hw, hh = self.eyes[side]
        big = max(hw, hh)
        pen.ellipse((cx - big * .25, cy + big * 1.2, cx + big * .45, cy + big * 2.4), fill=(130, 200, 255, 255))

    def _blush(self, pen, side, cheek):
        """Má hồng (heo và cánh cụt lúc nào cũng có; ảnh mẫu của cú không có nên thêm); cheek = má phồng to hơn khi vui."""
        cx, cy, hw, hh = self.eyes[side]
        big = max(hw, hh)
        k = 1.25 if cheek else 1.0
        bx, by = cx + side * big * 1.5, cy + big * 1.95
        pen.ellipse((bx - big * .95 * k, by - big * .5 * k, bx + big * .95 * k, by + big * .5 * k), fill=(240, 150, 128, 255))

    def _mouth(self, pen, beak):
        """Há mỏ / miệng khi ăn, cười, ngạc nhiên: lòng miệng đỏ sẫm (và lưỡi hồng khi há to) như heo và cánh cụt."""
        u = self.wk / 42.0
        cx = self.wk / 2
        if self.species == "owl":                                           # cú chỉ có mỏ, không có miệng: há mỏ do bộ dựng hình làm (hàm dưới hạ nhẹ)
            return
        else:
            pen.rectangle((cx - 2.3 * u, self.hk * MOUTH_ROW["octopus"] - 1.1 * u, cx + 2.3 * u, self.hk * MOUTH_ROW["octopus"] + 1.7 * u),
                          fill=self.face_color + (255,))                    # xoá nét miệng "v" nhỏ của ảnh mẫu
            ry = (0.55 + 0.5 * beak) * u
            cy = self.hk * MOUTH_ROW["octopus"] + ry * .3
        rx = (0.9 + 0.4 * beak) * u
        pen.ellipse((cx - rx, cy - ry, cx + rx, cy + ry), fill=(146, 30, 32, 255))
        if beak >= 3:
            pen.ellipse((cx - rx * .6, cy + ry * .1, cx + rx * .6, cy + ry * .85), fill=(240, 110, 130, 255))

    def _hot(self, arr):
        """Mặt đỏ ửng khi ăn cay: pha màu đỏ vào vùng mặt sáng (không đụng mắt, mỏ)."""
        owl = self.species == "owl"
        cy_f, rx, ry = (.45, .27, .20) if owl else (.60, .27, .17)
        ys, xs = np.mgrid[0:self.hk, 0:self.wk]
        region = (((xs / self.wk - .5) / rx) ** 2 + ((ys / self.hk - cy_f) / ry) ** 2) <= 1.0
        a = arr[..., 3] > 0
        light = a & (arr[..., 2] > 120) & (.30 * arr[..., 0] + .59 * arr[..., 1] + .11 * arr[..., 2] > 185)
        m = region & light
        arr[m, :3] = (0.45 * arr[m, :3] + 0.55 * np.array([255, 140, 128])).astype(np.uint8)

    def _face(self, index, pose, closed):
        eyes = pose.get("eyes", "open")
        style = None                                                # mắt nhắm: luôn vẽ lại bằng cung cong sạch
        if closed:
            style = "happy" if eyes == "happy" else "sleep" if eyes == "sleep" else "blink"
        beak, hot, tear, cheek = int(pose.get("beak", 0)), bool(pose.get("hot")), bool(pose.get("tear")), bool(pose.get("cheek"))
        owl = self.species == "owl"
        special = (owl or eyes in ("dizzy", "coin", "sad", "wink", "angry", "half", "wide") or tear or style is not None
                   or beak > 0 or hot)
        base = self.layers["body_" + EYE_VARIANT[index]]
        if not special:
            return base
        key = (index, eyes, tear, closed, pose.get("spin", 0) if eyes == "coin" else 0, beak, hot, cheek)
        if key not in self.face_cache:
            im = Image.fromarray(base, "RGBA")
            pen = ImageDraw.Draw(im)
            for side in (-1, 1):
                if owl and not style and eyes not in ("coin", "dizzy", "half") and not (eyes == "wink" and side == 1):
                    self._cute_eye(pen, side, index, wide=(eyes == "wide"))
                if style:
                    self._closed_eye(pen, side, style)
                elif eyes == "coin":
                    self._coin_eye(im, pen, side, int(pose.get("spin", 0)) % 3)
                elif eyes == "half":
                    self._lid(pen, side)
                elif eyes == "wide":
                    if not owl:
                        self._wide_eye(pen, side)
                elif eyes == "dizzy":
                    self._x_eye(pen, side)
                elif eyes == "wink" and side == 1:
                    self._closed_eye(pen, side, "blink")
                elif eyes in ("sad", "angry"):
                    self._brow(pen, side, eyes)
                if tear and side == 1 and not style:
                    self._tear(pen, side)
                if owl and (cheek or style):                          # ảnh tham khảo của cú không có má hồng: chỉ ửng khi vui hoặc nhắm mắt
                    self._blush(pen, side, cheek)
            if beak > 0:
                self._mouth(pen, beak)
            arr = np.asarray(im).copy()
            if owl and not style and eyes not in ("coin", "dizzy", "half"):                           # mắt vẽ lại không được cắt mất mỏ: khôi phục các điểm mỏ (cam) của ảnh mẫu ở giữa mặt
                c0, c1 = int(self.wk / 2 - 14), int(self.wk / 2 + 14)
                r0, r1 = int(self.hk * .36), int(self.hk * .62)
                seg, orig = arr[r0:r1, c0:c1], base[r0:r1, c0:c1]
                beak_px = (orig[..., 3] > 0) & (orig[..., 0] > 225) & (orig[..., 1] > 110) & (orig[..., 1] < 205) & (orig[..., 2] < 90)
                seg[beak_px] = orig[beak_px]
            if hot:
                self._hot(arr)
            self.face_cache[key] = arr
        return self.face_cache[key]

    # ---------------------------------------------------------------- một chi
    def _draw_limb(self, pixels, limb, p, geo):
        lkey = (limb.name, p["theta"], p["dx"], p["dy"], p["stretch"], p["widen"],
                p.get("taper", 0.0), tuple(p["bends"]), geo)
        cached = self._limb_cache.get(lkey)
        if cached is not None:
            if cached is not False:
                y0, y1, x0, x1, draw, vals = cached
                pixels[y0:y1, x0:x1][draw] = vals
            return
        sx, sy, by, hx, hy = geo
        wk, hk = self.wk, self.hk
        pv = limb.p0[1] / hk
        head = rig_poses.clamp((.80 - pv) / .42, 0.0, 1.0)         # vai di chuyển theo độ nghiêng của thân
        z0 = limb.p0 + np.array([p["dx"] * wk + head * hx / 55 * wk, p["dy"] * hk + head * hy / 55 * hk])
        stretch, widen = p["stretch"], p["widen"]
        reach = limb.reach * max(1.0, stretch) * 1.15 + 4
        cx = self.cw / 2 + (z0[0] / wk - .5) * sx * self.width
        cy = self.baseline + self.height * (by / 40 + (z0[1] / hk - 1) * sy)
        rx, ry = reach * sx * self.width / wk + 2, reach * sy * self.height / hk + 2
        x0, x1 = max(0, int(cx - rx)), min(self.cw, int(cx + rx) + 1)
        y0, y1 = max(0, int(cy - ry)), min(self.ch, int(cy + ry) + 1)
        if x1 <= x0 or y1 <= y0:
            self._limb_cache[lkey] = False
            return
        yy, xx = np.mgrid[y0:y1, x0:x1].astype(np.float64)
        u = (xx + .5 - self.cw / 2) / self.width / sx
        v = 1 + ((yy + .5 - self.baseline) / self.height - by / 40) / sy
        q = (u + .5) * wk + 1j * (v * hk)
        side = limb.side
        phi = math.atan2(limb.a[1], limb.a[0]) - side * math.radians(p["theta"])
        m_seg = len(p["bends"])
        ell = max(limb.smax, 1.0) * stretch / m_seg
        z = complex(z0[0], z0[1])
        s_acc = np.full(q.shape, np.nan)
        t_acc = np.full(q.shape, np.nan)
        off = 0.0
        a_t = limb.t_in
        t_lo, t_hi = a_t + (limb.tmin - a_t) * widen - 2, a_t + (limb.tmax - a_t) * widen + 2
        for m, beta in enumerate(p["bends"]):
            dphi = -side * beta
            k = dphi / ell
            lo = (min(limb.smin, 0.0) - 2) if m == 0 else 0.0
            hi = ell if m < m_seg - 1 else ell + 3
            sigma, t, ok = _arc_inverse(q, z, phi, k, lo, hi)
            ok &= (t >= t_lo) & (t <= t_hi)
            s_acc[ok] = off + sigma[ok]
            t_acc[ok] = t[ok]
            e0 = complex(math.cos(phi), math.sin(phi))
            z = z + (e0 * ell if abs(k) < 1e-5 else e0 * (complex(math.cos(dphi), math.sin(dphi)) - 1) / (1j * k))
            phi += dphi
            off += ell
        have = ~np.isnan(s_acc)
        s_src = np.where(s_acc > 0, s_acc / stretch, s_acc)
        taper = p.get("taper", 0.0)                                      # thon dần về đầu mút (xúc tu): bề ngang giảm theo chiều dài
        if taper:
            frac = np.clip(np.nan_to_num(s_acc) / max(ell * m_seg, 1.0), 0.0, 1.0)
            t_src = a_t + (t_acc - a_t) / (widen * (1.0 - taper * frac ** 1.3))
        else:
            t_src = a_t + (t_acc - a_t) / widen
        px = limb.p0[0] + s_src * limb.a[0] + t_src * limb.n[0]
        py = limb.p0[1] + s_src * limb.a[1] + t_src * limb.n[1]
        ix = np.floor(np.nan_to_num(px)).astype(int) - limb.x0
        iy = np.floor(np.nan_to_num(py)).astype(int) - limb.y0
        h_i, w_i = limb.img.shape[:2]
        inside = have & (ix >= 0) & (ix < w_i) & (iy >= 0) & (iy < h_i)
        col = limb.img[iy.clip(0, h_i - 1), ix.clip(0, w_i - 1)]
        draw = inside & (col[..., 3] > 0)
        if limb.kind != "foot":                                      # cánh, tay và xúc tu mềm: lọc điểm màu lẻ loi sinh ra khi uốn cong
            for _ in range(2):                                       # cắt gai: điểm mép chỉ nối với 1 điểm khác (đầu lông cánh, rìa xúc tu lởm chởm)
                n4 = _shift(draw, 1, 0).astype(int) + _shift(draw, -1, 0) + _shift(draw, 0, 1) + _shift(draw, 0, -1)
                draw = draw & (n4 >= 2)
            patch = np.zeros((y1 - y0, x1 - x0, 4), np.uint8)
            patch[draw] = col[draw]
            # lấp khuyết: điểm trống có >= 3 láng giềng 4 hướng thuộc chi được tô bằng màu trung bình của chúng (mép liền mạch)
            nb = [(_shift(draw, 1, 0), _shift(patch[..., :3], 1, 0)), (_shift(draw, -1, 0), _shift(patch[..., :3], -1, 0)),
                  (_shift(draw, 0, 1), _shift(patch[..., :3], 0, 1)), (_shift(draw, 0, -1), _shift(patch[..., :3], 0, -1))]
            n4 = sum(d.astype(int) for d, _ in nb)
            notch = ~draw & (n4 >= 3)
            if notch.any():
                acc = sum(c.astype(int) * d[..., None] for d, c in nb)
                patch[notch, :3] = (acc[notch] // n4[notch][:, None]).astype(np.uint8)
                patch[notch, 3] = 255
                draw = draw | notch
            if limb.kind != "wing":                                  # xúc tu / tay: lấp lỗ khuyết kín bên trong
                draw = _fill_enclosed(draw, patch)
            else:                                                    # cánh: bỏ mảnh vụn rời sau khi khía / uốn
                draw = _drop_small_blobs(draw, 10)
                patch[~draw] = 0
            despeckle(patch)
            if True:                                             # viền lại nét: mép tay / xúc tu / cánh liền mạch một màu tối sau khi uốn cong
                inner = draw.copy()
                for _ in range(1 if limb.kind == "wing" else self.outline_px):     # cánh: viền mảnh 1px cho sắc mà không đậm
                    inner &= _shift(inner, 1, 0) & _shift(inner, -1, 0) & _shift(inner, 0, 1) & _shift(inner, 0, -1)
                patch[draw & ~inner, :3] = EDGE_DARK[self.species]
            vals = patch[draw]
        else:
            vals = col[draw]
        self._limb_cache[lkey] = (y0, y1, x0, x1, draw, vals)
        pixels[y0:y1, x0:x1][draw] = vals

    def _draw_stage(self, pixels, key, side, geo):
        """Cánh cú ở một GIAI ĐOẠN xoè (ảnh tham khảo đã cắt, xem tools/owl_art.py): dán nguyên mảnh cánh của giai đoạn `key` (bên `side`)
        lên khung, bám theo thân (nhún, cúi, nghiêng đầu) như một chi bình thường nhưng không xoay / uốn. Trả False nếu thiếu mảnh."""
        name = f"stage_{key}_{side}"
        arr = self.layers.get(name)
        if arr is None or name not in self.stage_pos:
            return False
        ox, oy = self.stage_pos[name]
        sx, sy, by, hx, hy = geo
        head = rig_poses.clamp((.80 - OWL_SHOULDER_V) / .42, 0.0, 1.0)
        yy, xx = self._yy, self._xx
        u = (xx + .5 - self.cw / 2) / self.width / sx
        v = 1 + ((yy + .5 - self.baseline) / self.height - by / 40) / sy
        qx = (u + .5) * self.wk - head * hx / 55 * self.wk              # toạ độ trong ô thân đã thu nhỏ, trừ độ dời của vai
        qy = v * self.hk - head * hy / 55 * self.hk
        ix = np.floor(qx).astype(int) - ox
        iy = np.floor(qy).astype(int) - oy
        h_i, w_i = arr.shape[:2]
        inside = (ix >= 0) & (ix < w_i) & (iy >= 0) & (iy < h_i)
        col = arr[iy.clip(0, h_i - 1), ix.clip(0, w_i - 1)]
        draw = inside & (col[..., 3] > 0)
        pixels[draw] = col[draw]
        return True

    # ---------------------------------------------------------------- một khung
    def render(self, name, pose, index, closed, idx, count, prev):
        cw, ch = self.cw, self.ch
        fat = self.fat + pose.get("fat", 0)
        sit = 1.0 if pose.get("sit") else 0.0
        squash = pose.get("squash", 0.0)
        sy = 1 - .105 * sit - .030 * squash                         # ngồi / nén nhẹ hơn trước để không bị bẹt: cao ~90% lúc đứng như heo, cánh cụt
        sx = 1.0 if name in IDLE_LIKE else 1 + .025 * sit + .010 * squash + .013 * fat
        by, hx, hy = pose.get("by", 0.0), pose.get("hx", 0.0), pose.get("hy", 0.0)
        if pose.get("eyes") == "sleep":
            hy *= .38                                               # ngủ gục đầu vừa phải: đầu hạ nhiều làm thân bị ép lún xuống
        geo = (sx, sy, by, hx, hy)
        tilt = pose.get("tilt", 0.0)                                   # nghiêng đầu: phần đầu trượt ngang, càng cao càng nhiều
        beak = pose.get("beak", 0)
        wkey = (geo, tilt, beak)
        warp = self._warp_cache.get(wkey)
        if warp is None:
            yy, xx = self._yy, self._xx
            u = (xx + .5 - cw / 2) / self.width / sx
            v = 1 + ((yy + .5 - self.baseline) / self.height - by / 40) / sy
            head = np.clip((.80 - v) / .42, 0, 1)
            src_x = u - head * hx / 55 - head * tilt * np.maximum(.62 - v, 0) / 13
            narrow = HEAD_NARROW.get(self.species, 0.0)
            if narrow:                                                     # đầu nhỏ lại: lấy mẫu rộng hơn ở nửa trên (trên vai tay), thân dưới giữ nguyên
                src_x = src_x * (1 + narrow * np.clip((.56 - v) / .30, 0, 1))
            src_y = v - head * hy / 55
            mouth_y = .46 if self.species == "owl" else MOUTH_ROW["octopus"] - .005             # há mỏ / miệng cục bộ khi ăn, nói, mổ
            mouth = np.exp(-(u / .082) ** 2 - ((v - mouth_y) / .075) ** 2)
            src_y = src_y - mouth * beak * (v - mouth_y) * .10        # hàm dưới hạ nhẹ; lòng miệng vẽ riêng trên mặt (_mouth)
            ix = np.floor((src_x + .5) * self.wk).astype(int)
            iy = np.floor(src_y * self.hk).astype(int)
            valid = (ix >= 0) & (ix < self.wk) & (iy >= 0) & (iy < self.hk)
            ixc, iyc = ix.clip(0, self.wk - 1), iy.clip(0, self.hk - 1)
            warp = (valid, ixc, iyc)
            self._warp_cache[wkey] = warp
        else:
            valid, ixc, iyc = warp
        pixels = np.zeros((ch, cw, 4), np.uint8)
        limb_pose, behind = self.gestures(name, pose, idx, count, prev)
        staged = set()                                              # cánh đang ở một giai đoạn xoè: nằm SAU thân và chân (như ảnh tham khảo)
        for side in ("l", "r"):
            lp = limb_pose.get(f"wing_{side}")
            if lp and lp.get("stage") and self._draw_stage(pixels, lp["stage"], side, geo):
                staged.add(f"wing_{side}")
        order = [z for z in self.z if z in behind] + [z for z in self.z if z not in behind]
        for part in order:
            if part == "body":
                src = self._face(index, pose, closed)
                col = src[iyc, ixc]
                m = valid & (col[..., 3] > 0)
                pixels[m] = col[m]
            elif part == "blush":
                col = self.layers["blush"][iyc, ixc]
                m = valid & (col[..., 3] > 0)
                pixels[m] = col[m]
            else:
                for side in ("l", "r"):
                    key = f"{part}_{side}"
                    if key in self.limbs and key not in staged:
                        self._draw_limb(pixels, self.limbs[key], limb_pose[key], geo)
        clean_pixels(pixels)
        if self.species == "octopus":                              # xúc tu xoay / uốn hay bị hụt vài điểm: lấp khe và lỗ khuyết nhỏ
            fill_slits(pixels)
        if name in GROUNDED:
            rows = np.flatnonzero(pixels[:, :, 3].any(axis=1))
            if len(rows):
                pixels = np.roll(pixels, self.baseline - 1 - rows[-1], axis=0)
        return pixels

    def pixmap(self, name, pose, blink, idx, count, prev):
        eyes = pose.get("eyes", "open")
        closed = (blink and eyes != "coin") or eyes in ("blink", "happy", "sleep")       # đang nhìn xu thì không nháy mắt
        gaze = pose.get("pdx", 0)
        index = 1 if closed else 2 if gaze < 0 else 3 if gaze > 0 else 0
        key = (name, repr(pose), index, closed, idx)
        if key not in self.cache:
            pixels = self.render(name, pose, index, closed, idx, count, prev)
            buf = pixels.tobytes()
            image = QtGui.QImage(buf, self.cw, self.ch, self.cw * 4, QtGui.QImage.Format_RGBA8888)
            self.cache[key] = QtGui.QPixmap.fromImage(image)
        return self.cache[key]


def build_reference_frames(path, species, animations, frame_names, size, baseline, height, fat):
    """Dựng toàn bộ động tác của Cú / Bạch Tuộc: {tên: [(ảnh, ảnh nháy mắt, thời gian), ...]}."""
    rig = Rig(species, size, baseline, height, fat)
    out = {}
    try:
        for name in frame_names:
            poses = animations[name]
            n = len(poses)
            frames = []
            for i, (pose, duration) in enumerate(poses):
                prev = poses[(i - 1) % n][0]
                frames.append((rig.pixmap(name, pose, False, i, n, prev), rig.pixmap(name, pose, True, i, n, prev), duration))
            out[name] = frames
    finally:
        _CACHE.clear()
    return out
