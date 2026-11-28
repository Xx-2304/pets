"""Kiểm tra bộ khung có lớp của Cú và Bạch Tuộc (rig_build.py, rig_poses.py, pet_rig.py).
Chạy:  .venv\\Scripts\\python.exe -m unittest tests.test_rig -v
"""
import math
import os
import sys
import tempfile
import time
import unittest
from pathlib import Path
from unittest.mock import patch

_TMP = tempfile.TemporaryDirectory()
os.environ["PENGUINPET_DATA"] = _TMP.name
os.environ["PENGUINPET_TEST"] = "1"
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import numpy as np  # noqa: E402
from PIL import Image  # noqa: E402
from PyQt5 import QtCore, QtGui, QtWidgets  # noqa: E402

import pet as P  # noqa: E402
import pet_rig  # noqa: E402
import rig_build  # noqa: E402
import rig_poses  # noqa: E402

_app = None
SPECIES = ("owl", "octopus")


def setUpModule():
    global _app
    QtWidgets.QApplication.setAttribute(QtCore.Qt.AA_DisableHighDpiScaling, True)
    _app = QtWidgets.QApplication.instance() or QtWidgets.QApplication(sys.argv)
    _app.setQuitOnLastWindowClosed(False)


def to_array(pixmap):
    img = pixmap.toImage().convertToFormat(QtGui.QImage.Format_RGBA8888)
    return np.frombuffer(img.constBits().asstring(img.byteCount()), np.uint8).reshape(img.height(), img.width(), 4)


def reference_tile(species):
    spec = rig_build.SPECS[species]
    with Image.open(rig_build.ASSETS / spec["reference"]) as sheet:
        t = sheet.width // 4
        tile = np.asarray(sheet.convert("RGBA").crop((0, 0, t, sheet.height))).copy()
    tile[..., 3] = np.where(tile[..., 3] >= 96, 255, 0)
    tile[tile[..., 3] == 0] = 0
    return tile


class TestLayers(unittest.TestCase):
    def test_layers_stack_back_into_the_reference(self):
        for sp in SPECIES:
            if sp == "owl":                                      # thân cú được nới theo khuôn chung của heo / cánh cụt (rig_build.fatten_to_mold) nên không còn trùng ảnh mẫu
                continue
            layers, meta = rig_build.load_layers(sp)
            ref = reference_tile(sp)
            comp = np.zeros_like(ref)
            for part in meta["z"]:
                for name in (["body_open"] if part == "body" else [k for k in layers if k.split("_")[0] == part]):
                    m = layers[name][..., 3] > 0
                    comp[m] = layers[name][m]
            # chi đã vẽ lại (xúc tu Bạch Tuộc) thì bỏ qua vùng gốc của nó; mọi chỗ còn lại phải khớp từng điểm ảnh
            skip = np.zeros(ref.shape[:2], bool)
            for key, spec in rig_build.SPECS[sp].items():
                if isinstance(spec, dict) and "soft" in spec:
                    for mirror in (False, True):
                        skip |= rig_build._poly_mask(ref.shape[1::-1], spec["polygon"], mirror)
                    for name in layers:
                        if name.startswith(key + "_"):
                            skip |= layers[name][..., 3] > 0
                    skip[int(.70 * ref.shape[0]):] = True            # dải đáy: xúc tu cũ đã cắt (cả vùng mọc thêm) và vẽ lại
            if any(isinstance(s, dict) and "soft" in s for s in rig_build.SPECS[sp].values()):
                grown = skip.astype(np.uint8)                        # vùng cắt còn "mọc" thêm vài px ra ngoài đa giác: nới vùng bỏ qua
                for _ in range(14):
                    grown = np.maximum.reduce([grown] + [pet_rig._shift(grown, dy, dx) for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1))])
                skip |= grown > 0
            # bạch tuộc: đã lấp hai khe hẹp bên sườn thân và bo tròn góc nối tay (rig_build.fill_row_gaps / round_corner) nên cho lệch dưới 1,5% điểm ảnh
            diff = (comp[~skip] != ref[~skip]).any(axis=1).mean()
            self.assertLess(diff, 0.015, f"{sp}: chồng các lớp không ra đúng ảnh mẫu")

    def test_limbs_are_cut_out_of_the_body_and_do_not_overlap(self):
        for sp in SPECIES:
            layers, meta = rig_build.load_layers(sp)
            body = layers["body_open"][..., 3] > 0
            seen = np.zeros_like(body)
            for name in meta["limbs"]:
                if name.startswith("tentacle"):                     # xúc tu vẽ lại nằm sau tay: được phép chồng lên đầu tay
                    continue
                m = layers[name][..., 3] > 0
                self.assertFalse((m & seen).any(), f"{sp}: lớp {name} chồng lên lớp khác")
                seen |= m
            self.assertGreaterEqual(len(meta["limbs"]), 4)
            # thân không còn dính phần giữa của cánh/tay: chỗ vai không được thủng (vá bằng thân khuất)
            h, w = body.shape
            self.assertTrue(body[int(.30 * h):int(.60 * h), int(.35 * w):int(.65 * w)].all(), f"{sp}: thân bị thủng ở giữa mặt")

    def test_every_body_variant_has_the_same_silhouette_under_the_limbs(self):
        for sp in SPECIES:
            layers, _ = rig_build.load_layers(sp)
            base = layers["body_open"][..., 3] > 0
            for v in rig_build.VARIANTS[1:]:
                diff = (layers[f"body_{v}"][..., 3] > 0) ^ base
                self.assertLess(diff.sum(), 0.002 * base.size, f"{sp}: biến thể {v} lệch hình dáng thân")

    def test_limb_axes_are_mirrored(self):
        for sp in SPECIES:
            _, meta = rig_build.load_layers(sp)
            for key, info in meta["limbs"].items():
                if key.endswith("_l"):
                    other = meta["limbs"][key[:-2] + "_r"]
                    self.assertAlmostEqual(info["pivot"][0] + other["pivot"][0], 1.0, places=6)
                    self.assertAlmostEqual(info["axis"][0], -other["axis"][0], places=6)
                    self.assertAlmostEqual(info["axis"][1], other["axis"][1], places=6)


class TestArcMath(unittest.TestCase):
    def test_arc_inverse_matches_forward_chain(self):
        """Tính xuôi một điểm (độ dài s, lệch ngang t) lên cung rồi tính ngược phải ra đúng (s, t)."""
        rng = np.random.RandomState(3)
        for k in (0.0, 0.004, -0.007, 0.02):
            z0, phi = complex(40, 60), 1.1
            sigma = rng.uniform(0, 30, 50)
            t = rng.uniform(-6, 6, 50)
            e0 = complex(math.cos(phi), math.sin(phi))
            if abs(k) < 1e-5:
                q = z0 + e0 * (sigma + 1j * t)
            else:
                q = z0 + e0 * ((np.exp(1j * k * sigma) - 1) / (1j * k) + 1j * t * np.exp(1j * k * sigma))
            s2, t2, ok = pet_rig._arc_inverse(q, z0, phi, k, -1, 40)
            self.assertTrue(ok.all())
            np.testing.assert_allclose(s2, sigma, atol=1e-6)
            np.testing.assert_allclose(t2, t, atol=1e-6)


class TestFrames(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.main = P.Pet(_app)
        TestFrames.main_pet = cls.main
        cls.pets = {sp: P.Pet(_app, sp, main=cls.main) for sp in SPECIES}

    @classmethod
    def tearDownClass(cls):
        for p in [cls.main, *cls.pets.values()]:
            p.t_main.stop()
            p.t_surf.stop()
            p.t_slow.stop()
            p.close()

    def test_every_animation_is_built_with_all_frames(self):
        for sp, pet in self.pets.items():
            for name, poses in pet.spr.ANIMS.items():
                if name in ("curl", "tuck", "slide"):
                    continue
                self.assertIn(name, pet.frames, f"{sp}: thiếu động tác {name}")
                self.assertEqual(len(pet.frames[name]), len(poses), f"{sp}/{name}: sai số khung")

    def test_no_frame_touches_the_canvas_edge_at_any_weight(self):
        for sp, pet in self.pets.items():
            for lv in range(4):
                pet._set_fat_level(lv)
                for name, frames in pet.frames.items():
                    for pair in frames:
                        for pix in pair[:2]:
                            a = to_array(pix)[..., 3] > 0
                            edge = a[0].any() or a[-1].any() or a[:, 0].any() or a[:, -1].any()
                            self.assertFalse(edge, f"{sp}/{name}: hình chạm mép khung ở mức béo {lv}")
            pet._set_fat_level(0)

    def test_mouth_anchor_sits_on_the_real_beak_and_mouth(self):
        """Chi tiết ăn uống vẽ theo điểm neo miệng: điểm neo phải nằm đúng chỗ mỏ (cú) / miệng (bạch tuộc) trong khung."""
        probes = {"owl": lambda r, g, b: (r > 225) & (g > 120) & (g < 180) & (b < 60),
                  "octopus": lambda r, g, b: (r > 120) & (r < 170) & (g < 45) & (b < 45)}
        for sp, pet in self.pets.items():
            im = to_array(pet.frames["idle"][0][0]).astype(int)
            h, w = im.shape[:2]
            cols = slice(w // 2 - 2 * pet.n, w // 2 + 2 * pet.n)
            hit = probes[sp](im[..., 0], im[..., 1], im[..., 2])[:int(h * .80), cols]
            rows = np.flatnonzero(hit.any(axis=1))
            self.assertGreater(len(rows), 0, sp)
            anchor = h - round(pet.sprite_margin + (1 - pet.spr.MOUTH_V) * pet.spr.IDLE_HEIGHT * pet.n)
            self.assertTrue(rows.min() - 4 <= anchor <= rows.max() + 4, f"{sp}: neo miệng {anchor} lệch khỏi {rows.min()}..{rows.max()}")

    def test_owl_grips_with_extended_feet_when_carrying_a_friend(self):
        from types import SimpleNamespace
        owl, other = self.pets["owl"], self.main
        self.assertIn("fly_carry", owl.frames)
        owl.state, saved = "fly", owl.state
        try:
            owl.friends = SimpleNamespace(members=[owl, other])
            self.assertEqual(owl.cur_anim(), "fly")
            other.hang_on = owl
            self.assertEqual(owl.cur_anim(), "fly_carry")
        finally:
            other.hang_on = None
            owl.state = saved
            owl.friends = None
        fly = to_array(owl.frames["fly"][1][0])
        carry = to_array(owl.frames["fly_carry"][1][0])
        mid = slice(carry.shape[1] // 2 - owl.n * 10, carry.shape[1] // 2 + owl.n * 10)        # chỉ xét dải giữa (chân); cánh quạt buông xuống hai bên có thể thấp hơn chân
        self.assertGreater((carry[:, mid, 3] > 0).any(axis=1).nonzero()[0].max(), (fly[:, mid, 3] > 0).any(axis=1).nonzero()[0].max(),
                           "khi gắp bạn, chân phải thòng xuống thấp hơn khi bay một mình")

    def test_no_stray_pixels_in_any_frame(self):
        """Mọi khung của Cú và Bạch Tuộc: không có điểm cô lập, cụm nhỏ rời hay lỗ 1 px bị bao kín."""
        shift = pet_rig._shift
        for sp, pet in self.pets.items():
            for name, frames in pet.frames.items():
                for i, pair in enumerate(frames):
                    for pix in pair[:2]:
                        al = to_array(pix)[..., 3] > 0
                        n8 = sum(shift(al.astype(np.uint8), dy, dx) for dy in (-1, 0, 1) for dx in (-1, 0, 1) if dy or dx)
                        self.assertFalse((al & (n8 == 0)).any(), f"{sp}/{name}[{i}]: điểm cô lập")
                        n4 = sum(shift(al.astype(np.uint8), dy, dx) for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)))
                        self.assertFalse((~al & (n4 == 4)).any(), f"{sp}/{name}[{i}]: lỗ 1 px")

    def test_eye_boxes_are_small_and_symmetric(self):
        """Hai mắt đo trên ảnh mẫu phải nhỏ và cân đối (một lần vùng dò lọt viền thân làm mắt to bất thường, phủ kem lên cả mặt)."""
        for sp, pet in self.pets.items():
            rig = TestSpeciesQuirks._rig(None, pet)
            (lx, ly, lw, lh), (rx, ry, rw, rh) = rig.eyes[-1], rig.eyes[1]
            self.assertLess(max(lw, lh, rw, rh), 0.08 * rig.hk, sp)
            self.assertAlmostEqual(lx + rx, rig.wk, delta=0.03 * rig.wk, msg=sp)
            self.assertAlmostEqual(ly, ry, delta=0.03 * rig.hk, msg=sp)

    def test_closed_eyes_are_clean_arcs_not_the_reference_tile(self):
        """Nháy mắt và mắt cười vẽ bằng cung sạch: không còn vòng vàng hay vết vuông mờ của ô nhắm mắt trong ảnh mẫu."""
        owl = self.pets["owl"]
        amber = lambda im: ((im[..., 0] > 240) & (im[..., 1] > 170) & (im[..., 1] < 215) & (im[..., 2] < 90) & (im[..., 3] > 0)).sum()
        opened, blink = to_array(owl.frames["idle"][0][0]).astype(int), to_array(owl.frames["idle"][0][1]).astype(int)
        self.assertLess(amber(blink), amber(opened) * 0.85)          # còn mỏ hổ phách; vòng mắt mảnh biến mất
        happy = to_array(owl.frames["happy"][0][0]).astype(int)
        self.assertLess(amber(happy), amber(opened) * 0.85)

    def test_owl_spread_wings_show_a_slim_torso_like_the_penguin(self):
        """Dang cánh: thân lộ ra gọn như cánh cụt (trước đây lộ cả dải sườn rộng làm thân to quá)."""
        def torso_width(pet, name):
            """Bề ngang dải bụng kem liền quanh trục giữa ở giữa bụng (cánh nâu xoè ra hai bên không tính)."""
            im = to_array(pet.frames[name][0][0]).astype(int)
            c = im.shape[1] // 2
            light = lambda row: (im[row, ..., 3] > 0) & (im[row, ..., 0] > 200) & (im[row, ..., 1] > 138) & (im[row, ..., 2] > 90)
            belly = np.flatnonzero((im[:, c, 3] > 0) & (im[:, c, 0] > 200) & (im[:, c, 1] > 138) & (im[:, c, 2] > 90))   # các hàng bụng sáng ở trục giữa
            r = int(belly.min() + 0.78 * (belly.max() - belly.min()))                                   # đủ thấp để nằm trong bụng (phía trên là mặt kem)
            cream = light(r)
            lo = hi = c
            while lo > 0 and cream[lo - 1]:
                lo -= 1
            while hi < len(cream) - 1 and cream[hi + 1]:
                hi += 1
            return hi - lo + 1
        owl = self.pets["owl"]
        idle = torso_width(owl, "idle")
        self.assertGreater(idle, 6)
        for name in ("happy", "stretch", "fly"):
            self.assertLessEqual(torso_width(owl, name), idle * 1.2, f"thân cú khi {name} bị to ra so với lúc đứng yên")

    def test_expressions_use_the_same_vocabulary_as_pig_and_penguin(self):
        """Buồn, giận, ngạc nhiên, chóng mặt, ăn cay, cười, ăn: mỗi biểu cảm phải đổi hẳn vùng mặt so với lúc bình thường."""
        for sp, pet in self.pets.items():
            def face(name, idx=0):
                im = to_array(pet.frames[name][idx][0]).astype(int)
                rows = np.flatnonzero((im[..., 3] > 0).any(axis=1))
                top, h = rows.min(), rows.max() - rows.min()
                cols = slice(im.shape[1] // 2 - int(h * .45), im.shape[1] // 2 + int(h * .45))
                return im[top + int(h * .20):top + int(h * .66), cols]
            base = face("idle")

            def same(a, b):                                          # các khung có bề rộng khác nhau một chút: cắt về cỡ chung
                hh, ww = min(a.shape[0], b.shape[0]), min(a.shape[1], b.shape[1])
                return a[:hh, :ww], b[:hh, :ww]
            for name in ("sad", "angry", "surprised", "dizzy", "spicy", "laugh", "eat"):
                a, b = same(face(name), base)
                diff = (np.abs(a - b).sum(axis=2) > 60).sum()
                self.assertGreater(diff, 60, f"{sp}: biểu cảm {name} gần như không khác lúc bình thường")
            flushed = lambda a: int(((a[..., 0] > 225) & (a[..., 1] > 120) & (a[..., 1] < 185) & (a[..., 2] > 105) & (a[..., 2] < 200)).sum())
            self.assertGreater(flushed(face("spicy")), flushed(base) + 60, f"{sp}: ăn cay phải đỏ mặt")
            dark_red = lambda a: int(((a[..., 0] > 120) & (a[..., 0] < 175) & (a[..., 1] < 50) & (a[..., 2] < 60)).sum())
            if sp != "owl":                                          # cú chỉ có mỏ, không có miệng
                self.assertGreater(dark_red(face("laugh")), dark_red(base), f"{sp}: cười phải há miệng có lòng đỏ")
        owl_idle = to_array(self.pets["owl"].frames["happy"][0][0]).astype(int)           # ảnh tham khảo của cú không có má hồng khi đứng yên; chỉ ửng khi vui / nhắm mắt
        pink = ((owl_idle[..., 0] > 225) & (owl_idle[..., 1] > 130) & (owl_idle[..., 1] < 165) & (owl_idle[..., 2] > 105) & (owl_idle[..., 2] < 140)).sum()
        self.assertGreater(pink, 20, "cú phải có má hồng như heo và cánh cụt")

    def test_blink_frames_differ_only_in_the_eyes(self):
        for sp, pet in self.pets.items():
            a, b = (to_array(x) for x in pet.frames["idle"][0][:2])
            same = (a == b).all(axis=2)
            ys, xs = np.nonzero(~same)
            self.assertGreater(len(ys), 0)
            h = a.shape[0]
            span = (ys.max() - ys.min()) / h
            self.assertLess(span, 0.30, f"{sp}: nháy mắt làm đổi cả những phần ngoài mắt")

    def _rig(self, pet):
        pix = pet.frames["idle"][0][0]
        return pet_rig.Rig(pet.species, (pix.width(), pix.height()), pet.sprite_baseline, pet.spr.IDLE_HEIGHT * pet.n, 0.0)

    def test_limbs_follow_the_pose_not_the_body(self):
        """Hạ tay xuống hay giơ tay lên chỉ đổi lớp chi: phần đầu giữa mặt phải trùng khít từng điểm ảnh."""
        for sp, pet in self.pets.items():
            rig = self._rig(pet)
            base = dict(pet.spr.ANIMS["idle"][0][0])
            down = rig.render("t", base | {"lw": 24, "rw": 24}, 0, False, 0, 1, None)
            up = rig.render("t", base | {"lw": 110, "rw": 110}, 0, False, 0, 1, None)
            h = down.shape[0]
            head_rows = slice(int(h * .05), int(h * .45))
            cols = slice(down.shape[1] // 2 - 20, down.shape[1] // 2 + 20)
            self.assertTrue(np.array_equal(down[head_rows, cols], up[head_rows, cols]), f"{sp}: đầu bị ảnh hưởng khi giơ tay")
            self.assertGreater(((down != up).any(axis=2)).sum(), 400, f"{sp}: giơ tay không làm đổi hình")

    def test_rest_pose_reproduces_the_reference_art(self):
        """Tư thế nghỉ (tay buông, chân yên) dựng từ các lớp phải giống ảnh mẫu thu nhỏ: sai khác chỉ ở mép."""
        for sp, pet in self.pets.items():
            rig = self._rig(pet)
            pose = dict(pet.spr.ANIMS["idle"][0][0])
            out = rig.render("idle", pose, 0, False, 0, 1, None)
            ref = reference_tile(sp)
            small = np.asarray(Image.fromarray(ref, "RGBA").resize((rig.width, rig.height), Image.LANCZOS))
            ys, xs = np.nonzero(out[..., 3] > 0)
            oy, ox = ys.min(), int(round(out.shape[1] / 2 - rig.width / 2))      # căn theo tâm khung (cánh Cú mảnh nên mép trái không còn là mép ảnh mẫu)
            crop = out[oy:oy + rig.height, ox:ox + rig.width]
            both = (crop[..., 3] > 0) & (small[:crop.shape[0], :crop.shape[1], 3] > 128) if crop.shape[:2] == small.shape[:2] else None
            self.assertIsNotNone(both, f"{sp}: kích thước dựng khác ảnh mẫu")
            diff = np.abs(crop[..., :3].astype(int) - small[..., :3].astype(int)).sum(axis=2)
            if sp == "owl":                                      # cánh Cú xếp mảnh hơn ảnh mẫu (cho dáng gọn): bỏ hai bên thân khi so
                both[:, :int(rig.width * .27)] = False
                both[:, int(rig.width * .73):] = False
            both[int(rig.height * .78):] = False                 # đáy: xúc tu Bạch Tuộc đã vẽ lại nên không so với ảnh mẫu
            if sp == "octopus":                                  # hai tay cũng vẽ lại (cùng kiểu xúc tu): chỉ so phần đầu và mặt
                both[:, :int(rig.width * .32)] = False
                both[:, int(rig.width * .68):] = False
            self.assertLess((diff[both] > 150).mean(), 0.30 if sp == "owl" else 0.12, f"{sp}: tư thế nghỉ lệch khỏi ảnh mẫu")   # cú đã tạo khối 3D, vẽ lại bụng và mắt


class TestSpeciesQuirks(unittest.TestCase):
    """Hành vi đúng tập tính mà vẫn giữ tính cách: cú lười (ngủ gật, rỉa lông, nghiêng đầu), bạch tuộc tham lam (đếm xu)."""

    @classmethod
    def setUpClass(cls):
        cls.main = P.Pet(_app)
        cls.pig = P.Pet(_app, "pig", main=cls.main)
        cls.owl = P.Pet(_app, "owl", main=cls.main)
        cls.oct = P.Pet(_app, "octopus", main=cls.main)

    @classmethod
    def tearDownClass(cls):
        for p in (cls.main, cls.pig, cls.owl, cls.oct):
            p.t_main.stop()
            p.t_surf.stop()
            p.t_slow.stop()
            p.close()

    def _rig(self, pet):
        pix = pet.frames["idle"][0][0]
        return pet_rig.Rig(pet.species, (pix.width(), pix.height()), pet.sprite_baseline, pet.spr.IDLE_HEIGHT * pet.n, 0.0)

    def test_owl_has_its_own_quirk_animations(self):
        self.assertEqual(len(self.owl.frames["nod"]), 6)
        for name in ("tilt", "preen"):
            self.assertNotIn(name, self.owl.frames, "đã bỏ động tác nghiêng đầu và rỉa lông của cú")
        self.assertNotIn("nod", self.oct.frames)

    def test_owl_takeoff_landing_and_spread_animations(self):
        owl = self.owl
        for name, count in (("takeoff", 8), ("landing", 8), ("spread", 12)):
            self.assertEqual(len(owl.frames[name]), count)

        def width(pix):
            img = pix.toImage().convertToFormat(QtGui.QImage.Format_RGBA8888)
            a = np.frombuffer(img.constBits().asstring(img.byteCount()), np.uint8).reshape(img.height(), img.width(), 4)
            cols = np.flatnonzero((a[..., 3] > 0).any(axis=0))
            return int(cols.max() - cols.min())
        self.assertGreater(width(owl.frames["takeoff"][7][0]), width(owl.frames["takeoff"][0][0]) * 1.3, "cất cánh: cuối cùng cánh phải xoè rộng")
        self.assertGreater(width(owl.frames["landing"][0][0]), width(owl.frames["landing"][7][0]) * 1.3, "hạ cánh: cánh thu dần rồi khép")
        owl.on = ("g", 0)
        owl._set("idle", 1.0)
        owl.start_fly(dict(x=owl.px + 200, key=("g", 0), y=None, tol=16, until=time.time() + 5, finished=False, done=False))
        self.assertEqual(owl.cur_anim(), "takeoff")                  # vừa rời bề mặt: xoè cánh
        owl.takeoff_until = 0.0
        self.assertEqual(owl.cur_anim(), "fly")                      # sau đó vỗ cánh như cũ
        owl.fly_goal = None
        owl.on = ("g", 0)
        owl._set("idle", 1.0)
        owl.do_spread()
        self.assertEqual(owl.cur_anim(), "spread")
        owl.particles.clear()
        for _ in range(12):
            owl.burst_t = 0.0
            owl._burst_fx(0.02)
        kinds = {q["kind"] for q in owl.particles}
        self.assertTrue({"cloud", "feather", "spark"} & kinds, "dang cánh: có mây bụi, lông vũ rụng hoặc sao lấp lánh")
        self.assertNotIn("arc", kinds)
        owl._set("idle", 1.0)
        owl.particles.clear()
        owl._burst_fx(0.02)
        self.assertFalse(owl.particles, "đứng yên bình thường thì không có hiệu ứng cánh")

    def test_quirk_overrides_the_drawn_animation_but_not_the_state(self):
        owl = self.owl
        owl.on = ("g", 0)
        owl._quirk("nod", "sit", 3.0)
        self.assertEqual(owl.state, "sit")                          # vẫn là trạng thái ngồi: các cảnh chung coi như đang rảnh
        self.assertEqual(owl.cur_anim(), "nod")
        owl.quirk = ("nod", 0.0)                                    # hết hạn
        self.assertEqual(owl.cur_anim(), "sit")
        owl._quirk("nod", "sit", 3.0)
        owl._set("walk", 1.0)                                      # đổi trạng thái thì thôi biến thể
        self.assertIsNone(owl.quirk)

    def test_lazy_owl_picks_quirks_and_never_runs(self):
        owl = self.owl
        owl.cfg["sleepy"] = False
        owl.cfg["follow_mouse"] = False
        owl.st["energy"] = 80
        owl.on = ("g", 0)
        seen = {}

        def capture(names, weights, k=1):
            seen.update(dict(zip(names, weights)))
            return ["nod"]

        with patch("pet.random.choices", side_effect=capture):
            owl._pick()
        self.assertEqual(owl.quirk[0], "nod")
        self.assertEqual(seen["run"], 0.0)                          # lười: không bao giờ chạy
        self.assertGreater(seen["nod"], seen["walk"])               # gà gật nhiều hơn đi bộ
        self.assertNotIn("preen", seen)
        self.assertNotIn("tilt", seen)
        self.assertNotIn("count", seen)

    def test_greedy_octopus_counts_its_coins(self):
        octo = self.oct
        octo.cfg["sleepy"] = False
        octo.cfg["follow_mouse"] = False
        octo.st["energy"] = 80
        octo.st["coins"] = 37
        octo.on = ("g", 0)
        octo.foods.clear()
        octo.chain = 0
        seen = {}

        def capture(names, weights, k=1):
            seen.update(dict(zip(names, weights)))
            return ["count"]

        with patch("pet.random.choices", side_effect=capture):
            octo._pick()
        self.assertEqual(octo.state, "greedy")
        self.assertEqual(octo.cur_anim(), "greedy")
        self.assertIn("37", octo.cur_bubble or "")
        broke = dict(seen)
        octo.st["coins"] = 0
        octo.on = ("g", 0)
        with patch("pet.random.choices", side_effect=capture):
            octo._pick()
        self.assertGreater(broke["count"], seen["count"])           # có kho báu thì đếm nhiều hơn
        self.assertNotIn("count", {k for k in ()})                  # (giữ chỗ)

    def test_coin_eyes_spin_cover_the_black_eye_and_never_blink(self):
        octo = self.oct
        eye_rows = {}
        for i, (open_px, blink_px, _d) in enumerate(octo.frames["greedy"]):
            a, b = to_array(open_px), to_array(blink_px)
            self.assertTrue(np.array_equal(a, b), "đang nhặt xu thì không được nháy mắt")
            gold = (a[..., 0] > 230) & (a[..., 1] > 170) & (a[..., 1] < 225) & (a[..., 2] < 110) & (a[..., 3] > 0)
            eye_rows[i] = int(gold.sum())
        self.assertGreater(eye_rows[0], eye_rows[1] * 1.2)          # xu đầy rộng hơn xu nghiêng
        self.assertGreater(eye_rows[1], eye_rows[2] * 1.2)          # xu nghiêng rộng hơn cạnh xu
        self.assertEqual(eye_rows[1], eye_rows[3])                  # nhịp xoay đối xứng
        rig = self._rig(octo)
        dark = []
        for side in (-1, 1):
            cx, cy, hw, hh = rig.eyes[side]
            dark.append((cx, cy))
        pose = octo.spr.ANIMS["greedy"][0][0]
        out = rig.render("greedy", pose, 0, False, 0, 4, None)
        plain = rig.render("greedy", dict(pose, eyes="open"), 0, False, 0, 4, None)
        h, w = out.shape[:2]
        black = lambda im: ((im[..., 0] < 60) & (im[..., 1] < 60) & (im[..., 2] < 70) & (im[..., 3] > 0))[int(h * .35):int(h * .62), int(w * .3):int(w * .7)].sum()
        self.assertLess(black(out), black(plain) * 0.2, "mắt đen vẫn lộ dưới đồng xu")

    def test_half_lid_covers_the_upper_half_of_the_eye_only(self):
        for sp, pet in (("owl", self.owl), ("octopus", self.oct)):
            rig = self._rig(pet)
            base = dict(pet.spr.ANIMS["idle"][0][0])
            open_ = rig.render("t", dict(base, eyes="open"), 0, False, 0, 1, None)
            half = rig.render("t", dict(base, eyes="half"), 0, False, 0, 1, None)
            diff = (open_ != half).any(axis=2)
            ys, xs = np.nonzero(diff)
            self.assertGreater(len(ys), 40, f"{sp}: mi mắt không vẽ gì")
            cx = open_.shape[1] / 2
            self.assertTrue((np.abs(xs - cx) < open_.shape[1] * .28).all(), f"{sp}: mi mắt lan ra ngoài vùng mặt")
            self.assertLess(ys.max() - ys.min(), open_.shape[0] * .18, f"{sp}: mi mắt quá cao")

    def test_head_tilt_moves_the_head_not_the_feet(self):
        rig = self._rig(self.owl)
        base = dict(self.owl.spr.ANIMS["idle"][0][0])
        a = rig.render("t", base, 0, False, 0, 1, None)
        b = rig.render("t", dict(base, tilt=3.2), 0, False, 0, 1, None)

        def centre(img, rows):
            xs = np.nonzero(img[rows, :, 3] > 0)[1]
            return xs.mean()

        h = a.shape[0]
        top = slice(int(h * .20), int(h * .30))
        feet = slice(int(h * .86), int(h * .90))
        self.assertGreater(abs(centre(b, top) - centre(a, top)), 2.0)
        self.assertAlmostEqual(centre(b, feet), centre(a, feet), delta=0.6)

    def test_sleeping_octopus_shifts_colour_but_keeps_its_shape(self):
        octo = self.oct
        pix = octo.frames["sleep"][0][0]
        octo.t = 0.0
        first = octo._dream_tint(pix)
        octo.t = 40.0
        later = octo._dream_tint(pix)
        a, b, c = to_array(pix), to_array(first), to_array(later)
        self.assertTrue(np.array_equal(a[..., 3], b[..., 3]))
        self.assertFalse(np.array_equal(a, b))
        self.assertFalse(np.array_equal(b, c), "màu da phải đổi theo thời gian")

    def test_octopus_colour_change_is_gradual_not_stepped(self):
        """Đổi màu liên tục: hai thời điểm sát nhau thì khác rất ít, và màu trôi đều (không có bước nhảy đột ngột)."""
        octo = self.oct
        pix = octo.frames["sleep"][0][0]
        mask = to_array(pix)[..., 3] > 0
        means = []
        for i in range(60):
            octo.t = 5.0 + i * 0.25
            img = to_array(octo._dream_tint(pix)).astype(float)
            means.append(img[mask][:, :3].mean(axis=0))
        steps = [float(np.abs(means[i + 1] - means[i]).sum()) for i in range(len(means) - 1)]
        self.assertLess(max(steps), 3.0, f"màu da nhảy đột ngột: {max(steps):.2f}")
        self.assertGreater(float(np.abs(means[-1] - means[0]).sum()), 1.0, "màu da không đổi theo thời gian")
        # vẫn nằm trong dải tím - hồng - lam: kênh xanh lục không bao giờ trội hơn cả đỏ lẫn xanh lam (không bị xám xanh lục)
        for m in means:
            self.assertLess(m[1], max(m[0], m[2]) - 20)

    def test_sleep_and_rest_match_pig_and_penguin(self):
        """Ngủ / nghỉ giống Heo và Cánh Cụt: dùng chung bảng khung ngủ (tư thế ngồi gọn, đầu cúi, thở nhẹ), không bị dẹp bẹt,
        mắt là vạch ngắn che hẳn mắt cũ, chân vẫn thấy."""
        height = lambda pet, name: int(np.ptp(np.flatnonzero((to_array(pet.frames[name][0][0])[..., 3] > 0).any(axis=1))))
        pig_ratio = height(self.pig, "sleep") / height(self.pig, "sit")
        for sp, pet in (("owl", self.owl), ("octopus", self.oct)):
            self.assertEqual(pet.spr.ANIMS["sleep"], self.pig.spr.ANIMS["sleep"], f"{sp}: bảng khung ngủ phải giống heo / cánh cụt")
            self.assertEqual(len(pet.frames["sleep"]), 2, sp)
            ratio = height(pet, "sleep") / height(pet, "sit")
            self.assertAlmostEqual(ratio, pig_ratio, delta=0.06, msg=f"{sp}: ngủ bị dẹp khác heo (tỉ lệ {ratio:.2f} so với {pig_ratio:.2f})")
        owl_sleep = to_array(self.owl.frames["sleep"][1][0]).astype(int)
        owl_idle = to_array(self.owl.frames["idle"][0][0]).astype(int)
        amber = lambda im: ((im[..., 0] > 240) & (im[..., 1] > 170) & (im[..., 1] < 215) & (im[..., 2] < 90) & (im[..., 3] > 0)).sum()
        self.assertLess(amber(owl_sleep), amber(owl_idle) * 0.7, "mắt cú ngủ vẫn lộ vòng vàng")      # còn lại mỏ hổ phách
        pink = ((owl_sleep[..., 0] > 225) & (owl_sleep[..., 1] > 130) & (owl_sleep[..., 1] < 165) & (owl_sleep[..., 2] > 105) & (owl_sleep[..., 2] < 140)).sum()
        self.assertGreater(pink, 15, "cú ngủ phải có má hồng nhỏ như heo và cánh cụt")
        orange = lambda im: ((im[..., 0] > 240) & (im[..., 1] > 150) & (im[..., 1] < 190) & (im[..., 2] < 60) & (im[..., 3] > 0))[int(im.shape[0] * .80):].sum()
        self.assertGreater(orange(owl_sleep), orange(owl_idle) * 0.6, "chân cú vẫn phải thấy khi ngủ")


class TestBodyShapes(unittest.TestCase):
    """Dáng Cú gọn như Heo và Cánh Cụt (cánh mảnh khi xếp), cánh to hơn khi bay; xúc tu Bạch Tuộc thon, đầu tròn."""

    @classmethod
    def setUpClass(cls):
        cls.main = P.Pet(_app)
        cls.pig = P.Pet(_app, "pig", main=cls.main)
        cls.owl = P.Pet(_app, "owl", main=cls.main)
        cls.oct = P.Pet(_app, "octopus", main=cls.main)

    @classmethod
    def tearDownClass(cls):
        for p in (cls.main, cls.pig, cls.owl, cls.oct):
            p.t_main.stop()
            p.t_surf.stop()
            p.t_slow.stop()
            p.close()

    @staticmethod
    def bbox(pet, name, i=0):
        a = to_array(pet.frames[name][i][0])[..., 3] > 0
        cols, rows = np.flatnonzero(a.any(axis=0)), np.flatnonzero(a.any(axis=1))
        return cols.max() - cols.min() + 1, rows.max() - rows.min() + 1, a

    def test_owl_idle_is_as_slim_as_penguin_and_pig(self):
        wo, ho, _ = self.bbox(self.owl, "idle")
        wp, hp, _ = self.bbox(self.main, "idle")
        wg, hg, _ = self.bbox(self.pig, "idle")
        self.assertLessEqual(wo, wp * 1.10, "Cú xếp cánh (dài, rộng bản) không được rộng hơn Cánh Cụt quá nhiều")
        self.assertGreaterEqual(wo, wg * 0.75, "Cú (theo ảnh tham khảo mới, thon hơn) không được hẹp hơn Heo quá nhiều")
        self.assertAlmostEqual(ho, hp, delta=hp * 0.04)

    def test_owl_wings_are_thin_folded_and_big_when_flying(self):
        rest, _ = rig_poses.owl_gestures("idle", {}, 0, 2, None)
        fly, _ = rig_poses.owl_gestures("fly", {"lw": 150, "rw": 150}, 0, 4, {"lw": 100, "rw": 100})
        self.assertIsNone(rest["wing_l"]["stage"])                           # đứng yên: cánh khép của bộ khung
        self.assertEqual(fly["wing_l"]["stage"], "17")                       # bay giơ cao: giai đoạn giơ cao của ảnh tham khảo
        for key in ("13", "18", "12", "16", "11", "14", "17"):                # đủ các giai đoạn xoè cánh, cả hai bên
            for side in ("l", "r"):
                self.assertIn(f"stage_{key}_{side}", rig_build.load_layers("owl")[0], f"thiếu giai đoạn cánh {key}")
        w_idle, _, _ = self.bbox(self.owl, "idle")
        widths = []
        for i in range(len(self.owl.frames["fly"])):
            w_fly, _, a = self.bbox(self.owl, "fly", i)
            widths.append(w_fly)
            self.assertGreater(w_fly, w_idle * 1.15, f"khung bay {i} chưa giang rộng")      # kể cả nhịp quạt xuống (cánh xếp nay đã rộng)
            self.assertFalse(a[:, 0].any() or a[:, -1].any(), "cánh chạm mép khung")
        self.assertGreater(max(widths), w_idle * 1.55, "nhịp giương cánh phải giang rộng hơn hẳn thân")

    def test_octopus_layout_two_arms_and_two_leg_clusters(self):
        """Bố cục theo ảnh mẫu: thân + mặt, HAI tay hai bên hông (chi trên), HAI cụm xúc tu dưới (chi dưới, mỗi cụm gồm hai múi), không còn lớp thừa."""
        layers, meta = rig_build.load_layers("octopus")
        self.assertEqual(set(meta["limbs"]), {"arm_l", "arm_r", "tentacle_l", "tentacle_r"})
        self.assertFalse([n for n in layers if n.startswith("tentacle2")], "không còn xúc tu nhỏ rời")
        self.assertEqual(meta["z"], ["tentacle", "body", "arm", "blush"])              # tầng (sau -> trước): 4 xúc tu dưới < THÂN < 2 xúc tu trên < má hồng
        h, w = layers["body_open"].shape[:2]
        mid = lambda name: (lambda ys, xs: (xs.mean() / w, ys.mean() / h))(*np.nonzero(layers[name][..., 3] > 0))
        for side, sign in (("l", -1), ("r", 1)):
            ax, ay = mid("arm_" + side)
            tx, ty = mid("tentacle_" + side)
            self.assertLess(abs(ax - .5), .5)
            self.assertGreater(sign * (ax - .5), -sign * 0 + .27, "tay nằm ở hông")      # cách trục giữa xa hơn cụm xúc tu
            self.assertGreater(abs(ax - .5), abs(tx - .5) + .08, "tay ngoài hơn cụm xúc tu dưới")
            self.assertLess(abs(tx - .5), .30)
            self.assertGreater(ty, .82, "cụm xúc tu nằm ở đáy")
            self.assertGreater(ay, .62)
            self.assertGreater((layers["arm_" + side][..., 3] > 0).sum(), 40000, "tay mũm mĩm, to")
            self.assertGreater((layers["tentacle_" + side][..., 3] > 0).sum(), 30000)
        for a, b in (("arm_l", "arm_r"), ("tentacle_l", "tentacle_r")):
            self.assertLess(int(((layers[a][..., 3] > 0) & (layers[b][..., 3] > 0)).sum()), 0.02 * int((layers[a][..., 3] > 0).sum()), f"{a} và {b} chồng nhau")
        # thân nằm TRƯỚC chi: mỗi chi được vẽ nối dài vào dưới thân (phần gốc khuất) nên liền mạch khi uốn; chi vẫn không chiếm vùng mắt / miệng
        # ở trung tâm mặt (phần nối dài chỉ nằm sát hông và đáy thân)
        eyes_mouth = (slice(int(.40 * h), int(.68 * h)), slice(int(.38 * w), int(.62 * w)))
        for name in ("arm_l", "arm_r", "tentacle_l", "tentacle_r"):
            self.assertEqual(int((layers[name][..., 3][eyes_mouth] > 0).sum()), 0, f"{name} nối dài tới giữa mặt")
        for side in ("l", "r"):                                          # phần nối dài của tay không lấn xuống vùng cụm xúc tu dưới
            arm = layers["arm_" + side][..., 3] > 0
            leg = layers["tentacle_" + side][..., 3] > 0
            self.assertLess(int((arm & leg).sum()), 0.35 * min(int(arm.sum()), int(leg.sum())), "tay cắt đè lên xúc tu dưới")   # xúc tu dưới vẽ nối dài lên dưới thân / tay nên được chồng một phần
            ys, _ = np.nonzero(arm)
            lower_arm = arm[int(.80 * h):]
            xs_low = np.flatnonzero(lower_arm.any(axis=0))
            self.assertLess(abs(xs_low.mean() / w - .5), .5 - .05)        # phần dưới của tay chỉ ở rìa ngoài, không trải vào dưới cụm xúc tu        for name in ("tentacle_l", "tentacle_r"):
            ys, _ = np.nonzero(layers[name][..., 3] > 0)
            self.assertLess(ys.max() / h, 1.0, "xúc tu thò khỏi khung")

    def test_octopus_limb_colours_are_posterized_and_outline_is_soft(self):
        """Tay và xúc tu ép về bảng màu nhỏ (hết nhoè, nhiễu pixel); viền dùng màu nhạt hơn viền gốc."""
        lay, _ = pet_rig._scaled_layers("octopus", 378, 330)
        for name in ("arm_l", "tentacle_r"):
            a = lay[name]
            colors = {tuple(int(v) for v in c) for c in np.unique(a[a[..., 3] > 0][:, :3], axis=0)}
            self.assertLessEqual(len(colors), 24, f"{name}: quá nhiều màu ({len(colors)})")
            self.assertIn(pet_rig.EDGE_DARK["octopus"], colors, f"{name}: thiếu màu viền")
            self.assertNotIn(pet_rig.OCT_OUTLINE_SRC, colors, f"{name}: còn viền gốc quá đậm")

    def test_leg_clusters_sway_harder_when_active(self):
        """Hoạt động (bò, vui) thì cụm xúc tu dưới nhún mạnh hơn lúc đứng yên."""
        def swing(name, count):
            vals = []
            for i in range(count):
                b = rig_poses.octopus_gestures(name, {}, i, count, None)[0]["tentacle_l"]["bends"]
                vals.append(max(b) - min(b))
            return sum(vals) / count
        self.assertGreater(swing("walk", 6), swing("idle", 4))
        self.assertGreater(swing("happy", 4), swing("idle", 4))
    def test_octopus_idle_tentacles_sway_between_frames(self):
        frames = [to_array(f[0]) for f in self.oct.frames["idle"]]
        self.assertEqual(len(frames), 4)
        h = frames[0].shape[0]
        low = slice(int(h * .66), int(h * .96))
        changed = [int((frames[i][low] != frames[(i + 1) % 4][low]).any(axis=2).sum()) for i in range(4)]
        self.assertTrue(all(c > 20 for c in changed), f"xúc tu đứng yên giữa các khung: {changed}")


class TestInteractionsAndWater(unittest.TestCase):
    """Tương tác của cú lười và bạch tuộc tham lam (hợp tính cách, theo cách heo và cánh cụt có phản ứng riêng) và hiệu ứng nước."""

    @classmethod
    def setUpClass(cls):
        cls.main = P.Pet(_app)
        cls.owl = P.Pet(_app, "owl", main=cls.main)
        cls.oct = P.Pet(_app, "octopus", main=cls.main)
        for p in (cls.main, cls.owl, cls.oct):
            p.t_main.stop()
            p.t_surf.stop()
            p.t_slow.stop()

    @classmethod
    def tearDownClass(cls):
        for p in (cls.main, cls.owl, cls.oct):
            p.close()

    def test_fishing_action_is_gone(self):
        for pet in (self.main, self.owl, self.oct):
            self.assertFalse(hasattr(pet, "do_fish"))
            self.assertNotIn("fish", pet.spr.ANIMS)
        import commands
        self.assertNotIn("do_fish", commands.__dict__.get("COMMANDS", {}).values() if isinstance(commands.__dict__.get("COMMANDS"), dict) else [])

    def test_owl_click_nods_instead_of_bouncing(self):
        owl = self.owl
        owl.on, owl.click_times = ("g", 0), type(owl.click_times)(maxlen=owl.click_times.maxlen)
        owl._set("idle", 1.0)
        owl.on_click()
        self.assertEqual(owl.state, "sit")
        self.assertEqual(owl.cur_anim(), "nod")

    def test_owl_falls_asleep_when_petted_for_long(self):
        owl = self.owl
        owl.on = ("g", 0)
        owl._set("idle", 1.0)
        owl.pet_streak = 0
        for _ in range(3):
            owl._owl_petted()
            self.assertEqual(owl.state, "sit")                         # vuốt ve thì ngồi thư giãn
        owl._owl_petted()
        self.assertEqual(owl.state, "sleep")                           # vuốt lâu thì thiếp đi

    def test_owl_glides_down_when_dropped_in_the_air(self):
        from types import SimpleNamespace
        owl = self.owl
        floor = P.Seg(800, 0, 2000, ("g", 0), 0)
        owl.segs = [floor]
        owl.px, owl.y, owl.on = 600.0, 300.0, None
        self.assertTrue(owl.glide_down())
        self.assertEqual(owl.state, "fly")
        self.assertEqual(owl.fly_goal["key"], ("g", 0))
        owl.fly_goal = None
        owl.segs = []
        self.assertFalse(owl.glide_down(), "không có chỗ đáp thì rơi bình thường")

    def test_non_flyers_still_fall_when_dropped(self):
        self.assertFalse(self.oct.glide_down())
        self.assertFalse(self.main.glide_down())

    def test_owl_has_menu_actions_and_learns_habits(self):
        owl = self.owl
        self.assertTrue(callable(owl.do_nod))
        self.assertFalse(hasattr(owl, "do_tilt"))
        self.assertFalse(hasattr(owl, "do_preen"))
        owl.on = ("g", 0)
        owl._set("idle", 1.0)
        owl.habits.counts.clear()
        for _ in range(3):
            owl._set("idle", 1.0)
            owl.do_nod()
        self.assertTrue(owl.habits.learned("nod"))
        owl.next_habit, owl.foods = 0.0, []
        owl._set("idle", 2.0)
        with patch.object(owl.hub.owner_play, "busy", return_value=False):
            self.assertTrue(owl._try_habit())
        self.assertEqual(owl.quirk[0], "nod")

    def test_octopus_click_demands_a_coin_and_many_clicks_squirt_ink(self):
        octo = self.oct
        octo.on = ("g", 0)
        octo.particles.clear()
        octo.click_times.clear()
        octo._set("idle", 1.0)
        octo.on_click()
        self.assertEqual(octo.state, "greedy")                         # đòi xu: mắt xu, xoa tay
        self.assertEqual(octo.cur_anim(), "greedy")
        for _ in range(3):
            octo.on_click()
        self.assertTrue(any(p["kind"] == "ink" for p in octo.particles), "bị chọc dồn dập phải phun mực")

    def test_octopus_charges_a_fee_for_petting_and_counts_coins_on_demand(self):
        octo = self.oct
        octo.on = ("g", 0)
        octo._set("idle", 1.0)
        octo._octopus_petted()
        self.assertEqual(octo.state, "greedy")
        octo.st["coins"] = 12
        octo.cur_bubble = None
        octo.do_count()
        self.assertEqual(octo.state, "greedy")
        self.assertIn("12", octo.cur_bubble or "")
        octo.habits.counts.clear()
        for _ in range(3):
            octo.do_count()
        self.assertTrue(octo.habits.learned("count"))

    def test_half_submerged_octopus_keeps_eyes_mouth_and_both_arms_above_the_water(self):
        octo = self.oct
        self.assertLessEqual(octo.half_sink, 0.30, "nửa người: mặt nước phải nằm dưới miệng")
        octo._set("surf", 99)
        octo.on, octo.cur_bubble = ("g", 0), None
        octo.sink, octo.pool_lv, octo.water_flow = octo.half_sink, 1.0, 0.0
        octo.anim_name, octo.anim_t = "surf", 0.0
        octo.t = 1.0
        octo.update()
        img = octo.grab().toImage().convertToFormat(QtGui.QImage.Format_RGBA8888)
        a = np.frombuffer(img.constBits().asstring(img.byteCount()), np.uint8).reshape(img.height(), img.width(), 4).astype(int)
        water = octo.H - octo.pad                                      # hàng của mặt nước
        above = a[:water - 2]
        black = ((above[..., 0] < 50) & (above[..., 1] < 50) & (above[..., 2] < 60) & (above[..., 3] > 200))
        dark_red = ((above[..., 0] > 120) & (above[..., 0] < 180) & (above[..., 1] < 50) & (above[..., 2] < 60) & (above[..., 3] > 200))
        self.assertGreater(int(black.sum()), 20, "hai mắt phải hở trên mặt nước")
        self.assertGreater(int(dark_red.sum()), 2, "miệng phải hở trên mặt nước")
        purple = (above[..., 3] > 200) & (above[..., 2] > above[..., 1] + 40)
        cols = np.flatnonzero(purple.any(axis=0))
        body_half = octo.sw * 0.5
        self.assertGreater(octo.W / 2 - cols.min(), body_half * 0.95, "đầu mút tay trái phải trồi lên khỏi mặt nước")
        self.assertGreater(cols.max() - octo.W / 2, body_half * 0.95, "đầu mút tay phải trồi lên khỏi mặt nước")

    def test_water_ripples_expand_around_the_body(self):
        octo = self.oct
        octo._set("surf", 99)
        octo.on = ("g", 0)
        octo.sink, octo.pool_lv, octo.water_flow = octo.half_sink, 1.0, 0.0
        octo.anim_name, octo.anim_t = "surf", 0.0
        widths = []
        for t in (0.2, 0.9, 1.6, 2.3):
            octo.t = t
            octo.update()
            img = octo.grab().toImage().convertToFormat(QtGui.QImage.Format_RGBA8888)
            a = np.frombuffer(img.constBits().asstring(img.byteCount()), np.uint8).reshape(img.height(), img.width(), 4).astype(int)
            water = octo.H - octo.pad
            band = a[water - 3:water + octo.n * 6]
            light = (band[..., 3] > 40) & (band[..., 0] > 160) & (band[..., 1] > 205) & (band[..., 2] > 225)
            light &= band[..., 1] > band[..., 0] + 8                         # sóng nước ngả xanh; điểm lấp lánh hồng trên đầu mút tay (r > g) không tính
            cols = np.flatnonzero(light.any(axis=0))
            self.assertGreater(len(cols), 10, f"t={t}: không thấy gợn sóng")
            widths.append(cols.max() - cols.min())
        # đầu mút tay dài ra hai bên cũng có điểm lấp lánh nằm trong dải này nên biên độ đo được nhỏ hơn trước; vẫn phải thấy sóng lan ra
        self.assertGreater(max(widths) - min(widths), 5, "các vòng gợn sóng phải lan rộng ra theo thời gian")


class TestOwlGestures(unittest.TestCase):
    def test_wings_flap_and_feet_tuck_while_flying(self):
        pose = {"lw": 40, "rw": 40}
        up, behind = rig_poses.owl_gestures("fly", {"lw": 150, "rw": 150}, 0, 4, {"lw": 100, "rw": 100})
        down, _ = rig_poses.owl_gestures("fly", pose, 2, 4, {"lw": 100, "rw": 100})
        self.assertEqual(up["wing_l"]["stage"], "17")                         # nhịp giơ cao
        self.assertEqual(down["wing_l"]["stage"], "13")                       # nhịp hạ thấp
        self.assertEqual(rig_poses.owl_stage(100), "16")
        self.assertIsNone(rig_poses.owl_stage(24))
        _, rest_behind = rig_poses.owl_gestures("idle", {}, 0, 4, None)
        self.assertEqual(rest_behind, set(), "cánh xếp lại thì ở trước thân như cũ")
        self.assertAlmostEqual(up["foot_l"]["dy"], 0.0, delta=0.03)           # chân giữ nguyên như dáng đứng khi bay (như ảnh tham khảo)

    def test_wipe_sweeps_the_right_wing_inwards(self):
        limbs, _ = rig_poses.owl_gestures("shortcut_wipe", {"lw": 24, "rw": 99}, 1, 3, {"lw": 24, "rw": 76})
        self.assertLess(limbs["wing_r"]["theta"], -90)
        self.assertAlmostEqual(limbs["wing_l"]["theta"], 0, delta=1e-6)


class TestOctopusGestures(unittest.TestCase):
    def test_arms_curl_in_greedy_and_hold_and_wave_by_phase(self):
        g, _ = rig_poses.octopus_gestures("greedy", {"lw": 72, "rw": 72, "spin": 0}, 0, 4, None)
        self.assertLess(g["arm_l"]["theta"], 0)                               # khép vào trước ngực
        self.assertLess(sum(g["arm_l"]["bends"]), -0.8)                       # tay cuộn vào
        h, _ = rig_poses.octopus_gestures("shortcut_hold", {"lw": 101, "rw": 33}, 0, 2, None)
        self.assertLess(h["arm_l"]["theta"], -45)                             # tay trái vắt ngang ngực tới miệng
        self.assertLess(sum(h["arm_l"]["bends"]), -0.35)                      # tay cuộn lên đỡ mảnh shortcut
        self.assertAlmostEqual(h["arm_r"]["theta"], rig_poses.ARM_MAX * (1 - math.exp(-(33 - 24) / rig_poses.ARM_SOFT)) + rig_poses.ARM_REST, delta=1e-6)   # tay phải để yên
        w0, _ = rig_poses.octopus_gestures("wave", {"lw": 24, "rw": 125}, 0, 2, None)
        w1, _ = rig_poses.octopus_gestures("wave", {"lw": 24, "rw": 125}, 1, 2, None)
        self.assertNotEqual(w0["arm_r"]["bends"], w1["arm_r"]["bends"])       # tay gợn sóng đổi pha theo khung

    def test_leg_clusters_lift_when_stepping(self):
        g, _ = rig_poses.octopus_gestures("walk", {"lf": (1, -2.0), "rf": (0, 0)}, 0, 6, None)
        self.assertGreater(g["tentacle_l"]["theta"], 10)                      # cụm bước thì nhấc lên
        self.assertLess(g["tentacle_l"]["dy"], 0)
        self.assertGreater(sum(g["tentacle_l"]["bends"]), sum(g["tentacle_r"]["bends"]) + 0.1)   # nhấc thì cuộn đầu mút lên
        self.assertLess(abs(g["tentacle_r"]["dy"]), 0.01)                     # cụm còn lại ở yên

    def test_leg_clusters_are_soft_five_segment_with_a_resting_curl(self):
        g, _ = rig_poses.octopus_gestures("idle", {}, 0, 4, None)
        for key in ("tentacle_l", "tentacle_r"):
            self.assertEqual(len(g[key]["bends"]), rig_poses.SOFT_SEGMENTS)   # nhiều khớp: cong dàn đều, uốn lượn như xúc tu
            self.assertGreaterEqual(rig_poses.SOFT_SEGMENTS, 10)
            self.assertNotIn(key.replace("tentacle", "tentacle2"), g)
        frames = [rig_poses.octopus_gestures("idle", {}, i, 4, None)[0]["tentacle_l"]["bends"] for i in range(4)]
        self.assertGreater(sum(f[-1] for f in frames) / 4, sum(f[0] for f in frames) / 4 + 0.02)   # đầu mút cuộn nhiều hơn gốc
        self.assertEqual(len({tuple(round(b, 4) for b in f) for f in frames}), 4)       # nhún đổi theo từng khung

    def test_leg_clusters_spread_out_when_resting_and_sleeping(self):
        for name, pose in (("sit", {"sit": True}), ("sleep", {"sit": True})):
            g, _ = rig_poses.octopus_gestures(name, pose, 0, 2, None)
            self.assertLess(g["tentacle_l"]["theta"], 0)                      # hạ đầu mút xuống sàn: trải ra
            self.assertLess(g["tentacle_l"]["dx"], 0)                         # bên trái dịch sang trái
            self.assertGreater(g["tentacle_r"]["dx"], 0)                      # bên phải dịch sang phải
    def test_tentacles_hang_loose_when_falling(self):
        g, _ = rig_poses.octopus_gestures("fall", {"lw": 125, "rw": 125}, 0, 2, None)
        self.assertLess(g["tentacle_l"]["theta"], 0)


if __name__ == "__main__":
    unittest.main()
