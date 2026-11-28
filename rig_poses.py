"""Cử chỉ của từng chi theo loài: đổi tham số khung (lw, rw, lf, rf...) của bảng ANIMS thành động tác của từng lớp.

Mỗi chi nhận một dict: theta (độ, dương = xoè ra ngoài / nhấc đầu mút lên), stretch (giãn dọc trục), widen (nở ngang),
bends (ba góc uốn, rad, dương = cuộn đầu mút theo chiều "ra ngoài / lên"), dx, dy (dời khớp, theo tỉ lệ ô ảnh).
Cú: cánh khép (xoay quanh vai) hoặc một GIAI ĐOẠN xoè lấy từ ảnh tham khảo (`stage`), chân giữ nguyên khi bay. Bạch Tuộc: tay và cụm xúc tu mềm, uốn lượn, cuộn.
"""
import math


def clamp(x, lo, hi):
    return max(lo, min(hi, x))


def limb(theta=0.0, stretch=1.0, widen=1.0, bends=(0.0, 0.0, 0.0), dx=0.0, dy=0.0, taper=0.0, stage=None):
    return dict(theta=float(theta), stretch=float(stretch), widen=float(widen), bends=tuple(bends), dx=float(dx), dy=float(dy),
                taper=float(taper), stage=stage)


def _lr(side):
    return "l" if side < 0 else "r"


# ------------------------------------------------------------------ CÚ
# Cánh cú theo các GIAI ĐOẠN trong ảnh tham khảo của người dùng (assets/rig/owl/stage_<tên>_{l,r}.png, xem tools/owl_art.py): từ cánh khép sát
# thân qua khép nhẹ -> hạ chếch -> xoè chéo xuống -> xoè ngang -> xoè rộng -> giơ cao. Giá trị cánh `lw` / `rw` của khung (24 = khép) chọn giai
# đoạn gần nhất; dưới ngưỡng đầu tiên thì dùng cánh khép của bộ khung (xoay quanh vai như cũ).
OWL_STAGES = ((148.0, "17"), (130.0, "14"), (110.0, "11"), (90.0, "16"), (70.0, "12"), (52.0, "18"), (36.0, "13"))     # (giá trị cánh tối thiểu, giai đoạn)


def owl_stage(val):
    """Tên giai đoạn xoè cánh ứng với giá trị cánh `val`, hoặc None nếu còn khép (dùng cánh khép của bộ khung)."""
    for lo, key in OWL_STAGES:
        if val >= lo:
            return key
    return None


def owl_gestures(name, pose, idx, count, prev):
    limbs, behind = {}, set()
    for side, key in ((-1, "lw"), (1, "rw")):
        val = pose.get(key, 24.0)
        up = val - 24.0
        stage = owl_stage(val)
        theta = max(0.0, up) * 0.70 if stage is None else 0.0          # cánh khép: nhấc nhẹ quanh vai
        bends = (0.0, 0.0, 0.0)
        if name == "shortcut_wipe" and side > 0:                       # cánh phải quét ngang mặt, lau mỏ
            stage = None
            theta = -up * 1.45
            bends = (0.0, -0.12, -0.38)
        limbs["wing_" + _lr(side)] = limb(theta, 1.0, 1.0, bends, stage=stage)
    for side, key in ((-1, "lf"), (1, "rf")):
        step_x, step_y = pose.get(key, (0.0, 0.0))
        step_y = min(step_y, 1.2)                    # chân không thò xa khỏi bụng khi bị xách lên
        limbs["foot_" + _lr(side)] = limb(theta=-step_y * 2.5, dx=step_x / 42.0, dy=step_y / 42.0)
    if name == "fly_carry":                            # gắp bạn: duỗi chân xuống, xoè móng ra
        for side in (-1, 1):
            limbs["foot_" + _lr(side)] = limb(theta=side * 8.0, stretch=1.15, widen=1.12, dx=side * 0.012, dy=0.018)
    return limbs, behind

# ------------------------------------------------------------------ BẠCH TUỘC
OCT_WAVY = ("wave", "happy", "dance", "laugh", "surf", "fall", "jump", "drag", "surprised", "twirl", "spicy", "stretch",
            "shortcut_hold", "climb", "play")


def octopus_gestures(name, pose, idx, count, prev):
    """Bạch tuộc có HAI chi trên (lớp `arm`: hai múi lớn hai bên hông, vai sát thân) và HAI chi dưới (lớp `tentacle`: mỗi bên một cụm gồm
    hai xúc tu gộp lại, gốc sát trục giữa, đầu mút hướng ra ngoài). Tay đưa lên / vẫy / ôm bằng theta; cụm xúc tu dưới bò, nhún, nhấc
    bằng theta và cuộn nhẹ, chỉ uốn ít vì múi mũm mĩm (uốn nhiều sẽ vỡ nét)."""
    limbs, behind = {}, set()
    phase = 2.0 * math.pi * idx / max(count, 1)
    wavy = name in OCT_WAVY
    for side, key in ((-1, "lw"), (1, "rw")):
        val = pose.get(key, 24.0)
        up = val - 24.0
        k = clamp(up / 110.0, 0.0, 1.4)
        # giơ tay: xoay quanh vai nhưng chặn ở ~45° (tiệm cận): xoay tiếp thì lộ gốc tay đang khuất dưới thân; phần còn lại do tay cong mềm
        theta = (ARM_MAX * (1.0 - math.exp(-up / ARM_SOFT)) if up > 0 else up * 0.6) + ARM_REST     # dáng nghỉ: tay hơi xoè ra ngoài
        stretch = 1.0 + 0.04 * k
        widen = 1.0
        arm_ph = phase + (0.0 if side < 0 else 0.6 * math.pi)
        wave = math.sin(arm_ph)
        amp = (0.34 if wavy else 0.18) * (0.4 + k)                     # biên độ vẫy lớn hơn
        # tay có nhiều khớp: sóng chữ S chạy từ vai ra đầu mút (đổi pha theo khung), cuộn dần ở đầu mút khi giơ lên
        bends = joint_bends(arm_ph, amp, 0.10 + 0.28 * k)
        if name in OCT_ACTIVE:                         # hoạt động: tay duỗi ra, ngoe nguẩy, vươn tới chỗ khác thay vì một dáng chữ S
            bends, reach, lean = lively_bends(idx, count, amp * 1.15, side, rest=0.10 + 0.28 * k, seed=0.0)
            if name not in OCT_AIRBORNE:               # đang rơi / nhảy / bị xách: chỉ uốn lượn, không dài thêm (khỏi chạm mép khung)
                stretch += 0.07 * reach
                theta = clamp(theta + 8.0 * lean * (0.4 + reach), -25.0, ARM_MAX)
        if name == "surf":                             # lặn / lướt nửa người: hai tay trúc xuống ngập một phần trong nước, đầu mút vươn chéo ra ngoài và trồi lên mặt nước
            # xúc tu lấp ló: gốc và đoạn giữa trũng xuống dưới mặt nước, đoạn cuối cong lên cho đầu mút ngoi lên; mỗi khung ngoe nguẩy một
            # kiểu (lively_bends, chủ yếu ở nửa ngoài) nên đầu mút lúc ngoi cao, lúc chìm sát mặt nước, lúc quất sang hướng khác
            wig, reach, lean = lively_bends(idx, count, 0.55, side, rest=0.0, seed=0.7)
            n_ = len(wig)
            base = _resample(SURF_ARM_SHAPE, n_)
            bends = tuple(base[i] + wig[i] * (0.15 + 1.1 * ((i + 0.5) / n_) ** 1.5) + 0.05 * reach * ((i + 0.5) / n_) for i in range(n_))
            theta = SURF_ARMS + 4.0 * wave + 7.0 * lean
            stretch = 1.50 + 0.14 * reach            # vươn dài ra hai bên, lúc duỗi dài lúc thu ngắn
        elif name == "greedy":                           # hai tay khép trước ngực xoa xoa nhau
            spin = pose.get("spin", 0)
            theta = -(28.0 + 8.0 * spin)
            stretch, widen = 1.0, 1.0
            bends = fit_bends((0.0, -0.30, -0.55 + 0.10 * spin * (1 if side < 0 else -1)))
        elif name == "shortcut_hold" and side < 0:     # tay trái vắt ngang ngực đỡ mảnh shortcut cạnh miệng
            theta = -55.0 - 5.0 * (idx % 2)
            stretch, widen = 0.92, 1.0
            bends = fit_bends((0.0, -0.15, -0.30 - 0.06 * (idx % 2)))
        elif name in ("eat", "peck", "beg", "stuffed"):  # hai tay ôm lấy đồ ăn / bụng
            theta = -9.0 - 4.0 * ((idx + (side > 0)) % 2)
            stretch, widen = 1.0, 1.0
            bends = fit_bends((0.0, -0.18, -0.40))
        elif name in ("sleep", "sit", "sad", "hungry", "angry"):
            theta = ARM_REST * 0.4
            bends = fit_bends((0.0, -0.06 - 0.04 * wave, -0.14))   # tay rũ, khép nhẹ vào thân
        limbs["arm_" + _lr(side)] = limb(theta, stretch, widen, bends, taper=0.0)
    for side, key in ((-1, "lf"), (1, "rf")):
        step_x, step_y = pose.get(key, (0.0, 0.0))
        lift = min(max(0.0, -step_y), 1.6)              # dương khi nhấc cụm xúc tu lên
        out = 1 if side < 0 else -1                      # chiều "ra ngoài" của bên này
        ph = phase + (0.0 if side < 0 else 0.6 * math.pi) + 0.8 * math.pi
        theta, stretch, dy, dx = LEG_LIFT * lift, 1.0 + 0.03 * lift, -lift / 42.0 * 0.9, step_x / 42.0
        theta += LEG_REST                                # dáng nghỉ: cụm xúc tu hơi choãi ra ngoài
        amp, curl = 0.18, 1.0                           # dáng nghỉ: ngoe nguẩy nhẹ
        if pose.get("sit"):                              # ngồi / nghỉ: hai cụm xoè ra hai bên trải trên sàn
            theta, curl, amp = LEG_SPREAD, 0.6, 0.08
            dx += -out * 0.010
        elif name in ("walk", "run"):                    # bò: cụm xúc tu nhấc luân phiên theo nhịp bước, sóng chạy dọc múi
            amp = 0.27 if name == "walk" else 0.33
        elif name in ("fall", "jump", "drag", "surprised", "startle", "hang"):   # rơi / bị xách: buông thõng, lắc lư
            theta, curl, amp, dy = -14.0 - 5.0 * math.sin(ph), 0.4, 0.34, 0.006
        elif name in ("happy", "dance", "greedy", "laugh", "surf", "twirl", "wave"):     # vui: nhún nhảy xen kẽ
            theta, amp = 6.0 * math.sin(ph) * out, 0.36
        elif name == "sleep":                            # ngủ: trải ra, gần như đứng yên, nhấp nhô theo nhịp thở
            theta, curl, amp = LEG_SPREAD, 0.6, 0.06
            dx += -out * 0.010
        bends = leg_bends(ph, amp, lift, curl)
        if name in OCT_ACTIVE and not pose.get("sit"):   # hoạt động: cụm xúc tu duỗi ra, ngoe nguẩy, với tới nhiều hướng (không cứng dáng chữ S)
            bends, reach, lean = lively_bends(idx, count, amp * 1.3, side, rest=0.28 * curl, seed=1.3)
            wts = [0.3 + (i + 0.5) / len(bends) for i in range(len(bends))]
            bends = tuple(b + 0.22 * lift * w / sum(wts) for b, w in zip(bends, wts))     # nhấc chân thì đầu mút cuộn lên như trước
            if name in ("walk", "run"):                  # bò: chân phải bám sàn nên chỉ duỗi nhẹ
                stretch += 0.05 * reach
            elif name not in OCT_AIRBORNE:
                stretch += 0.12 * reach
                theta += 10.0 * reach * (lean + 0.4)
        limbs["tentacle_" + _lr(side)] = limb(theta, stretch, 1.0, bends, dx, dy, 0.0)
    return limbs, behind


OCT_ACTIVE = ("walk", "run", "happy", "dance", "laugh", "twirl", "wave", "play", "jump", "spicy", "stretch", "climb", "greedy",
              "drag", "fall", "surprised", "startle", "hang")           # đang hoạt động: xúc tu duỗi ra, ngoe nguẩy, vươn tới chỗ khác (không giữ dáng chữ S)


OCT_AIRBORNE = ("jump", "drag", "fall", "surprised", "startle", "hang")


def lively_bends(idx, count, amp, side, rest=0.0, reach_gain=1.0, n=None, seed=0.0):
    """Độ uốn n khớp của xúc tu đang hoạt động. Khác `joint_bends` (một sóng chữ S cố định), ở đây có nhiều thành phần chạy lệch pha:
    - `reach` (0..1) trồi sụt chậm: khi cao, xúc tu duỗi gần thẳng (vươn ra), khi thấp thì cuộn lại như lúc nghỉ;
    - sóng chậm lướt dọc xúc tu và sóng nhanh quất ở nửa ngoài, hai tần số khác nhau nên hình dáng không lặp lại như chữ S;
    - đầu mút hất sang hướng đổi dần (móc câu rồi duỗi ra rồi móc ngược), như đang với tới các điểm khác nhau.
    Tần số nguyên theo khung nên hoạt ảnh vẫn khép vòng liền mạch. Trả về (bends, reach, hướng_vươn)."""
    n = n or SOFT_SEGMENTS
    ph = 2.0 * math.pi * idx / max(count, 1)
    off = seed + (0.0 if side < 0 else 2.1)
    reach = (0.5 + 0.5 * math.sin(ph + off)) * reach_gain
    lean = math.sin(ph + off * 1.7 + 0.9)                                  # hướng vươn: +1 ra ngoài / lên, -1 vào trong
    out = []
    weights = [0.3 + (i + 0.5) / n for i in range(n)]
    total = sum(weights)
    for i in range(n):
        s = (i + 0.5) / n
        base = rest * (1.0 - 0.8 * min(reach, 1.0)) * weights[i] / total
        slow = amp * (4.5 / n) * math.sin(ph + off - 2.0 * math.pi * 1.15 * s) * (0.35 + 0.95 * s)
        lash = amp * 1.35 * (4.5 / n) * math.sin(2.0 * ph + off * 0.6 + 1.3 - 2.0 * math.pi * 0.9 * s) * (0.15 + 1.1 * s * s)
        hook = 0.95 * lean * (s ** 2.4) * (4.0 / n) * 0.55                  # móc đầu mút theo hướng đang vươn tới
        out.append((slow + lash) * (1.0 - 0.45 * min(reach, 1.0)) + base + hook)
    return tuple(out), reach, lean


SOFT_SEGMENTS = 10                                      # số đoạn cung của tay / cụm xúc tu: nhiều đoạn thì đường cong dàn đều, mềm như xúc tu thật


def fit_bends(b3, n=SOFT_SEGMENTS):
    """Nội suy bộ ba độ uốn (gốc, giữa, mút) thành n đoạn; giữ nguyên TỔNG độ cong (mỗi đoạn mang phần nhỏ hơn) nên dáng không đổi, chỉ mượt hơn."""
    xs = [(i + 0.5) / len(b3) for i in range(len(b3))]
    out = []
    for j in range(n):
        s = (j + 0.5) / n
        if s <= xs[0]:
            v = b3[0]
        elif s >= xs[-1]:
            v = b3[-1]
        else:
            k = max(i for i in range(len(xs)) if xs[i] <= s)
            f = (s - xs[k]) / (xs[k + 1] - xs[k])
            v = b3[k] * (1 - f) + b3[k + 1] * f
        out.append(v * len(b3) / n)
    return tuple(out)


SURF_ARM_SHAPE = (0.0, 0.04, 0.14, 0.40, 0.56, 0.60, 0.55)   # dáng chữ U của tay khi lặn: xuống nước rồi cong lên (độ uốn từng đoạn, rad)


def _resample(seq, n):
    """Nội suy tuyến tính dãy độ uốn sang n đoạn, giữ TỔNG độ cong (mỗi đoạn mang phần nhỏ hơn)."""
    out = []
    m = len(seq)
    for j in range(n):
        x = (j + 0.5) / n * m - 0.5
        i = clamp(int(math.floor(x)), 0, m - 2)
        f = clamp(x - i, 0.0, 1.0)
        out.append((seq[i] * (1 - f) + seq[i + 1] * f) * m / n)
    return tuple(out)


SURF_ARMS = 44.0                                      # góc (độ) hai tay khi lặn / lướt nửa người: giơ lên khỏi mặt nước
ARM_REST = 7.0                                            # độ xoè ra (độ) của tay ở dáng nghỉ
LEG_REST = 6.0                                            # độ choãi ra (độ) của cụm xúc tu dưới ở dáng nghỉ
ARM_MAX = 70.0                                          # góc giơ tay tối đa (độ) quanh vai
ARM_SOFT = 48.0                                           # độ cong của đường tiệm cận (nhỏ = đạt góc tối đa sớm)
LEG_LIFT = 13.0                                          # độ nhấc (độ) của cụm xúc tu dưới theo mỗi đơn vị bước chân
LEG_SPREAD = -8.0                                        # độ hạ (độ, âm = hạ đầu mút xuống sàn) khi ngồi / ngủ: trải phẳng, loe ra hai bên


def joint_bends(phase, amp, curl=0.0, n=SOFT_SEGMENTS):
    """Độ uốn của n khớp dọc một xúc tu (rad): tổng độ cuộn `curl` dồn dần về đầu mút + sóng chữ S chạy từ gốc ra mút (biên độ tăng dần,
    đổi pha theo khung) nên các khớp cong lệch nhau, xúc tu uốn lượn thay vì cứng đơ như một thanh."""
    weights = [0.3 + (i + 0.5) / n for i in range(n)]
    total = sum(weights)
    out = []
    for i in range(n):
        s = (i + 0.5) / n
        wave = amp * (4.5 / n) * math.sin(phase - 2.0 * math.pi * 1.15 * s) * (0.35 + 0.95 * s)
        out.append(curl * weights[i] / total + wave)
    return tuple(out)


def leg_bends(phase, amp, lift=0.0, curl=1.0, n=SOFT_SEGMENTS):
    """Độ uốn các khớp của cụm xúc tu dưới: dáng nghỉ (đầu mút cuộn nhẹ lên) x curl + cuộn thêm khi nhấc + sóng chữ S chạy dọc."""
    return joint_bends(phase, amp, 0.28 * curl + 0.22 * lift, n)

GESTURES = {"owl": owl_gestures, "octopus": octopus_gestures}
