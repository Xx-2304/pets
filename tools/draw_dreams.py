"""Draw the 50 small pixel scenes used inside Pets' dream cloud."""
from pathlib import Path
import random

from PIL import Image, ImageDraw

W, H = 96, 56
PALETTES = (
    ("#191d47", "#514e88", "#9aa6d9", "#ffe5a2", "#fff4ca"),
    ("#2a315f", "#825e87", "#e2a0a6", "#ffc98b", "#fff1db"),
    ("#104257", "#267681", "#72bbb8", "#ffe09c", "#e6fff2"),
    ("#302451", "#734a8b", "#b68bc5", "#ffe7a5", "#f9edff"),
    ("#143f55", "#427ea1", "#a5d8e1", "#f4b681", "#fff2cd"),
)


def scene(group, variation):
    rng = random.Random(100 * group + variation)
    dark, mid, light, gold, pale = PALETTES[(group + variation) % len(PALETTES)]
    image = Image.new("RGB", (W, H), dark)
    d = ImageDraw.Draw(image)
    d.rectangle((0, 22, W, H), fill=mid)
    d.rectangle((0, 40, W, H), fill=light)
    for _ in range(22):
        x, y = rng.randrange(W), rng.randrange(26)
        d.point((x, y), fill=pale)
    mx, my = (16 + variation * 16, 11 + variation % 2 * 3)
    d.ellipse((mx - 6, my - 6, mx + 6, my + 6), fill=gold)

    def hills(y, color, step=14):
        points = [(x, y + rng.randrange(-8, 9)) for x in range(-step, W + step, step)]
        d.polygon(points + [(W, H), (0, H)], fill=color)

    def shine(x, y):
        d.line((x - 2, y, x + 2, y), fill=pale)
        d.line((x, y - 2, x, y + 2), fill=pale)

    def tree(x, y, height, snow=False):
        d.rectangle((x - 1, y - 4, x + 1, y), fill=dark)
        for layer in range(3):
            top = y - height + layer * height // 5
            radius = max(2, (layer + 2) * height // 11)
            d.polygon(((x, top), (x - radius, top + height // 2),
                       (x + radius, top + height // 2)), fill=dark)
            if snow:
                d.line((x - radius + 2, top + height // 2 - 2, x + radius - 2, top + height // 2 - 2), fill=pale)

    def house(x, y, size):
        d.rectangle((x - size, y - size, x + size, y), fill=mid, outline=dark)
        d.polygon(((x - size - 3, y - size), (x, y - size * 2), (x + size + 3, y - size)), fill=dark)
        d.rectangle((x - 3, y - size + 3, x + 3, y - 3), fill=gold)
        d.line((x, y - size + 3, x, y - 3), fill=dark)

    if group == 0:  # Đường tuyết, lều và cực quang
        hills(34, light)
        for x in (8, 19, 77, 88):
            tree(x, 45, rng.randrange(18, 28), snow=True)
        house(47 + variation * 2, 44, 8 + variation % 2)
        for j in range(3):
            d.arc((2, -12 + j * 2, 83, 27 + j * 3), 15, 157, fill=("#7edccc", "#abf1db", "#64b7be")[j])
        d.line((52, 44, 48 - variation * 5, H), fill=pale, width=3)
    elif group == 1:  # Thuyền giấy trên biển sao
        for y in range(30, H, 5):
            for _ in range(6):
                x = rng.randrange(W)
                d.line((x, y, x + rng.randrange(2, 12), y), fill=rng.choice((dark, light, pale)))
        x = 31 + variation * 8
        d.polygon(((x - 13, 39), (x + 15, 39), (x + 8, 46), (x - 7, 46)), fill=gold)
        d.polygon(((x, 20), (x, 37), (x + 11, 37)), fill=pale)
        d.polygon(((x - 2, 25), (x - 11, 37), (x - 2, 37)), fill=light)
    elif group == 2:  # Đảo bay và khinh khí cầu
        for x, y in ((8, 29), (67, 22), (16, 42), (77, 47)):
            d.ellipse((x, y, x + 20, y + 6), fill=pale)
        x = 38 + variation * 6
        d.ellipse((x - 10, 12, x + 10, 34), fill=gold)
        d.ellipse((x - 4, 12, x + 4, 34), fill=pale)
        d.line((x - 5, 32, x - 3, 39, x + 3, 39, x + 5, 32), fill=dark)
        d.rectangle((x - 4, 39, x + 4, 44), fill=mid, outline=dark)
    elif group == 3:  # Rừng cao và đèn đom đóm
        hills(40, light)
        d.polygon(((45, 41), (51, 41), (70 - variation * 6, H), (29, H)), fill=mid)
        for x in (4, 14, 25, 70, 83, 94):
            tree(x, 48, rng.randrange(28, 42))
        for _ in range(14):
            shine(rng.randrange(22, 75), rng.randrange(20, 53))
    elif group == 4:  # Tiệc bánh bên cửa sổ
        d.rectangle((8, 5, 86, 44), fill=mid, outline=gold, width=2)
        d.rectangle((15, 9, 42, 30), fill=dark)
        shine(21, 13)
        shine(32, 22)
        d.line((28, 9, 28, 30), fill=light)
        d.rectangle((8, 39, 86, 56), fill=dark)
        for x in (21, 47, 72):
            width = 8 + (variation + x) % 4
            d.ellipse((x - 14, 45, x + 14, 50), fill=light)
            d.rectangle((x - width, 35, x + width, 45), fill=gold)
            d.rectangle((x - width, 33, x + width, 36), fill=pale)
            d.line((x, 32, x, 27), fill=pale)
            d.point((x, 26), fill=gold)
    elif group == 5:  # Cá voi ngân hà
        for y in (31, 49):
            d.arc((-8, y - 13, 105, y + 14), 194, 345, fill=light, width=2)
        x = 37 + variation * 5
        d.ellipse((x - 19, 24, x + 13, 43), fill=light)
        d.ellipse((x - 13, 36, x + 8, 43), fill=pale)
        d.polygon(((x + 8, 35), (x + 24, 23), (x + 25, 31),
                   (x + 31, 29), (x + 20, 38)), fill=light)
        d.point((x - 11, 32), fill=dark)
        for x0, y0 in ((x - 8, 18), (x - 3, 13), (x + 2, 17)):
            shine(x0, y0)
    elif group == 6:  # Tàu qua núi ngủ
        hills(28, light, 20)
        hills(41, mid)
        d.line((0, 48, W, 48), fill=pale, width=2)
        x = 12 + variation * 7
        for car in range(3):
            left = x + car * 17
            d.rectangle((left, 34, left + 15, 46), fill=dark)
            d.rectangle((left + 3, 36, left + 9, 40), fill=gold)
            for wheel in (3, 12):
                d.ellipse((left + wheel - 2, 44, left + wheel + 2, 49), fill=dark)
        for j in range(3):
            d.ellipse((x + 45 + 6 * j, 28 - 4 * j, x + 51 + 7 * j, 32 - 4 * j), fill=pale)
    elif group == 7:  # Vườn nấm khổng lồ
        hills(44, dark)
        for x, size in ((18, 11), (53, 15), (78, 10)):
            y = 46 - (x + variation) % 5
            d.rectangle((x - 2, y - size, x + 2, y), fill=pale)
            d.pieslice((x - size, y - size * 2, x + size, y), 180, 360, fill=gold)
            for dx in (-size // 2, 0, size // 2):
                d.rectangle((x + dx, y - size - 5, x + dx + 1, y - size - 4), fill=pale)
        for j in range(6):
            shine(12 + 13 * j, 14 + rng.randrange(15))
    elif group == 8:  # Cung điện pha lê
        hills(48, mid)
        for x, height in ((21, 14), (35, 24), (48, 34), (61, 23), (75, 16)):
            base = 48 - abs(x - 48) // 10
            width = 5 + variation % 3
            d.polygon(((x - width, base), (x - width, base - height + 8), (x, base - height),
                       (x + width, base - height + 8), (x + width, base)), fill=light, outline=pale)
            d.line((x, base - height + 2, x, base - 1), fill=mid)
            shine(x + 8, base - height - 2)
    else:  # Cầu vồng và đàn sao đang bay
        for i, color in enumerate(("#ff9c9c", "#ffd897", "#aae7b8", "#a9dfff", "#c8bef6")):
            d.arc((8 + i * 3, 12 + i * 2, 87 - i * 3, 76 - i * 2), 180, 359, fill=color, width=2)
        for x, y in ((10, 42), (69, 39), (36, 48)):
            d.ellipse((x, y, x + 20, y + 8), fill=pale)
        for j in range(6):
            x, y = 14 + j * 13, 26 - j * 3 + variation % 3
            shine(x, y)
            d.line((x - 6, y + 2, x - 3, y + 1), fill=gold)
    return image


if __name__ == "__main__":
    atlas = Image.new("RGB", (W * 5, H * 10))
    for group in range(10):
        for variation in range(5):
            atlas.paste(scene(group, variation), (W * variation, H * group))
    atlas.save(Path(__file__).resolve().parents[1] / "assets" / "pet-dreams.png", optimize=True)
