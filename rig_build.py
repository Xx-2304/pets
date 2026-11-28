"""Tách ảnh mẫu của Cú và Bạch Tuộc thành các LỚP riêng: thân (4 biến thể mắt), cánh/tay, chân/xúc tu...

Mọi lớp là ảnh RGBA cùng kích thước với một ô ảnh mẫu, nên chồng lên nhau là ra đúng ảnh gốc, và có thể mở từng
lớp trong trình vẽ để chỉnh tay. Kết quả nằm ở assets/rig/<loài>/ (kèm rig.json mô tả khớp, trục, thứ tự lớp).
Chạy `python rig_build.py` để dựng lại từ ảnh mẫu (sau khi sửa SPECS hoặc ảnh mẫu); pet_rig.py sẽ tự dựng nếu thiếu file.
Muốn chỉnh tay một lớp: mở PNG trong assets/rig/<loài>/ bằng trình vẽ, giữ nguyên kích thước ảnh rồi lưu lại. Đừng chạy lại
rig_build.py sau đó vì sẽ ghi đè các lớp đã chỉnh.

Toạ độ trong SPECS là toạ độ chuẩn hoá của ô ảnh (u: 0..1 theo chiều ngang, v: 0..1 theo chiều dọc); chi bên trái
được khai báo, chi bên phải lấy đối xứng (u -> 1 - u).
"""
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

ASSETS = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent)) / "assets"       # chạy từ mã nguồn hoặc từ .exe đóng gói
RIG_DIR = ASSETS / "rig"
VARIANTS = ("open", "blink", "left", "right")        # 4 ô của ảnh mẫu: mắt mở, nhắm, nhìn trái, nhìn phải
GROW = 9                                             # số px tối đa mà vùng chi được "mọc" để nuốt vạch mỏng do cắt ngang ô pixel

SPECS = {
    "owl": dict(
        reference="owl-idle-reference.png",
        # ảnh mẫu mới (tools/owl_refs/ref10.png): cánh khép là mái chèo lông nâu cam nằm HAI bên thân, viền sẫm; đường cắt đi giữa dải viền
        # đôi giữa cánh và thân (cánh giữ nửa ngoài, thân giữ nửa trong)
        wing=dict(
            polygon=[(.033, .427), (.248, .427), (.266, .459), (.290, .495), (.300, .509), (.298, .564), (.278, .609), (.267, .655),
                     (.256, .700), (.242, .745), (.231, .791), (.227, .818), (.223, .841), (.221, .895), (.033, .895)],
            polygon_fx=[(.033, .439), (.241, .439), (.244, .459), (.250, .477), (.258, .490), (.266, .495), (.2738, .509), (.2738, .564),
                        (.2514, .609), (.239, .655), (.2285, .700), (.216, .745), (.2054, .791), (.2008, .818), (.1965, .841), (.1941, .895),
                        (.033, .895)],                          # đỉnh cánh theo đúng viền trong ảnh mẫu (bậc thang ở vai), phần dưới giữ như đa giác nới
            shoulder_cover=(.2475, .455, .30, .50),        # vùng vai (u0, v0, u1, v1) nơi cánh phủ lên đầu nhọn của miếng vá thân\n            box=(-.1, .40, .33, .92),                        # vùng mọc không được vượt khỏi hộp này (u0, v0, u1, v1)
            pivot=(.272, .473), axis=(0.0, 1.0)),
        # chân: ngón vàng nằm dưới viền bụng
        foot=dict(
            polygon=[(.27, .914), (.462, .914), (.462, 1.02), (.27, 1.02)],
            pivot=(.355, .925), axis=(0.0, 1.0)),
        # phần thân khuất sau cánh: đường viền thân (bên trái) rồi đóng kín về phía tâm; lộ ra khi cánh nhấc lên / xoay
        patches=[dict(
            region=[(.290, .478), (.290, .49), (.285, .53), (.277, .573), (.262, .627), (.249, .677), (.238, .727), (.224, .78), (.216, .83), (.213, .865), (.215, .93),
                    (.40, .93), (.40, .478)],
            outline=[(.290, .49), (.285, .53), (.277, .573), (.262, .627), (.249, .677), (.238, .727), (.224, .78), (.216, .83),
                     (.213, .865)],
            mirror=True, top=(216, 140, 86), top_v=.50, bottom=(224, 152, 100), bottom_v=.58, edge=(196, 118, 66),
            line=(56, 28, 14))],
        torso_color=lambda r, g, b: (r > 235) & (g > 190) & (b > 150),
        xscale=1.12,                                         # hình cú đã nới ngang 1,12 lần quanh tâm (owl_art.FX): các toạ độ u bên trên được nới theo
        mold=True,                                           # thân chính (đầu + thân, bỏ tai / cánh) cùng khuôn với heo và cánh cụt
        z=["foot", "body", "wing"],
    ),
    "octopus": dict(
        reference="octopus-idle-reference.png",
        # BỐ CỤC (ảnh mẫu), phân số của ảnh:
        #   thân (lớp trước)  : mái vòm (kể cả vành viền sẫm ở y~.51 phía dưới mái vòm) + cột giữa gồm mặt (mắt, má, miệng) với hai mép bên (vết
        #                       lõm sẫm ở x~.27 / .73) + vành đáy (viền sẫm ở y~.78 dưới cằm)
        #   tay (lớp sau thân): HAI múi lớn hai bên hông, nằm SAU vành mái vòm và cột giữa; vẽ nối dài vào dưới thân để uốn không bị cụt
        #   chân (lớp sau)    : BỐN xúc tu dưới gom thành HAI cụm (mỗi bên hai múi), nằm SAU vành đáy của thân; vẽ nối dài lên dưới thân
        # TẦNG (sau -> trước): tentacle (4 xúc tu dưới) -> body (thân + mặt) -> arm (2 xúc tu trên) -> blush (má hồng, đè lên cả tay)
        arm=dict(
            polygon=[(-.05, .535), (.262, .535), (.262, .80), (.215, .84), (.16, .90), (.12, .955), (-.05, .955)],
            pivot=(.19, .60), axis=(-.05, 1.0), close=11,
            round_corner=(.262, .535, .055)),                       # góc trên - trong của tay (chỗ nối với thân) bo tròn nhẹ
        tentacle=dict(
            polygon=[(.262, .795), (.497, .795), (.497, .99), (.10, .99), (.10, .955), (.12, .955), (.16, .90), (.215, .84), (.262, .80)],
            pivot=(.44, .86), axis=(-1.0, 0.25),
            extend=dict(up=.10, outward=.05, outward_rows=(.82, .89)), close=11),
        patches=[
            # sườn thân khuất sau tay (tay nằm TRƯỚC thân): đi tiếp mép mái vòm xuống rồi khép về vành đáy; lộ ra khi tay xoay ra ngoài
            dict(region=[(.09, .50), (.075, .56), (.075, .62), (.085, .68), (.11, .73), (.15, .77), (.20, .795), (.262, .80), (.262, .50)],
                 outline=[(.09, .50), (.075, .56), (.075, .62), (.085, .68), (.11, .73), (.15, .77), (.20, .795), (.262, .80)],
                 mirror=True, top=(194, 105, 235), top_v=.56, bottom=(176, 90, 218), bottom_v=.82,
                 edge=(150, 70, 196), line=(50, 9, 75)),
        ],
        blush=True,
        fill_gaps=(.50, .85, 10),                            # lấp các khe hẹp (<= 10 px) giữa sườn thân và cột mặt (hàng .50 - .85 chiều cao)
        torso_color=lambda r, g, b: (r > 225) & (g > 195) & (b > 235),
        z=["tentacle", "body", "arm", "blush"],
    ),
}


def _poly_mask(size, polygon, mirror=False):
    w, h = size
    pts = [(round((1 - u if mirror else u) * w), round(v * h)) for u, v in polygon]
    m = Image.new("1", size, 0)
    ImageDraw.Draw(m).polygon(pts, fill=1)
    return np.asarray(m, bool)


def _dist_to_polyline(size, polyline, mirror=False):
    """Khoảng cách (px) từ mỗi điểm ảnh tới đường gấp khúc (tính thưa 4px rồi nội suy lại cho nhanh)."""
    w, h = size
    pts = []
    for (u0, v0), (u1, v1) in zip(polyline, polyline[1:]):
        for t in np.linspace(0, 1, 40):
            u = u0 + (u1 - u0) * t
            pts.append(((1 - u if mirror else u) * w, (v0 + (v1 - v0) * t) * h))
    pts = np.array(pts)
    y, x = np.mgrid[0:h:4, 0:w:4]
    d = np.full(x.shape, np.inf)
    for px, py in pts[::2]:
        d = np.minimum(d, np.hypot(x - px, y - py))
    return np.kron(d, np.ones((4, 4)))[:h, :w]


def _paint_patch(size, patch, mirror):
    """Phần thân khuất sau chi: viền sẫm, một ô nhạt hơn rồi màu thân, pha dần từ màu trên sang màu dưới theo hàng ô."""
    w, h = size
    cell = max(1, int(w / 42.0))
    region = _poly_mask(size, patch["region"], mirror)
    d = _dist_to_polyline(size, patch["outline"], mirror)
    ys, xs = np.mgrid[0:h, 0:w]
    cy = (ys // cell) * cell / h
    t = np.clip((cy - patch["top_v"]) / max(1e-6, patch["bottom_v"] - patch["top_v"]), 0, 1)
    pick = ((xs // cell * 7 + ys // cell * 13) % 10) / 10.0 < t               # rải ô theo tỉ lệ t -> nét pixel, không pha mượt
    out = np.zeros((h, w, 4), np.uint8)
    out[..., :3] = np.where(pick[..., None], np.array(patch["bottom"], np.uint8), np.array(patch["top"], np.uint8))
    out[..., 3] = 255
    out[(d < 2.2 * cell) & region, :3] = np.array(patch["edge"], np.uint8)
    out[(d < 1.05 * cell) & region, :3] = np.array(patch["line"], np.uint8)
    out[~region] = 0
    return out


O_OUT, O_MID, O_LO, O_HI, O_SUCKER = (52, 16, 82), (197, 114, 231), (171, 86, 205), (222, 155, 239), (252, 226, 246)
O_SH = (128, 52, 164)                                                          # tím sẫm ở khe giữa các múi (theo ảnh mẫu)


def soft_strand_layer(w, h, left, strand):
    """Vẽ một xúc tu mềm bằng pixel-art đúng cỡ ô và bảng màu của ảnh mẫu: thân mũm mĩm thon dần từ gốc ra đầu mút tròn, vẽ sẵn
    dáng uốn chữ S (`wave`, đơn vị ô) và đầu mút cuộn móc lên (`curl`, đơn vị ô), viền tối, bóng dưới-phải, vệt sáng trên-trái,
    giác hút lấp lánh. Bộ khung uốn thêm khi dựng khung hình nên xúc tu ngoe nguẩy quanh dáng vẽ sẵn này."""
    cell = w / 42.0                                           # ảnh mẫu có ~42 ô ngang
    nw, nh = 42, int(round(h / cell))
    yc, xc = np.mgrid[0:nh, 0:nw] + .5
    root = np.array([strand["root"][0] * nw, strand["root"][1] * nh])
    tip = np.array([strand["tip"][0] * nw, strand["tip"][1] * nh])
    along = tip - root
    normal = np.array([-along[1], along[0]]) / max(np.hypot(*along), 1e-6)
    pts = []
    for s in np.linspace(0, 1, 56):
        p = root + along * s + normal * strand.get("wave", 0.0) * np.sin(2 * np.pi * s * 1.05) * (1 - .3 * s)
        p = p + np.array(strand.get("curl_dir", (0.0, -1.0))) * strand.get("curl", 0.0) * s ** 3   # đầu mút cuộn như móc (mặc định cuộn lên)
        r = strand["r0"] * (1 - s) ** 0.75 + strand["r1"] * (1 - (1 - s) ** 0.75)
        pts.append((p[0], p[1], r))
    if not left:
        pts = [(nw - x, y, r) for x, y, r in pts]
    # bóng theo khối trụ: với mỗi điểm lấy mặt cắt gần nhất dọc thân, sáng/tối theo góc so với hướng ánh sáng (trên-trái). Dải mịn liền
    # mạch, không còn hoạ tiết ô bàn cờ do các vòng tròn chồng lệch nửa ô như trước.
    P = np.array(pts)                                                          # (số mẫu, 3): x, y, bán kính
    dx, dy = xc[..., None] - P[:, 0], yc[..., None] - P[:, 1]
    dist = np.hypot(dx, dy)
    edge = dist - P[:, 2]                                                      # khoảng cách có dấu tới mép từng vòng tròn
    near = edge.argmin(axis=2)
    sd = edge.min(axis=2)
    rr = P[near, 2]
    ex = (xc - P[near, 0]) / rr
    ey = (yc - P[near, 1]) / rr
    light = ex * -0.62 + ey * -0.78                                            # >0: quay về phía sáng
    ring = sd <= 1.0
    body = sd <= 0.0
    img = np.zeros((nh, nw, 4), np.uint8)
    for m, c in ((ring, O_OUT), (body, O_MID), (body & (light < -0.38), O_LO), (body & (light > 0.52) & (sd < -0.5), O_HI)):
        img[m] = c + (255,)
    # giác mút: các đĩa tròn sáng có viền bóng, xếp so le hai bên đường giữa dọc thân (to dần về gốc, nhỏ dần về đầu mút)
    img[body & (light < -0.80) & (sd < -0.9)] = O_SH + (255,)                  # vệt tím sẫm ở khe dưới như ảnh mẫu
    for i in (13, 28, 41):                                                     # vài chấm sáng lấp lánh (như ảnh mẫu), không phải vòng hút
        x, y, r = pts[i]
        if r < 2.3:
            continue
        cx, cy = x - 0.25 * r, y - 0.2 * r
        img[(((xc - cx) ** 2 + (yc - cy) ** 2) <= 0.55) & body] = O_SUCKER + (255,)
    return np.asarray(Image.fromarray(img, "RGBA").resize((w, h), Image.NEAREST)).copy()


def _fill_rows(layer, hole, source_mask):
    """Điền các điểm ảnh trong `hole` bằng màu điểm gần nhất cùng hàng thuộc source_mask (dùng khi vá lỗ nhỏ)."""
    out = layer.copy()
    for y in np.flatnonzero(hole.any(axis=1)):
        xs = np.flatnonzero(source_mask[y])
        if not len(xs):
            continue
        for x in np.flatnonzero(hole[y]):
            out[y, x] = layer[y, xs[np.argmin(np.abs(xs - x))]]
    return out


def _grow(mask, tile, allowed, steps=GROW, tol=36):
    """Cho vùng `mask` mọc thêm tối đa `steps` px, chỉ nuốt điểm ảnh liền kề có màu gần giống điểm đã thuộc vùng.
    Dùng để gom các vạch mỏng còn sót khi đường cắt đi ngang một ô pixel."""
    m = mask.copy()
    rgb = tile[..., :3].astype(np.int16)

    def shift(a, axis, sh):                                                    # dịch không quấn vòng qua mép ảnh
        out = np.zeros_like(a)
        src = [slice(None)] * a.ndim
        dst = [slice(None)] * a.ndim
        src[axis], dst[axis] = (slice(0, -1), slice(1, None)) if sh > 0 else (slice(1, None), slice(0, -1))
        out[tuple(dst)] = a[tuple(src)]
        return out

    for _ in range(steps):
        add = np.zeros_like(m)
        for axis, sh in ((0, 1), (0, -1), (1, 1), (1, -1)):
            nb_in = shift(m, axis, sh)                                         # láng giềng thuộc vùng
            nb_rgb = shift(rgb, axis, sh)
            close = np.abs(rgb - nb_rgb).sum(axis=2) < tol
            add |= nb_in & ~m & allowed & close
        if not add.any():
            break
        m |= add
    return m


def _close_mask(m, r):
    """Đóng mặt nạ: lấp các lỗ và khuyết hẹp (<= 2r px) bên trong chi (ví dụ chấm sáng lấp lánh bị nhầm là "màu thân" nên bị khoét khỏi chi)."""
    def shifted(a, dy, dx):
        out = np.zeros_like(a)
        h, w = a.shape
        out[max(0, dy):h + min(0, dy), max(0, dx):w + min(0, dx)] = a[max(0, -dy):h - max(0, dy), max(0, -dx):w - max(0, dx)]
        return out
    d = m.copy()
    for _ in range(r):
        d = d | shifted(d, 1, 0) | shifted(d, -1, 0) | shifted(d, 0, 1) | shifted(d, 0, -1)
    e = d.copy()
    for _ in range(r):
        e = e & shifted(e, 1, 0) & shifted(e, -1, 0) & shifted(e, 0, 1) & shifted(e, 0, -1)
    return e


def _extend_limb(lay, m, right, ext):
    """Vẽ nối dài phần gốc của chi vào dưới thân (phần bị thân che): kéo màu mép trong / mép trên (lấy sâu vào ~5 px để khỏi lấy màu viền)
    ra thêm `inward` x bề ngang và `up` x bề cao ảnh. Thân nằm trước chi nên phần nối dài thường khuất; nó chỉ lộ ra khi chi uốn / xoay,
    nhờ đó chi luôn liền mạch, mềm mại, không bị cụt ở chỗ cắt."""
    h, w = m.shape
    lay, m = lay.copy(), m.copy()
    sign = -1 if right else 1                                  # hướng "vào trong" (về phía trục giữa)
    cols, rows, k = int(ext.get("inward", 0.0) * w), int(ext.get("up", 0.0) * h), 16
    if cols:
        r0, r1 = ext.get("inward_rows", (0.0, 1.0))                # chỉ nối dài ở các hàng trong khoảng này (phân số chiều cao)
        for y in np.flatnonzero(m.any(axis=1)):
            if not (r0 * h <= y <= r1 * h):
                continue
            xs = np.flatnonzero(m[y])
            edge = xs.max() if sign > 0 else xs.min()
            src = edge - sign * k
            colr = lay[y, src] if 0 <= src < w and m[y, src] else lay[y, edge]
            for j in range(1, cols + 1):
                x = edge + sign * j
                if 0 <= x < w and not m[y, x]:
                    lay[y, x], m[y, x] = colr, True
    median_col = np.median(lay[m][:, :4], axis=0).astype(np.uint8) if m.any() else np.zeros(4, np.uint8)   # màu trung vị của chi
    ow = int(ext.get("outward", 0.0) * w)
    if ow:                                                     # nối dài ra phía ngoài (phần xúc tu ngoài bị tay che): lấy màu sâu vào trong múi
        o0, o1 = ext.get("outward_rows", (0.0, 1.0))
        for y in np.flatnonzero(m.any(axis=1)):
            if not (o0 * h <= y <= o1 * h):
                continue
            xs = np.flatnonzero(m[y])
            edge = xs.min() if sign > 0 else xs.max()
            colr = median_col
            for j in range(1, ow + 1):
                x = edge - sign * j
                if 0 <= x < w and not m[y, x]:
                    lay[y, x], m[y, x] = colr, True
    if rows:
        c0, c1 = ext.get("up_cols", (0.0, 1.0))                    # chỉ nối dài lên ở các cột trong khoảng này (phân số bề ngang, tính từ rìa ngoài)
        for x in np.flatnonzero(m.any(axis=0)):
            fx = (w - 1 - x) / w if right else x / w
            if not (c0 <= fx <= c1):
                continue
            ys = np.flatnonzero(m[:, x])
            top = ys.min()
            src = top + k
            colr = lay[src, x] if src < h and m[src, x] else lay[top, x]
            for j in range(1, rows + 1):
                y = top - j
                if y >= 0 and not m[y, x]:
                    lay[y, x], m[y, x] = colr, True
    return lay, m


def _mold_profile():
    """Bề ngang (px logic) từng hàng của KHUÔN THÂN CHUNG (đầu + thân, không tai / cánh / tay) mà heo và cánh cụt dùng: lấy từ mặt nạ `body_only` của heo."""
    try:
        import pixelpig
        mask = pixelpig.draw(body_only=True)
    except Exception:
        return None
    w = mask.sum(axis=1)
    rows = np.flatnonzero(w)
    return w[rows[0]:rows[-1] + 1].astype(float), pixelpig.W if hasattr(pixelpig, "W") else None


def fatten_to_mold(body, ring=78, logical_width=45.0):
    """Cho thân (đầu + thân, bỏ tai) của cú mũm mĩm đúng KHUÔN thân của heo và cánh cụt: mỗi hàng được nới hai bên (chèn thêm lông, giữ viền ngoài
    và vòng bóng sát viền, không kéo giãn chấm bụng / mắt) tới bề ngang của khuôn; hàng nào đã rộng hơn khuôn thì giữ nguyên."""
    prof = _mold_profile()
    if prof is None:
        return body
    mold = prof[0]
    h, w = body.shape[:2]
    al = body[..., 3] > 0
    widths = al.sum(axis=1)
    rows = np.flatnonzero(widths)
    y_bot = rows[-1]
    y_top = int(np.flatnonzero(widths >= .6 * widths.max())[0])         # đỉnh đầu (không tính tai)
    pxl = w / logical_width                                              # px ô ảnh mẫu trên một px logic
    want = np.zeros(h)
    for y in range(h):
        if y < y_top:
            idx = 0.0
        else:
            idx = (y - y_top) / max(1, y_bot - y_top) * (len(mold) - 1)
        want[y] = np.interp(idx, np.arange(len(mold)), mold) * pxl
    want[:y_top] = want[y_top] if y_top < h else 0
    k = 21
    want = np.convolve(np.pad(want, k, mode="edge"), np.ones(2 * k + 1) / (2 * k + 1), mode="valid")
    out = body.copy()
    o = 0
    for y in range(y_top, y_bot + 1):
        xs = np.flatnonzero(al[y])
        if not len(xs):
            continue
        l, r = xs[0], xs[-1]
        b = r - l + 1
        ramp = min(1.0, max(0.0, (y - .47 * h) / (.07 * h)))               # đầu (mắt, mặt) không kéo giãn: chỉ thân dưới được nới, dần dần
        extra = int(ramp * min(max(0.0, want[y] - b), 0.4 * b)) // 2
        if extra <= 0:
            continue
        src = body[y]
        row = np.zeros_like(src)
        L, R = l - extra, r + extra
        if L < 0 or R >= w:
            continue
        q = min(300, b // 2 - ring - 10)                                  # dải sát viền được kéo giãn (giữ nguyên hoạ tiết, không kẻ sọc)
        if q < 20:
            continue
        row[L:L + ring] = src[l:l + ring]
        row[R - ring + 1:R + 1] = src[r - ring + 1:r + 1]
        for sx0, dx0, sgn in ((l + ring, L + ring, 1), (r - ring, R - ring, -1)):
            idx = (np.arange(q + extra) * q / (q + extra)).astype(int)
            if sgn > 0:
                row[dx0:dx0 + q + extra] = src[sx0 + idx]
            else:
                row[dx0 - q - extra + 1:dx0 + 1] = src[sx0 - idx][::-1]
        mid0, mid1 = l + ring + q, r - ring - q
        row[L + ring + q + extra:R - ring - q - extra + 1] = src[mid0:mid1 + 1]
        out[y] = row
    return out


def fill_row_gaps(body, v0, v1, maxgap):
    """Lấp các khe trống hẹp nằm GIỮA hai điểm đặc cùng hàng (khe do đường cắt chi / vá sườn để lại): tô bằng màu điểm đặc bên trái khe (viền sẫm của sườn)."""
    out = body.copy()
    h = body.shape[0]
    for y in range(int(v0 * h), int(v1 * h)):
        solid = body[y, :, 3] > 0
        xs = np.flatnonzero(solid)
        if len(xs) < 2:
            continue
        gaps = np.flatnonzero(np.diff(xs) > 1)
        for g in gaps:
            a, b = xs[g], xs[g + 1]
            if b - a - 1 <= maxgap:
                out[y, a + 1:b] = body[y, a]
    return out


def _widen_spec(spec, k):
    """Nới các toạ độ ngang u (tâm .5) của SPECS theo hệ số k: khi ảnh mẫu bị nới ngang thì đa giác cắt chi phải nới theo."""
    wu = lambda u: .5 + (u - .5) * k
    pts = lambda ps: [(wu(u), v) for u, v in ps]
    out = dict(spec)
    for key in ("wing",):                                           # chỉ cánh được nới theo; chân và thân giữ nguyên toạ độ đã duyệt
        if key in out:
            d = dict(out[key])
            d["polygon"] = d.pop("polygon_fx", None) or pts(d["polygon"])           # polygon_fx: đã ở toạ độ ảnh mẫu sau khi nới (không nới lại)
            if "box" in d:
                u0, v0, u1, v1 = d["box"]
                d["box"] = (wu(u0), v0, wu(u1), v1)
            d["pivot"] = (wu(d["pivot"][0]), d["pivot"][1])
            out[key] = d
    return out


def build_layers(species):
    """-> (layers: {tên: ndarray RGBA cỡ một ô}, meta: dict). Tên lớp: body_open/blink/left/right, <chi>_l, <chi>_r, blush."""
    spec = SPECS[species]
    if spec.get("xscale"):
        spec = _widen_spec(spec, spec["xscale"])
    with Image.open(ASSETS / spec["reference"]) as sheet:
        sheet = sheet.convert("RGBA")
        t = sheet.width // 4
        tiles = [np.asarray(sheet.crop((i * t, 0, (i + 1) * t, sheet.height))).copy() for i in range(4)]
    for tile in tiles:                                              # ảnh mẫu có quầng mờ alpha thấp quanh hình: bỏ đi cho viền sắc nét
        tile[..., 3] = np.where(tile[..., 3] >= 96, 255, 0)
        tile[tile[..., 3] == 0] = 0
    h, w = tiles[0].shape[:2]
    limb_keys = [k for k in ("wing", "arm", "foot", "tentacle") if k in spec]
    tile0 = tiles[0]
    layers, meta = {}, dict(size=[w, h], limbs={}, z=spec["z"])
    r_, g_, b_ = (tile0[..., i].astype(int) for i in range(3))
    inner = np.abs(np.arange(w) / w - .5)[None, :] < .30                # chỉ vùng sát thân mới có điểm "thân sáng"; hoạ tiết lấp lánh trong tay thì giữ
    torso_color = spec["torso_color"](r_, g_, b_) & inner
    opaque = tile0[..., 3] > 0

    def limb_masks(sp):
        claimed = np.zeros((h, w), bool)
        out = {}
        for key in limb_keys:                                       # chỉ lấy điểm thân sáng ở lớp tay/cánh, không lấy ở xúc tu/chân
            use_torso_rule = key in ("wing", "arm")
            for side, mirror in (("l", False), ("r", True)):
                allowed = opaque & ~claimed & (~torso_color if use_torso_rule else True)
                m = _poly_mask((w, h), sp[key]["polygon"], mirror) & allowed
                if "box" in sp[key]:
                    u0, v0, u1, v1 = sp[key]["box"]
                    box = _poly_mask((w, h), [(u0, v0), (u1, v0), (u1, v1), (u0, v1)], mirror)
                    allowed = allowed & box
                m = _grow(m, tile0, allowed)
                if sp[key].get("close", 0):                         # bù các chỗ khuyết / lỗ trong chi (chấm sáng bị loại nhầm, vạch cắt)
                    m = m | (_close_mask(m, sp[key]["close"]) & _poly_mask((w, h), sp[key]["polygon"], mirror) & opaque & ~claimed)
                claimed |= m
                out[(key, side)] = m
        return out

    masks = limb_masks(spec)
    # THÂN được cắt / vá theo đa giác gốc (chưa nới ngang) để dáng thân đã duyệt không đổi; chỉ lớp cánh / chân dùng đa giác đã nới theo ảnh
    body_spec = SPECS[species]
    body_masks = limb_masks(body_spec) if spec is not body_spec else masks
    # má hồng của bạch tuộc đè lên tay: tách thành lớp riêng để má ở lại trên mặt khi tay nhấc lên
    blush = np.zeros((h, w), bool)
    if spec.get("blush"):
        blush = (r_ > 200) & (r_ > b_ + 8) & opaque          # hồng: đỏ trội hơn xanh (tím và lilac thì xanh trội hơn)
        layers["blush"] = np.where(blush[..., None], tile0, 0).astype(np.uint8)
    for (key, side), m in masks.items():
        lay = tile0.copy()
        if spec.get("blush"):                                      # chỗ má hồng nằm trên tay: tay phía dưới lấy màu hàng xóm
            under = m & blush
            if under.any():
                lay = _fill_rows(lay, under, m & ~blush)
        if spec[key].get("round_corner"):                          # bo tròn góc nối với thân: bỏ các điểm nằm ngoài cung tròn ở góc
            cu, cv, cr = spec[key]["round_corner"]
            ys_, xs_ = np.mgrid[0:h, 0:w]
            if side == "r":
                xs_ = w - 1 - xs_
            cx_, cy_, r_ = cu * w, cv * h, cr * w
            m = m & ~((xs_ > cx_ - r_) & (ys_ < cy_ + r_) & ((xs_ - (cx_ - r_)) ** 2 + (ys_ - (cy_ + r_)) ** 2 > r_ ** 2))
        lay[~m] = 0
        if "extend" in spec[key]:                                  # phần gốc nối dài vào dưới thân (xem _extend_limb)
            lay, m = _extend_limb(lay, m, side == "r", spec[key]["extend"])
        if "soft" in spec[key]:                                    # chi vẽ lại: thay hình gốc bằng các sợi xúc tu mới (vùng gốc vẫn bị cắt khỏi thân)
            for i, strand in enumerate(spec[key]["soft"]):
                name = key if i == 0 else f"{key}{i + 1}"          # tentacle (sợi ngoài), tentacle2 (sợi trong)...
                sl = soft_strand_layer(w, h, side == "l", strand)
                sm = sl[..., 3] > 0
                layers[f"{name}_{side}"] = sl
                ys, xs = np.nonzero(sm)
                vec = np.array([(strand["tip"][0] - strand["root"][0]) * w, (strand["tip"][1] - strand["root"][1]) * h])
                ax, ay = vec / np.hypot(*vec)
                px, py = strand["root"]
                meta["limbs"][f"{name}_{side}"] = dict(
                    kind=name, side=-1 if side == "l" else 1,
                    pivot=[(px if side == "l" else 1 - px), py], axis=[float(ax if side == "l" else -ax), float(ay)],
                    bbox=[int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1])
            continue
        layers[f"{key}_{side}"] = lay
        ys, xs = np.nonzero(m)
        px, py = spec[key]["pivot"]
        ax, ay = spec[key]["axis"]
        meta["limbs"][f"{key}_{side}"] = dict(
            kind=key, side=-1 if side == "l" else 1,
            pivot=[(px if side == "l" else 1 - px), py], axis=[ax if side == "l" else -ax, ay],
            bbox=[int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1])
    hole = np.zeros((h, w), bool)
    for m in body_masks.values():
        hole |= m
    back = np.zeros((h, w, 4), np.uint8)
    for patch in body_spec["patches"]:
        for mirror in ((False, True) if patch["mirror"] else (False,)):
            part = _paint_patch((w, h), patch, mirror)
            back = np.where(part[..., 3:4] > 0, part, back)
    # chỉ vá thân ở vùng các chi nằm TRƯỚC thân (tay); chi nằm sau thân (xúc tu dưới) thì thân không được vá đè lên chúng
    z = spec["z"]
    front = set(z[z.index("body") + 1:]) if "body" in z else set(z)
    patch_hole = np.zeros((h, w), bool)
    for (key, _side), m in body_masks.items():
        if key in front:
            patch_hole |= m
    for name, tile in zip(VARIANTS, tiles):
        body = tile.copy()
        body[hole] = 0
        fill = patch_hole & (back[..., 3] > 0)
        body[fill] = back[fill]
        if spec.get("fill_gaps"):
            body = fill_row_gaps(body, *spec["fill_gaps"])
        layers[f"body_{name}"] = fatten_to_mold(body) if spec.get("mold") else body
    if "wing" in spec and spec is not body_spec:
        # thân (đã duyệt) bị khoét theo đa giác gốc, còn cánh cắt theo đa giác đã nới: điểm ảnh nào của ảnh mẫu rơi vào khe giữa hai vùng
        # (thân không có, cánh cũng không lấy) thì giao cho cánh, để không hở ở vai
        gap0 = opaque & (layers["body_open"][..., 3] == 0)
        for (key, side), m in masks.items():
            gap0 &= ~m
        for side in ("l", "r"):
            lay = layers[f"wing_{side}"]
            half = np.zeros((h, w), bool)
            half[:, :w // 2] = side == "l"
            half[:, w // 2:] = side == "r"
            add = gap0 & half
            add[int(.9 * h):] = False
            lay[add] = tile0[add]
            # vai: đầu mút vá của thân (đường viền sẫm nhọn ở đỉnh chỗ vá) thò lên trên cổ cánh: cánh (nằm trước thân) lấy lại điểm ảnh đúng của ảnh mẫu
            # đè lên, không sửa thân
            u0, v0, u1, v1 = spec["wing"].get("shoulder_cover", (0, 0, 0, 0))
            cover = _poly_mask((w, h), [(u0, v0), (u1, v0), (u1, v1), (u0, v1)], side == "r")
            body_px = layers["body_open"]
            odd = cover & (body_px[..., 3] > 0) & (body_px != tile0).any(axis=2) & opaque & (lay[..., 3] == 0)
            lay[odd] = tile0[odd]
            ys, xs = np.nonzero(lay[..., 3])
            meta["limbs"][f"wing_{side}"]["bbox"] = [int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1]
    return layers, meta


def save_layers(species, layers=None, meta=None):
    if layers is None:
        layers, meta = build_layers(species)
    out = RIG_DIR / species
    out.mkdir(parents=True, exist_ok=True)
    for name, arr in layers.items():
        Image.fromarray(arr, "RGBA").save(out / f"{name}.png", optimize=True)
    (out / "rig.json").write_text(json.dumps(meta, indent=1), encoding="utf-8")
    return out


def load_layers(species):
    """Đọc các lớp đã xuất; thiếu file thì dựng lại từ ảnh mẫu."""
    d = RIG_DIR / species
    try:
        meta = json.loads((d / "rig.json").read_text(encoding="utf-8"))
        layers = {p.stem: np.asarray(Image.open(p).convert("RGBA")).copy() for p in d.glob("*.png")}
        need = {f"body_{v}" for v in VARIANTS} | set(meta["limbs"])
        if need <= set(layers):
            return layers, meta
    except (OSError, ValueError, KeyError):
        pass
    return build_layers(species)


if __name__ == "__main__":
    for sp in SPECS:
        print(sp, "->", save_layers(sp))
