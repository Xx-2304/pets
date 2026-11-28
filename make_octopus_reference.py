"""Dựng tấm ảnh mẫu bạch tuộc (4 biến thể: mắt mở, nháy, liếc trái, liếc phải) từ ảnh tham khảo của người dùng.

    python make_octopus_reference.py <ảnh tham khảo> [đầu ra]

Ảnh tham khảo có nền đen đặc: tách nền bằng loang từ mép (chỉ điểm gần đen nối liền với mép mới là nền, nên đồng tử đen bên trong thân
giữ nguyên), cắt sát hình, rồi sinh các biến thể mắt bằng cách xoá hai mắt (tô màu mặt) và dán lại lệch sang bên. Mắt nháy / nhắm do bộ khung
vẽ riêng (pet_rig._closed_eye) nên biến thể "nháy" chỉ cần giống ảnh mở.
"""
import sys
from collections import deque
from pathlib import Path

import numpy as np
from PIL import Image

BG_MAX = 26          # điểm có mọi kênh <= giá trị này (gần đen) và nối với mép ảnh là nền
MARGIN = 6           # chừa vài điểm trong suốt quanh hình


def remove_background(rgb):
    h, w = rgb.shape[:2]
    near_black = rgb.max(axis=2) <= BG_MAX
    bg = np.zeros((h, w), bool)
    q = deque()
    for x in range(w):
        for y in (0, h - 1):
            if near_black[y, x] and not bg[y, x]:
                bg[y, x] = True
                q.append((y, x))
    for y in range(h):
        for x in (0, w - 1):
            if near_black[y, x] and not bg[y, x]:
                bg[y, x] = True
                q.append((y, x))
    while q:
        y, x = q.popleft()
        for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            ny, nx = y + dy, x + dx
            if 0 <= ny < h and 0 <= nx < w and near_black[ny, nx] and not bg[ny, nx]:
                bg[ny, nx] = True
                q.append((ny, nx))
    return bg


def eye_masks(tile):
    """Hai khối mắt (đen + điểm sáng trắng) trong vùng mặt: [(mask trái), (mask phải)]."""
    h, w = tile.shape[:2]
    r, g, b, a = (tile[..., i].astype(int) for i in range(4))
    dark = (a > 0) & (r < 70) & (g < 70) & (b < 80)
    ys, xs = np.mgrid[0:h, 0:w]
    zone = (np.abs(ys / h - .49) < .10) & (np.abs(xs / w - .5) > .05) & (np.abs(xs / w - .5) < .24)
    dark &= zone
    out = []
    for side in (-1, 1):
        m = dark & ((xs < w / 2) if side < 0 else (xs >= w / 2))
        yy, xx = np.nonzero(m)
        y0, y1, x0, x1 = yy.min() - 2, yy.max() + 3, xx.min() - 2, xx.max() + 3
        box = np.zeros((h, w), bool)
        box[y0:y1, x0:x1] = True
        # điểm sáng trắng nằm trong khối mắt: lấy cả các điểm sáng được bao quanh bởi đen
        out.append(box)
    return out


def gaze_variant(tile, shift):
    """Mắt liếc: xoá hai khối mắt bằng màu mặt rồi dán lại lệch `shift` px (âm = trái)."""
    out = tile.copy()
    h, w = tile.shape[:2]
    face = np.median(tile[int(.56 * h):int(.60 * h), int(.47 * w):int(.53 * w), :3].reshape(-1, 3), axis=0).astype(np.uint8)
    boxes = eye_masks(tile)
    pieces = []
    for box in boxes:
        ys, xs = np.nonzero(box)
        pieces.append((ys.min(), ys.max() + 1, xs.min(), xs.max() + 1))
    for y0, y1, x0, x1 in pieces:
        out[y0:y1, x0:x1, :3] = face
    for y0, y1, x0, x1 in pieces:
        src = tile[y0:y1, x0:x1]
        eyeish = (src[..., 3] > 0) & ((src[..., :3].max(axis=2) < 80) | (src[..., :3].min(axis=2) > 235))     # đen hoặc trắng sáng
        xs0 = x0 + shift
        out[y0:y1, xs0:xs0 + (x1 - x0)][eyeish] = src[eyeish]
    return out


def build(src, dst):
    rgb = np.asarray(Image.open(src).convert("RGB"))
    bg = remove_background(rgb)
    rgba = np.dstack([rgb, np.where(bg, 0, 255).astype(np.uint8)])
    ys, xs = np.nonzero(~bg)
    tile = rgba[ys.min():ys.max() + 1, xs.min():xs.max() + 1].copy()
    tile = np.pad(tile, ((MARGIN, MARGIN), (MARGIN, MARGIN), (0, 0)))
    tile[tile[..., 3] == 0] = 0
    step = max(8, round(tile.shape[1] * .012))
    tiles = [tile, tile.copy(), gaze_variant(tile, -step), gaze_variant(tile, step)]
    sheet = np.concatenate(tiles, axis=1)
    Image.fromarray(sheet, "RGBA").save(dst, optimize=True)
    return tile.shape


if __name__ == "__main__":
    out = sys.argv[2] if len(sys.argv) > 2 else str(Path(__file__).with_name("assets") / "octopus-idle-reference.png")
    print("tile", build(sys.argv[1], out), "->", out)
