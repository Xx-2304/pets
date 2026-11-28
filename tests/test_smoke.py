"""Kiểm tra khói: dựng cả bốn pet (không hiện lên màn hình thật, không đụng dữ liệu thật) rồi chạy vài hành động.
Chạy:  .venv\\Scripts\\python.exe -m unittest discover -s tests -v
"""
import os
import sys
import tempfile
import time
import traceback
import unittest
from unittest.mock import patch
from pathlib import Path

# phải đặt trước khi import pet: dữ liệu tạm, không phím tắt/khay/luồng nền, Qt không mở cửa sổ thật
_TMP = tempfile.TemporaryDirectory()
os.environ["PENGUINPET_DATA"] = _TMP.name
os.environ["PENGUINPET_TEST"] = "1"
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from PyQt5 import QtCore, QtGui, QtTest, QtWidgets  # noqa: E402

import friends  # noqa: E402
import pet as P  # noqa: E402

ERRORS = []
_app = None


def setUpModule():
    global _app
    QtWidgets.QApplication.setAttribute(QtCore.Qt.AA_DisableHighDpiScaling, True)
    _app = QtWidgets.QApplication.instance() or QtWidgets.QApplication(sys.argv)
    _app.setQuitOnLastWindowClosed(False)
    sys.excepthook = lambda t, v, tb: ERRORS.append("".join(traceback.format_exception(t, v, tb)))


def spin(seconds):
    loop = QtCore.QEventLoop()
    QtCore.QTimer.singleShot(int(seconds * 1000), loop.quit)
    loop.exec_()


class TestPets(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.a = P.Pet(_app)
        cls.b = P.Pet(_app, "pig", main=cls.a)
        cls.o = P.Pet(_app, "owl", main=cls.a)
        cls.c = P.Pet(_app, "octopus", main=cls.a)
        cls.fr = friends.Friends(cls.a, [cls.b, cls.o, cls.c], P.FOODS)
        cls.fr.next_t = 1e18                                    # không tự diễn cảnh trong lúc test
        cls.pets = [cls.a, cls.b, cls.o, cls.c]
        spin(2.5)                                               # cho các bạn rơi xuống và đứng yên

    @classmethod
    def tearDownClass(cls):
        cls.fr.timer.stop()
        for p in cls.pets:
            p.t_main.stop()
            p.t_surf.stop()
            p.t_slow.stop()
            p.close()

    def setUp(self):
        ERRORS.clear()

    def test_weather_hits_window_before_floor_and_fish_jumps(self):
        from desktop_weather import Particle

        scene = self.a.desktop_weather
        self.addCleanup(scene.stop)
        roof = P.Seg(180, 160, 450, 678, 150)
        floor = P.Seg(410, 0, 800, ("g", 0), 0)
        with patch.multiple(self.a, segs=[floor, roof], icons=[]):
            scene._surfaces()
            scene.particles = [Particle(220, 150, 0, 500, "rain"), Particle(520, 390, 0, 500, "rain")]
            scene._move_particles(0.08)
            self.assertCountEqual([p.key for p in scene.deposits], [roof.key, floor.key])
            puddle = scene._deposit("water", roof, 220, 0.8)
            old_x = scene._locate(puddle)[1]
            self.a.segs = [floor, roof._replace(x0=260, x1=550, y=200, left=250)]
            scene._surfaces()
            self.assertEqual(scene._locate(puddle)[1], old_x + 100)
            scene.age = puddle.next_fish + 0.1
            scene._update_deposits(0.1)
            self.assertEqual(puddle.fish, scene.age)
            self.a.segs = [floor]
            scene._surfaces()
            scene._update_deposits(0.1)
            self.assertNotIn(puddle, scene.deposits)

    def test_rain_penguin_slides_to_distant_puddle(self):
        scene = self.a.desktop_weather
        self.addCleanup(scene.stop)
        floor = P.Seg(420, 0, 1000, ("g", 0), 0)
        with patch.multiple(self.a, segs=[floor], icons=[]), patch("desktop_weather.winutil.visible_windows", return_value=[]):
            scene._surfaces()
            scene._deposit("water", floor, 760, 0.8)
            scene.kind = "rain"
            with patch.multiple(self.a, px=100, on=floor.key, state="idle", u=1.0, face=1), \
                    patch.object(self.a, "get_wet"), patch.object(self.a, "start_slide") as slide:
                scene._react(self.a, floor, [self.a])
            slide.assert_called_once()
            args = slide.call_args.kwargs
            self.assertEqual(args["goto"]["x"], 760)
            self.assertGreater(args["dur"], 1.0)

    def test_pets_react_to_puddles_before_post_rain_sun(self):
        scene = self.a.desktop_weather
        self.addCleanup(scene.stop)
        floor = P.Seg(420, 0, 800, ("g", 0), 0)
        with patch.multiple(self.a, segs=[floor], icons=[]), patch("desktop_weather.winutil.visible_windows", return_value=[]):
            scene._surfaces()
            scene._deposit("water", floor, 400, 0.8)
            scene.kind = None
            scene.sunrise_at = 20
            scene.age = 2
            scene.remaining = 0
            scene.last = time.monotonic()
            scene.reactions.clear()
            with patch.multiple(self.a, px=400, on=floor.key, state="idle", u=1.0, face=1), \
                    patch.object(self.a, "_seg_here", return_value=floor), \
                    patch.object(scene, "_available", return_value=True), \
                    patch.object(self.a, "start_slide") as slide, \
                    patch.object(scene, "_move_particles"), patch.object(scene, "_update_deposits"), \
                    patch.object(scene, "_mark_snow"):
                scene.tick()
            slide.assert_called_once()
            self.assertIsNone(scene.kind)
            self.assertIsNotNone(scene.sunrise_at)

    def test_shortcut_snack_uses_food_stats_and_recovers(self):
        from widgets import ShortcutBite

        pig = self.b
        icon = dict(name="Downloads", ix0=60, iy0=105, ix1=92, iy1=137)
        support = P.Seg(105, 42, 110, ("i", "Downloads"), 76)
        with patch.multiple(pig, icons=[icon], fx=[], state="idle", meals=[], after_eat=None,
                            social=False, dragging=False, errand=None, goto=None, foods=[],
                            on=support.key, segs=[support], px=76, y=105, vx=0, vy=0, drop_key=None), \
                patch.dict(pig.st, {"hunger": 35, "weight": 10}), \
                patch.object(self.a, "shortcut_bites", {}, create=True), \
                patch.object(self.a, "shortcut_bite_effects", {}, create=True), \
                patch.object(pig, "_share_shortcut_crumb"), \
                patch.object(pig, "raise_") as raise_pet, \
                patch.object(pig.hub.owner_play, "busy", return_value=False), \
                patch.object(pig, "isVisible", return_value=True), \
                patch.dict(pig.cfg, {"desktop_icons": True}), \
                patch("pet_apps.winutil.visible_windows", return_value=[]):
            now = time.time()
            menu = QtWidgets.QMenu()
            pig._shortcut_snack_menu(menu)
            self.assertEqual(menu.actions()[0].text(), "Ăn ngay: Downloads")
            with patch("pet.time.time", return_value=now + .6):
                menu.actions()[0].trigger()
            self.assertEqual(pig.shortcut_snack["name"], icon["name"])
            self.assertEqual(pig.shortcut_snack["phase"], "bite")
            with patch("pet.time.time", return_value=now + .85):
                self.assertFalse(pig.grab().isNull())
            with patch("pet.time.time", return_value=now + 1):
                pig._shortcut_snack_tick(now + 1)
            for elapsed, anim in ((.12, "peck"), (.36, "surprised"), (.65, "eat"),
                                  (1.9, "stuffed"), (2.5, "happy")):
                with patch("pet.time.time", return_value=now + 1 + elapsed):
                    self.assertFalse(pig.grab().isNull())
                    self.assertEqual(pig.anim_name, anim)
            pig._share_shortcut_crumb.assert_not_called()
            self.assertEqual(pig.st["hunger"], 35 + P.FOODS["bread"]["hunger"])
            self.assertGreater(pig.st["weight"], 10)
            self.assertEqual(len(pig.meals), 1)
            pig._bite_shortcut(icon["name"], now + 1)
            self.assertEqual(len(pig.meals), 1)
            effect = pig.fx[0]
            self.assertIsInstance(effect, ShortcutBite)
            raise_pet.assert_called_once()
            self.assertEqual(pig.on, support.key)
            effect.started = time.monotonic() - effect.BREAK_TIME
            effect.step()
            self.assertIsNone(pig.on)
            self.assertGreater(pig.vy, 0)
            self.assertEqual(pig.state, "fall")
            self.assertEqual(pig.segs[0].y, 105 + effect.depth_at(76))
            self.assertEqual(effect.depth_at(76), effect.icon.height())
            self.assertEqual(len(effect.shards), 2)
            self.assertNotEqual(effect._split_at(0), effect._split_at(effect.cell))
            icon_size = effect.icon.size()
            background = QtGui.QImage(icon_size, QtGui.QImage.Format_RGB32)
            background.fill(QtGui.QColor("#223344"))
            source = background.copy()
            colors = [(QtCore.QPoint(3, 4), "#13ab65"), (QtCore.QPoint(effect._split_at(7), 7), "#eaefeb"),
                      (QtCore.QPoint(27, 25), "#192733")]
            for point, color in colors:
                source.setPixelColor(point, QtGui.QColor(color))
            with patch.multiple(effect, background=background, icon_pixels=source):
                effect._build_shards()
                for point, color in colors:
                    pixels = [shard.pixelColor(point) for shard in effect.shards]
                    self.assertEqual([p.name() for p in pixels if p.alpha()], [color])
                self.assertTrue(all(shard.pixelColor(0, 0).alpha() == 0 for shard in effect.shards))
                reconstructed = QtGui.QImage(icon_size, QtGui.QImage.Format_RGB32)
                reconstructed.fill(background.pixelColor(0, 0))
                painter = QtGui.QPainter(reconstructed)
                for shard in effect.shards:
                    painter.drawImage(0, 0, shard)
                painter.end()
                self.assertEqual(reconstructed, source)
            self.assertEqual(effect.remaining_blocks(1.4), effect.remaining_blocks(0))
            self.assertGreater(len(effect.remaining_blocks(0)), len(effect.remaining_blocks(5)))
            pig._physics(.24)
            self.assertEqual(pig.state, "eat")
            self.assertEqual(len(pig.meals), 1)
            moved = dict(icon, ix0=115, ix1=147)
            age_anchor = effect.started
            with patch.object(self.a, "icons", [moved]):
                self.a._follow_shortcut_bites()
            self.assertEqual(effect.image_rect.left(), 115)
            self.assertEqual(effect.started, age_anchor)
            self.assertEqual(raise_pet.call_count, 2)
            self.assertTrue(effect.windowFlags() & QtCore.Qt.WindowTransparentForInput)
            effect.started = time.monotonic() - 1
            view = effect.grab().toImage()
            center = effect.icon.center().x()
            cut = QtCore.QPoint(center, effect.icon.top() + effect.icon.height() // 3)
            self.assertEqual(view.pixelColor(cut), effect.background.pixelColor(cut - effect.icon.topLeft()))
            bottom = QtCore.QPoint(center, effect.icon.bottom())
            self.assertEqual(view.pixelColor(bottom), effect.background.pixelColor(bottom - effect.icon.topLeft()))
            effect.started = time.monotonic() - 10
            effect.step()
            self.assertFalse(effect.isVisible())

    def test_shortcut_snack_menu_heads_to_target_immediately(self):
        pig = self.b
        floor = P.Seg(180, 0, 300, ("g", 0), 0)
        target = P.Seg(105, 50, 100, ("i", "Downloads"), 75)
        with patch.multiple(pig, icons=[dict(name="Downloads")], segs=[floor, target],
                            on=floor.key, px=75, y=180, state="idle", foods=[],
                            social=False, dragging=False, goto={"finished": False},
                            errand=None, hang_on=None, ride_on=None, ball=None), \
                patch.object(pig, "shortcut_snack", None, create=True), \
                patch.object(pig, "isVisible", return_value=True), \
                patch.object(pig.hub.owner_play, "busy", return_value=False), \
                patch.object(pig, "_jump_to") as jump, \
                patch.dict(pig.cfg, {"desktop_icons": True}):
            def click_first_level_action(menu, _pos):
                action = next(item for item in menu.actions() if item.text() == "Ăn shortcut")
                self.assertIsNone(action.menu())
                action.trigger()

            with patch.object(QtWidgets.QMenu, "exec_", click_first_level_action):
                pig.show_menu()
            self.assertIsNone(pig.goto)
            jump.assert_called_once_with(target, 75)
            self.assertEqual(pig.shortcut_snack["phase"], "visit")
            pig.on = target.key
            pig._shortcut_snack_tick(time.time())
            self.assertEqual(pig.shortcut_snack["phase"], "bite")

    def test_shortcut_snack_auto_finds_food_when_hungry_or_bored(self):
        pig = self.b
        floor = P.Seg(180, 0, 300, ("g", 0), 0)
        blocked = P.Seg(106, 55, 95, ("i", "Recovering"), 75)
        target = P.Seg(105, 115, 155, ("i", "Available"), 135)
        now = time.time()
        with patch.multiple(pig, icons=[dict(name=seg.key[1]) for seg in (blocked, target)],
                            segs=[floor, blocked, target], on=floor.key, px=75, y=180,
                            state="idle", foods=[], ball=None, seek=None, goto=None, errand=None,
                            social=False, dragging=False), \
                patch.object(pig, "isVisible", return_value=True), \
                patch.object(pig.hub.owner_play, "busy", return_value=False), \
                patch.object(pig.hub, "shortcut_bites", {"Recovering": now + 10}, create=True), \
                patch.dict(pig.cfg, {"desktop_icons": True, "foodie": True, "shortcut_snacks": []}), \
                patch.object(pig, "_snack_approach") as approach:
            for hunger, happy in ((45, 80), (80, 25)):
                with self.subTest(hunger=hunger, happy=happy), \
                        patch.dict(pig.st, {"hunger": hunger, "happy": happy}), \
                        patch.object(pig, "shortcut_snack", None, create=True), \
                        patch.object(pig, "shortcut_snack_next", 0, create=True):
                    approach.reset_mock()
                    pig._shortcut_snack_auto(now)
                    self.assertEqual(pig.shortcut_snack["name"], "Available")
                    approach.assert_called_once_with("Available")
                    self.assertGreaterEqual(pig.shortcut_snack_next, now + 70)

    def test_shortcut_snack_owl_falls_and_finishes_meal_without_flying_away(self):
        owl = self.o
        icon = dict(name="Downloads", ix0=155, iy0=105, ix1=187, iy1=137)
        support = P.Seg(105, 145, 195, ("i", "Downloads"), 171)
        ledge = P.Seg(115, 210, 300, 123, 210)
        floor = P.Seg(195, 0, 450, ("g", 0), 0)
        with patch.multiple(owl, icons=[icon], fx=[], meals=[], after_eat=None, state="idle",
                            on=support.key, segs=[support, ledge, floor], px=171, y=105,
                            vx=0, vy=0, dragging=False, drop_key=None, on_left=support.left,
                            state_t=1, squash=0), \
                patch.object(owl, "shortcut_recoil_at", 0, create=True), \
                patch.object(owl, "shortcut_chew_at", 0, create=True), \
                patch.object(owl, "shortcut_chew_on_land", False, create=True), \
                patch.object(owl, "shortcut_fall", None, create=True), \
                patch.object(owl, "start_fly") as fly, \
                patch.object(owl.hub, "shortcut_bites", {}, create=True), \
                patch.object(owl.hub, "shortcut_bite_effects", {}, create=True), \
                patch("pet_apps.winutil.visible_windows", return_value=[]):
            owl._bite_shortcut("Downloads", time.time())
            effect = owl.fx[0]
            try:
                effect.started = time.monotonic() - effect.BREAK_TIME
                effect.step()
                self.assertEqual(owl.state, "fall")
                self.assertIsNone(owl.on)
                self.assertEqual(owl.drop_key, support.key)
                for _ in range(30):
                    owl._physics(.03)
                self.assertEqual(owl.on, floor.key)
                self.assertEqual(owl.state, "eat")
                self.assertEqual(len(owl.meals), 1)
                fly.assert_not_called()
            finally:
                effect.close()

    def test_shortcut_snack_renders_species_details(self):
        now = time.time()
        for pet, elapsed, pose in ((self.a, .9, "eat"), (self.b, 1.9, "stuffed"),
                                   (self.o, 1.8, "shortcut_wipe"), (self.c, .65, "shortcut_hold")):
            with self.subTest(species=pet.species), \
                    patch.object(pet, "state", "eat"), \
                    patch.object(pet, "shortcut_chew_at", now - elapsed, create=True), \
                    patch.object(pet, "shortcut_recoil_at", 0, create=True), \
                    patch.object(pet, "shortcut_chip_color", "#34aa9e", create=True), \
                    patch("pet.time.time", return_value=now):
                self.assertFalse(pet.grab().isNull())
                self.assertEqual(pet.anim_name, pose)

    def test_weather_shortcut_moves_with_deposit_and_pet_brushes_it(self):
        scene = self.a.desktop_weather
        self.addCleanup(scene.stop)
        item = dict(name="Shortcut", ix0=60, iy0=105, ix1=92, iy1=137, bx0=52, bx1=100)
        key = ("i", "Shortcut")
        with patch.multiple(self.a, segs=[], icons=[item]), patch("desktop_weather.winutil.visible_windows", return_value=[]):
            scene._surfaces()
            patch_snow = scene._deposit("snow", scene.by_key[key][0], 76, 0.7)
            self.assertFalse(scene.can_build())
            self.a.icons = [dict(item, ix0=130, ix1=162, iy0=170, iy1=202)]
            scene._surfaces()
            support, center = scene._locate(patch_snow)
            self.assertEqual((center, support.y), (146, 170))
            with patch.multiple(self.c, on=key, px=center, state="idle"), patch.object(self.c, "emit") as emit:
                self.assertTrue(scene._visit_shortcut(self.c, support))
                self.assertEqual(self.c.state, "wave")
                emit.assert_called_once_with("flake", 3)
            self.assertNotIn(patch_snow, scene.deposits)

    def test_weather_snowman_melts_and_overlay_does_not_accept_input(self):
        scene = self.a.desktop_weather
        self.addCleanup(scene.stop)
        floor = P.Seg(420, 0, 800, ("g", 0), 0)
        with patch.multiple(self.a, segs=[floor], icons=[]), patch.object(scene, "pets", return_value=[]), \
                patch.object(self.a, "refresh_icons"):
            scene.start("snow")
            self.assertTrue(scene.timer.isActive())
            for overlay in scene.overlays.values():
                self.assertTrue(overlay.windowFlags() & QtCore.Qt.WindowTransparentForInput)
            scene._deposit("snow", floor, 340, 0.7)
            self.assertTrue(scene.build_snowman())
            snowman = next(p for p in scene.deposits if p.kind == "snowman")
            scene.start("sun")
            snowman.life = 0.8
            scene._update_deposits(0.3)
            self.assertNotIn(snowman, scene.deposits)
            self.assertTrue(any(p.kind == "water" for p in scene.deposits))
            self.assertFalse(ERRORS, "\n".join(ERRORS))
            scene.stop()
            self.assertFalse(scene.timer.isActive() or scene.overlays or scene.deposits)

    def test_species_and_mixins(self):
        self.assertEqual([p.species for p in self.pets], ["penguin", "pig", "owl", "octopus"])
        for name in ("do_fly", "do_dive", "tantrum", "open_ledger", "drop_food", "toggle_ball", "go_climb", "show_menu"):
            self.assertTrue(callable(getattr(P.Pet, name)), name)

    def test_pet_body_dimensions_match_and_feet_stay_on_baseline(self):
        def bounds(pixmap, marker=None):
            img = pixmap.toImage()
            points = []
            for y in range(img.height()):
                for x in range(img.width()):
                    pixel = img.pixel(x, y)
                    if pixel >> 24 and (marker is None or pixel == marker):
                        points.append((x, y))
            xs, ys = zip(*points)
            return max(xs) - min(xs) + 1, max(ys) - min(ys) + 1, max(ys)

        outlines = set()
        idle_heights = {}
        for pet in self.pets:
            frame = pet.frames["idle"][0][0]
            width, height, foot = bounds(frame)
            outlines.add((width, height))
            idle_heights[pet.species] = height / pet.n
            self.assertAlmostEqual(foot, pet.sprite_baseline - 1, delta=1, msg=pet.species)
            pose = pet.spr.ANIMS["idle"][0][0] | {"fat": pet.fat_extra}
            sample = pet.spr.draw(**pose)
            body_mask = pet.spr.draw(body_only=True, **pose)
            sample[body_mask] = (255, 2, 250, 255)
            with patch.object(pet.spr, "IDLE_REFERENCE", None, create=True), \
                    patch.object(pet.spr, "build_all", return_value={"idle": [(sample, sample, 1.0)]}):
                scaled = pet._build_frames()["idle"][0][0]
            body_width, body_height, _ = bounds(scaled, 0xFFFF02FA)
            bs = getattr(pet.spr, "BODY_SCALE", 1.0)             # hệ số thân riêng của loài (cú nhỏ hơn một chút)
            self.assertAlmostEqual(body_width, 32 * pet.n * bs, delta=1, msg=pet.species)
            if not hasattr(pet.spr, "IDLE_HEIGHT"):
                self.assertAlmostEqual(body_height, 38 * pet.n * bs, delta=1, msg=pet.species)
        self.assertGreater(len(outlines), 1)
        for species in ("penguin", "pig"):
            self.assertAlmostEqual(idle_heights["owl"], idle_heights[species], delta=1)
        self.assertAlmostEqual(idle_heights["octopus"] / idle_heights["owl"], 1.0, delta=0.07)      # bạch tuộc nâng cao hơn, xúc tu dưới dài hơn
        for name in ("walk", "run"):
            for frame in self.c.frames[name]:
                for pixmap in frame[:2]:
                    self.assertAlmostEqual(bounds(pixmap)[2], self.c.sprite_baseline - 1, delta=1)

    def test_idle_loop_has_no_errors(self):
        spin(1.5)
        self.assertEqual(ERRORS, [])
        self.assertTrue(all(p.isVisible() for p in self.pets))

    def test_ledger_confirmation_with_octopus_disabled(self):
        store = P.ledger.Ledger(self.a.ledger.path.with_name("fallback-ledger-test.json"))
        store.set_budget("Ăn uống", 40000)
        with patch.dict(self.fr.enabled, octopus=False), patch.object(self.a, "ledger", store):
            self.a.run_command("ăn trưa 45k", confirm_expense=lambda _: True)
            self.a.run_command("lương 10tr", confirm_expense=lambda _: True)
        self.assertEqual([entry["amount"] for entry in store.entries], [45000, 10000000])

    def test_actions_run(self):
        self.c.do_dive()
        self.o.do_fly()
        self.a.tantrum()
        self.b.drop_food("pizza")
        self.c.do_ink()
        spin(2.0)
        self.assertEqual(ERRORS, [])

    def test_commands_reach_the_right_pet(self):
        self.a.run_command("ăn trưa 45k")
        self.a.run_command("nhắc tôi họp lúc 9h ngày mai")
        spin(0.3)
        self.assertEqual(len(self.a.ledger.entries), 1)
        self.assertEqual(self.a.ledger.entries[0]["amount"], 45000)
        self.assertEqual(len(self.a.reminders.items), 1)
        self.assertEqual(ERRORS, [])

    def test_menus_build(self):
        for p in self.pets:
            menu = QtWidgets.QMenu()
            p._assistant_menu(menu)
            self.assertGreater(len(menu.actions()), 0)
            menu2 = QtWidgets.QMenu()
            p._settings_menu(menu2)
            def check_tricks(context_menu, _pos):
                tricks = next(a.menu() for a in context_menu.actions() if a.text() == "Làm trò")
                slide = [a for a in tricks.actions() if a.text() == "Trượt băng tuyết"]
                self.assertEqual(len(slide), int(p is self.a))
                if slide:
                    slide[0].trigger()

            with patch.object(QtWidgets.QMenu, "exec_", check_tricks), patch.object(p, "start_slide") as start_slide:
                p.show_menu()
                self.assertEqual(start_slide.call_count, int(p is self.a))
        self.assertEqual(ERRORS, [])

    def test_settings_dialog_applies_to_all_pets(self):
        import settings_ui
        dlg = settings_ui.SettingsDialog(self.a)
        dlg.cb_speed.setCurrentIndex(2)                         # "Nhanh" = 1.6
        for p in self.pets:
            self.assertAlmostEqual(p.cfg["speed"], 1.6)
        dlg.cb_speed.setCurrentIndex(1)
        dlg.cb_social.setCurrentIndex(0)
        self.assertEqual(self.a.cfg["social_gap"], 0.25)
        dlg.cb_social.setCurrentIndex(1)
        combo = dlg.cb_speed
        index = combo.currentIndex()
        wheel = QtGui.QWheelEvent(QtCore.QPointF(7, 7), QtCore.QPointF(7, 7),
                                  QtCore.QPoint(), QtCore.QPoint(0, 120), QtCore.Qt.NoButton,
                                  QtCore.Qt.NoModifier, QtCore.Qt.NoScrollPhase, False)
        combo.setFocus()
        QtWidgets.QApplication.sendEvent(combo, wheel)
        self.assertEqual(combo.currentIndex(), index)
        self.assertFalse(wheel.isAccepted())
        combo.resize(160, 28)
        option = QtWidgets.QStyleOptionComboBox()
        combo.initStyleOption(option)
        arrow = combo.style().subControlRect(QtWidgets.QStyle.CC_ComboBox, option,
                                             QtWidgets.QStyle.SC_ComboBoxArrow, combo)
        with patch.object(combo, "showPopup", wraps=combo.showPopup) as popup:
            QtTest.QTest.mouseClick(combo, QtCore.Qt.LeftButton, pos=QtCore.QPoint(10, 14))
            popup.assert_not_called()
            QtTest.QTest.mouseClick(combo, QtCore.Qt.LeftButton, pos=arrow.center())
            popup.assert_called_once()
        dlg.close()
        self.assertEqual(ERRORS, [])

    def test_habitats_render_routes_props_and_visits(self):
        from habitat_ui import PROPS
        from panel_ui import PetScene

        self.a.open_panel()
        panel = self.a._panel_dlg
        self.addCleanup(panel.close)
        for pet in self.pets:
            with self.subTest(pet=pet.species):
                panel._navigate(pet.species)
                scene = panel.tabs.currentWidget().widget().findChild(PetScene)
                habitat = scene.habitat
                for index, spot in enumerate(habitat.landmarks):
                    habitat.go(index)
                    habitat.started = time.monotonic() - habitat.duration * .8
                    habitat.tick()
                    scene.grab()
                    habitat.started = time.monotonic() - habitat.duration - .01
                    habitat.tick()
                    self.assertIs(habitat.arrived, spot)
                    scene.grab()
                for index in range(len(PROPS[pet.species])):
                    habitat.use_prop(index)
                    scene.grab()
                habitat.touch()
                for guest in self.pets:
                    if guest is not pet:
                        habitat.invite(guest)
                        habitat.guest = (guest, time.monotonic() - 1.7)
                        scene.grab()
                self.assertEqual(ERRORS, [])

    def test_control_panel_opens(self):
        from panel_ui import PetScene

        self.a.open_panel()
        dlg = self.a._panel_dlg
        self.assertTrue(dlg.isVisible())
        buttons = dlg.findChildren(QtWidgets.QPushButton)
        self.assertGreaterEqual(len(buttons), 8)
        dlg._navigate("overview")
        home = dlg._pages["overview"]["scroll"].widget().findChild(PetScene)
        self.assertEqual(len(home.controls), 3)
        for control, key in zip(home.controls, ("weather", "owner", "reminders")):
            control.click()
            self.assertIs(dlg.tabs.currentWidget(), dlg._pages[key]["scroll"])
            dlg._navigate("overview")
        focus_button = home.controls[-1]
        self.assertLess(focus_button.x(), home.width() // 2)
        focus_button.click()
        spin(.1)
        scroll = dlg._pages["reminders"]["scroll"]
        start = next(b for b in scroll.widget().findChildren(QtWidgets.QPushButton)
                     if b.text() == "Bắt đầu phiên làm việc")
        self.assertGreaterEqual(start.width(), 150)
        self.assertTrue(scroll.viewport().rect().contains(start.mapTo(scroll.viewport(), start.rect().center())))
        dlg.close()
        self.assertEqual(ERRORS, [])

    def test_owner_mode_gates_guidance_rhythm_and_toys(self):
        from owner_play import PixelGrid

        hub = self.a
        mode = hub.owner_play
        self.addCleanup(mode.set_enabled, False)
        self.assertFalse(mode.enabled)
        grid = PixelGrid()
        grid.umbrella()
        with patch.object(mode, "_beat") as beat:
            self.assertFalse(mode.guide.select(hub))
            self.assertIsNone(mode.tap(10))
            mode.place_toy(grid.pixels, None, (120, 200))
            self.assertIsNone(mode.toy)
            beat.assert_not_called()
            hub.open_panel()
            dialog = hub._panel_dlg
            self.addCleanup(dialog.close)
            dialog._navigate("owner")
            dashboard = dialog._pages["owner"]["scroll"].widget()
            check = next(b for b in dashboard.findChildren(QtWidgets.QCheckBox) if b.text() == "Bật Tương tác với chủ")
            buttons = {b.text(): b for b in dashboard.findChildren(QtWidgets.QPushButton)}
            self.assertNotIn("Chơi nhịp", buttons)
            self.assertNotIn("Xưởng đồ chơi", buttons)
            stop_guide = buttons["Dừng dẫn đường"]
            self.assertFalse(stop_guide.isEnabled())
            check.setChecked(True)
            self.assertTrue(mode.enabled)
            self.assertFalse(stop_guide.isEnabled())
            with patch.object(mode, "_ready", return_value=True), patch.object(mode, "pets", return_value=[hub]), \
                    patch("owner_guide.winutil.cursor_pos", return_value=(200, 400)) as cursor:
                QtTest.QTest.mouseClick(hub, QtCore.Qt.LeftButton)
                self.assertIsNone(mode.guide.pet)
                QtTest.QTest.mousePress(hub, QtCore.Qt.LeftButton)
                cursor.return_value = (280, 430)
                mode.guide.move_press(hub)
                self.assertFalse(mode.guide.hold_timer.isActive())
                QtTest.QTest.mouseRelease(hub, QtCore.Qt.LeftButton)
                QtTest.QTest.mousePress(hub, QtCore.Qt.LeftButton)
                spin(0.3)
                self.assertIsNone(mode.guide.pet)
                self.assertGreater(mode.guide.hold_progress(hub), 0)
                spin(1.9)
                self.assertIs(mode.guide.pet, hub)
                self.assertTrue(mode.guide.timer.isActive())
                QtTest.QTest.mouseRelease(hub, QtCore.Qt.LeftButton)
                self.assertIs(mode.guide.pet, hub)
                QtTest.QTest.mouseClick(hub, QtCore.Qt.LeftButton)
                self.assertIsNone(mode.guide.pet)
                self.assertFalse(mode.guide.timer.isActive())
            mode.tap(10)
            mode.tap(10.5)
            self.assertEqual(mode.tap(11), 0.5)
            mode.play_rhythm()
            self.assertEqual(mode.beats_left, 7)
            self.assertTrue(mode.rhythm.isActive())
            with patch.object(mode, "_ready", return_value=True), patch("owner_play.save_json"):
                mode.place_toy(grid.pixels, "octopus", (120, 200))
                self.assertTrue(mode.toy_timer.isActive())
                mode.toy_next = 0
                mode._toy_tick()
                self.assertEqual(mode.toy.pose, "octopus")
                self.assertEqual(self.c.st.pop("dream_toy"), grid.pixels)
            check.setChecked(False)
            self.assertFalse(mode.enabled or mode.rhythm.isActive() or mode.toy_timer.isActive())
            self.assertIsNone(mode.toy)
            self.assertFalse(stop_guide.isEnabled())

    def test_cursor_guide_uses_native_movement_on_the_same_surface(self):
        mode = self.a.owner_play
        guide = mode.guide
        floor = P.Seg(400, 40, 700, ("g", 0), 40)
        high = P.Seg(220, 100, 630, 123, 100)
        mode.set_enabled(True)
        self.addCleanup(mode.set_enabled, False)
        for pet, state in zip(self.pets, ("slide", "curl", "fly", "surf")):
            with self.subTest(species=pet.species), patch.multiple(
                pet, segs=[high, floor], on=floor.key, on_left=floor.left, px=260, y=floor.y,
                state="idle", surf=None, goto=None, fly_goal=None, vx=0, vy=0,
                social=False, seek=None, errand=None, ride_on=None, hang_on=None, focus_until=0, dragging=False,
            ), patch.object(mode, "pets", return_value=[pet]), patch("owner_guide.winutil.cursor_pos") as cursor:
                cursor.return_value = (260, floor.y)
                QtTest.QTest.mousePress(pet, QtCore.Qt.LeftButton)
                guide._confirm_hold()
                QtTest.QTest.mouseRelease(pet, QtCore.Qt.LeftButton)
                self.assertEqual(pet.state, "idle")
                cursor.return_value = (260, high.y)
                guide._tick()
                self.assertEqual(pet.state, "idle")
                cursor.return_value = (268, high.y)
                guide._tick()
                self.assertEqual(pet.state, state)
                self.assertIsNone(guide.route)
                if pet is self.o:
                    self.assertEqual(pet.fly_goal["key"], floor.key)
                guide.stop()

    def test_cursor_guide_right_drag_places_a_pet_and_preserves_quick_menu(self):
        pet = self.c
        mode = pet.hub.owner_play
        guide = mode.guide
        low = P.Seg(420, 50, 750, ("g", 0), 50)
        high = P.Seg(255, 320, 590, 123, 320)
        with patch.multiple(pet, segs=[high, low], on=low.key, px=210, y=low.y, vx=0, vy=0,
                            dragging=False, seek=None, state="idle"), patch.object(pet, "show_menu") as menu, \
                patch("owner_guide.winutil.cursor_pos") as cursor:
            mode.set_enabled(True)
            self.addCleanup(mode.set_enabled, False)
            cursor.return_value = (210, 400)
            QtTest.QTest.mouseClick(pet, QtCore.Qt.RightButton)
            menu.assert_called_once()
            menu.reset_mock()
            QtTest.QTest.mousePress(pet, QtCore.Qt.RightButton)
            move = QtGui.QMouseEvent(QtCore.QEvent.MouseMove, QtCore.QPointF(20, 20), QtCore.Qt.NoButton,
                                     QtCore.Qt.RightButton, QtCore.Qt.NoModifier)
            cursor.return_value = (214, 400)
            QtCore.QCoreApplication.sendEvent(pet, move)
            self.assertEqual((pet.state, pet.px), ("drag", 214))
            cursor.return_value = (425, 235)
            QtCore.QCoreApplication.sendEvent(pet, move)
            self.assertEqual((pet.state, pet.px, pet.y, pet.on), ("drag", 425, 255, None))
            QtTest.QTest.mouseRelease(pet, QtCore.Qt.RightButton)
            self.assertEqual((pet.state, pet.on, pet.px, pet.y), ("idle", high.key, 425, high.y))
            self.assertFalse(pet.dragging)
            self.assertIsNone(guide.pet)
            self.assertIsNone(guide.lift)
            menu.assert_not_called()

    def test_cursor_guide_pig_rolls_while_mouse_keeps_moving(self):
        pig = self.b
        mode = self.a.owner_play
        guide = mode.guide
        floor = P.Seg(400, 40, 710, ("g", 0), 40)
        with patch.multiple(pig, segs=[floor], walls=[], on=floor.key, on_left=floor.left, px=260, y=floor.y,
                            state="idle", vx=0.0, vy=0.0, goto=None, ball=None, foods=[],
                            social=False, seek=None, errand=None, ride_on=None, hang_on=None,
                            focus_until=0, dragging=False), patch.object(mode, "pets", return_value=[pig]), \
                patch("owner_guide.winutil.cursor_pos") as cursor:
            mode.set_enabled(True)
            try:
                cursor.return_value = (260, floor.y)
                guide.select(pig)
                for x in range(315, 461, 5):
                    cursor.return_value = (x, floor.y)
                    guide._tick()
                    pig._ai(0.025)
                    pig._physics(0.025)
                self.assertEqual(pig.state, "roll")
                self.assertGreater(pig.px, 300)
                farthest = pig.px
                for x in range(230, 149, -5):
                    cursor.return_value = (x, floor.y)
                    guide._tick()
                    pig._ai(0.025)
                    pig._physics(0.025)
                self.assertEqual((pig.state, pig.dir), ("roll", -1))
                self.assertLess(pig.px, farthest - 30)
                for _ in range(90):
                    pig._ai(0.025)
                    pig._physics(0.025)
                self.assertAlmostEqual(pig.px, 150, delta=6 * pig.u)
                self.assertIsNone(pig.goto)
            finally:
                mode.set_enabled(False)

    def test_cursor_guide_changes_level_with_available_transport(self):
        mode = self.a.owner_play
        guide = mode.guide
        high = P.Seg(225, 110, 470, 123, 110)
        low = P.Seg(390, 45, 710, ("g", 0), 45)
        self._calm()
        for subject in self.pets:
            subject.t_slow.stop()
            self.addCleanup(subject.t_slow.start)
        cases = ((self.a, self.o, low, high, "hang_on"),
                 (self.b, self.o, low, high, "hang_on"),
                 (self.o, self.o, low, high, None),
                 (self.c, self.o, low, high, "hang_on"),
                 (self.c, self.o, high, low, "hang_on"),
                 (self.c, self.b, high, low, "ride_on"),
                 (self.c, self.a, high, low, "ride_on"),
                 (self.a, self.a, high, low, None),
                 (self.b, self.b, high, low, None),
                 (self.o, self.o, high, low, None))
        for pet, actor, origin, destination, hitch in cases:
            with self.subTest(species=pet.species, actor=actor.species, destination=destination.key):
                tested = list(dict.fromkeys((pet, actor)))
                for subject in tested:
                    subject.t_surf.stop()
                    subject.segs = [high, low]
                    subject.on, subject.on_left = origin.key, origin.left
                    subject.px, subject.y = (245 if subject is pet else 275), origin.y
                    subject.vx = subject.vy = 0
                    subject.drop_key = subject.hang_on = subject.ride_on = subject.surf = None
                    subject.goto = subject.fly_goal = None
                    subject._set("idle", 15)
                try:
                    with patch.object(mode, "pets", return_value=tested), patch("owner_guide.winutil.cursor_pos") as cursor:
                        mode.set_enabled(True)
                        cursor.return_value = (245, origin.y)
                        QtTest.QTest.mousePress(pet, QtCore.Qt.LeftButton)
                        guide._confirm_hold()
                        QtTest.QTest.mouseRelease(pet, QtCore.Qt.LeftButton)
                        self.assertIs(guide.pet, pet)
                        cursor.return_value = (400, origin.y)
                        delta = 120 if destination.y < origin.y else -120
                        event = QtGui.QWheelEvent(QtCore.QPointF(20, 20), QtCore.QPointF(*cursor.return_value),
                                                 QtCore.QPoint(), QtCore.QPoint(0, delta), QtCore.Qt.NoButton,
                                                 QtCore.Qt.NoModifier, QtCore.Qt.NoScrollPhase, False)
                        event.ignore()
                        QtCore.QCoreApplication.sendEvent(pet, event)
                        self.assertTrue(event.isAccepted())
                        self.assertIs(guide.route["actor"], actor)
                        if delta > 0 and pet is not actor:
                            self.assertEqual(guide.route["stage"], "pickup")
                            self.assertEqual(pet.on, origin.key)
                        seen_transport = hitch is None
                        phases = set()
                        deadline = time.monotonic() + 9
                        while time.monotonic() < deadline:
                            spin(0.05)
                            phases.add((guide.route["stage"] if guide.route else None, pet.state, actor.state))
                            if hitch is not None:
                                seen_transport |= getattr(pet, hitch) is actor
                            if pet.on == destination.key and guide.route is None:
                                break
                        self.assertFalse(ERRORS, "\n".join(ERRORS))
                        self.assertTrue(seen_transport, (phases, pet.on, actor.on, actor.px, actor.y))
                        self.assertEqual(pet.on, destination.key, (phases, pet.state, pet.px, pet.y,
                                                                   actor.state, actor.px, actor.y, guide.route))
                        self.assertLess(abs(pet.px - 400), 75)
                        self.assertIsNone(guide.route)
                        self.assertIsNone(pet.hang_on or pet.ride_on)
                finally:
                    mode.set_enabled(False)
                    for subject in tested:
                        subject.refresh_segments()
                        subject.t_surf.start()

    def test_cursor_guide_waits_for_owl_before_raising_pig(self):
        pet = self.b
        mode = self.a.owner_play
        ground = P.Seg(400, 40, 700, ("g", 0), 40)
        roof = P.Seg(220, 100, 630, 123, 100)
        with patch.multiple(pet, segs=[roof, ground], on=ground.key, on_left=ground.left, px=245, y=ground.y,
                            state="idle", social=False, seek=None, errand=None, ride_on=None, hang_on=None,
                            focus_until=0, dragging=False, goto=None), patch.object(mode, "pets", return_value=[pet]), \
                patch("owner_guide.winutil.cursor_pos", return_value=(245, 400)):
            mode.set_enabled(True)
            try:
                mode.guide.select(pet)
                self.assertTrue(mode.guide.wheel(pet, 120))
                self.assertIsNotNone(mode.guide.step)
                self.assertIsNone(mode.guide.route)
                self.assertEqual((pet.on, pet.y, pet.state), (ground.key, ground.y, "idle"))
            finally:
                mode.set_enabled(False)

    def test_cursor_guide_native_wheel_raises_and_lowers_over_bare_desktop(self):
        import ctypes
        import mouse_wheel as native

        pet, owl = self.b, self.o
        mode = self.a.owner_play
        guide = mode.guide
        floor = P.Seg(405, 30, 720, ("g", 0), 30)
        self._calm()
        for subject in (pet, owl):
            subject.t_surf.stop()
            subject.t_slow.stop()
            self.addCleanup(subject.t_surf.start)
            self.addCleanup(subject.t_slow.start)
            subject.segs = [floor]
            subject.on, subject.on_left, subject.y = floor.key, floor.left, floor.y
            subject.px = 245 if subject is pet else 285
            subject.vx = subject.vy = 0
            subject.goto = subject.fly_goal = None
            subject._set("idle", 15)

        msg = native.W.MSG()
        msg.message, msg.hWnd = native.WM_INPUT, 100

        def send(delta):
            def read(_handle, _command, packet, _size, _header):
                packet._obj.button_flags = native.RI_MOUSE_WHEEL | ((delta & 0xffff) << 16)
                return ctypes.sizeof(native.RawMouse)

            with patch.object(native, "_read", side_effect=read):
                self.assertEqual(guide.mouse_wheel.nativeEventFilter(b"windows_generic_MSG", ctypes.addressof(msg)), (False, 0))

        def wait_for(condition):
            deadline = time.monotonic() + 5
            while not condition() and time.monotonic() < deadline:
                spin(0.04)
            self.assertTrue(condition(), guide.route)

        with patch.object(mode, "pets", return_value=[pet, owl]), patch("owner_guide.winutil.cursor_pos", return_value=(920, 40)):
            mode.set_enabled(True)
            try:
                guide.select(pet)
                guide.mouse_wheel.target = msg.hWnd
                send(120)
                wait_for(lambda: guide.route is not None and guide.route["stage"] == "hover")
                self.assertIs(pet.hang_on, owl)
                self.assertLess(pet.y, floor.y - 40 * pet.u)
                send(-120)
                wait_for(lambda: guide.route is None and pet.on == floor.key)
                self.assertIsNone(pet.hang_on)
                self.assertFalse(ERRORS, "\n".join(ERRORS))
            finally:
                guide.mouse_wheel.target = None
                mode.set_enabled(False)
                for subject in (pet, owl):
                    subject.refresh_segments()

    def test_habits_and_dream_work_while_owner_mode_is_off(self):
        from pet_life import Habits

        state = {}
        memory = Habits(state)
        for t in (4, 14, 24):
            memory.slide_reward_until = t + 4
            memory.reward_slide(t)
            memory.reward_slide(t + 1)
        self.assertTrue(Habits(state).learned("slide"))
        self.assertEqual(state["habits"]["slide"], 3)
        self.assertFalse(self.a.owner_play.enabled)
        with patch.multiple(self.a, habits=memory, next_habit=0, on=("g", 0), foods=[], errand=None, seek=None), \
                patch.object(self.a, "_runway_direction", return_value=1), patch.object(self.a, "start_slide") as slide:
            self.assertTrue(self.a._try_habit())
            slide.assert_called_once()
        self.a.wait_after_slide = False
        with patch.multiple(self.o, state="idle", state_t=2, dream_at=None, t=20, cur_bubble=None):
            self.o._set("sleep", 99)
            self.assertEqual(self.o.dream_at, 25)
            self.o.t = 27
            with patch.object(self.o, "dream_image", 0):
                image = self.o.grab().toImage()
            colors = {image.pixel(x, y) for x in range(image.width())
                      for y in range(max(0, image.height() - self.o.sh - 10))}
            self.assertIn(0xFF191D47, colors)  # Bầu trời của ảnh pixel đầu tiên
            self.assertIn(0xFFFFFFFF, colors)  # Lớp mây trắng phía trước
            self.o._set("idle", 1)
            self.assertIsNone(self.o.dream_at)

    def test_focus_session_starts_from_panel_and_runs_one_cycle(self):
        self.a.open_panel()
        dlg = self.a._panel_dlg
        self.addCleanup(dlg.close)
        dlg._navigate("reminders")
        page = dlg._pages["reminders"]["scroll"].widget()
        start = next(b for b in page.findChildren(QtWidgets.QPushButton) if b.text() == "Bắt đầu phiên làm việc")
        work = next(w for w in page.findChildren(QtWidgets.QSpinBox) if w.accessibleName() == "Tập trung")
        pause = next(w for w in page.findChildren(QtWidgets.QSpinBox) if w.accessibleName() == "Nghỉ")
        macros = next(w for w in page.findChildren(QtWidgets.QComboBox) if w.accessibleName() == "Macro khi bắt đầu")
        work.setValue(10)
        pause.setValue(2)
        macros.setCurrentIndex(1)

        with patch.object(self.a, "pomo", None), patch.object(self.fr.role("macro"), "run_macro") as launch:
            start.click()
            launch.assert_called_once_with(macros.currentData(), quiet=True)
            session = self.a.pomo
            self.assertAlmostEqual(session["end"] - time.time(), 600, delta=1)
            self.assertTrue(all(p.focus_quiet for p in self.pets))
            with patch.object(P, "beep_async") as beep:
                self.a.say("Tự nói", sound="click")
                self.a.say("Phản ứng tự phát", priority=True, sound="alert", ambient=True)
                self.fr.say(self.b, "Tự trò chuyện")
                self.assertIsNone(self.a.cur_bubble)
                self.assertIsNone(self.b.cur_bubble)
                self.a.run_command("tính 12*7")
                self.assertIn("84", self.a.cur_bubble)
                beep.assert_not_called()
                self.a.say("Đến giờ", priority=True, sound="click", during_focus=True)
                beep.assert_called_once()
            end = session["end"]
            self.a._pomo_tick(end)
            self.assertEqual(session["phase"], "break")
            self.assertEqual(session["end"], end + 120)
            self.assertFalse(any(p.focus_quiet for p in self.pets))
            self.a._pomo_tick(session["end"])
            self.assertIsNone(self.a.pomo)
            dlg._update_live("reminders")
            start.click()
            self.assertEqual(start.text(), "Dừng phiên làm việc")
            start.click()
            self.assertIsNone(self.a.pomo)
        self.assertEqual(ERRORS, [])

    def test_command_completion_history_and_transaction_confirmation(self):
        from command_ui import CommandBox

        self.a.open_panel()
        dlg = self.a._panel_dlg
        self.addCleanup(dlg.close)
        dlg._navigate("macros")
        page = dlg._pages["macros"]["scroll"].widget()
        box = page.findChild(CommandBox)
        send = next(b for b in box.findChildren(QtWidgets.QPushButton) if b.text() == "Gửi")
        box.edit.setText("nhac hop")
        self.assertEqual(box.results.item(0).text(), "Lệnh · nhắc họp lúc 9h30 ngày mai")
        text = "bạch tuộc grab 35k hôm qua"
        store = P.ledger.Ledger(self.a.ledger.path.with_name("command-test.json"))
        previews = []

        def choose(role):
            dialog = next((w for w in _app.topLevelWidgets() if w.windowTitle() == "Xác nhận giao dịch"), None)
            if dialog is None:
                return
            try:
                fields = [label.text() for label in dialog.findChildren(QtWidgets.QLabel)]
                buttons = dialog.findChild(QtWidgets.QDialogButtonBox)
                defaults = [b.text() for b in buttons.buttons() if b.isDefault()]
                previews.append((fields, defaults))
                next(b for b in buttons.buttons() if buttons.buttonRole(b) == role).click()
            finally:
                if dialog.isVisible():
                    dialog.reject()

        with patch.object(self.a, "ledger", store):
            box.edit.setText(text)
            QtCore.QTimer.singleShot(0, lambda: choose(QtWidgets.QDialogButtonBox.RejectRole))
            send.click()
            self.assertEqual(store.entries, [])
            self.assertEqual(box.edit.text(), text)
            self.assertNotIn(text, self.a.command_history)
            fields, defaults = previews[0]
            self.assertTrue({P.ledger.fmt_money(35000), "Đi lại", "grab", "Ngày giao dịch"}.issubset(fields))
            self.assertEqual(defaults, ["Quay lại"])
            QtCore.QTimer.singleShot(0, lambda: choose(QtWidgets.QDialogButtonBox.AcceptRole))
            send.click()
            self.assertEqual(len(store.entries), 1)
            self.assertEqual(box.edit.text(), "")
            self.assertEqual(self.a.command_history[0], text)
        other = CommandBox(self.a, lambda text, confirm: self.a.run_command(text, confirm_expense=confirm))
        menu = QtWidgets.QMenu(other)
        other._history(menu)
        menu.actions()[0].trigger()
        self.assertEqual(other.edit.text(), text)
        other._clear_history()
        self.assertEqual(list(self.a.command_history), [])
        self.assertEqual(ERRORS, [])

    def test_search_filters_types_and_opens_saved_page_with_keyboard(self):
        from PyQt5 import QtTest
        from command_ui import CommandBox
        from reading_list import ReadingList

        hub = self.a
        store = ReadingList(hub.ledger.path.with_name("saved-search-test.json"))
        url = store.save("https://example.com/intro", "Code tutorial")["url"]
        with patch.object(hub, "reading_list", store), patch.object(hub, "launch") as launch, \
                patch.dict(hub.cfg, shortcuts=[{"name": "Visual Studio Code", "target": "code.exe"}], macros={"Viết code": ["code"]}):
            box = CommandBox(hub, lambda *_: self.fail("Expected selected result"))
            box.show()
            try:
                box.edit.setText("code")
                labels = [box.results.item(i).text() for i in range(box.results.count())]
                self.assertIn("Ứng dụng · Visual Studio Code", labels)
                self.assertIn("Macro · Viết code", labels)
                self.assertIn("Đọc sau · Code tutorial", labels)
                self.assertIn("Tìm trong Windows · code", labels)
                box.edit.setText("đọc sau")
                QtTest.QTest.keyClick(box.edit, QtCore.Qt.Key_Down)
                self.assertEqual(box.results.currentItem().text(), "Đọc sau · Code tutorial")
                QtTest.QTest.keyClick(box.edit, QtCore.Qt.Key_Return)
                launch.assert_called_once_with(url)
            finally:
                box.close()

    def test_save_browser_page_reads_address_on_request_and_stores_reminder(self):
        from reading_list import ReadingList
        from reading_ui import SavePageDialog

        store = ReadingList(self.a.ledger.path.with_name("browser-dialog-test.json"))
        window = (23, "Bài hướng dẫn - Chrome", "chrome.exe", (0, 0, 800, 600))
        with patch("winutil.browser_address", return_value="https://youtu.be/demo") as read_address:
            dialog = SavePageDialog(store, window)
            dialog.show()
            try:
                ends = time.time() + 2
                while not dialog.url.text() and time.time() < ends:
                    spin(0.03)
                read_address.assert_called_once_with(window)
                self.assertEqual(dialog.url.text(), "https://youtu.be/demo")
                dialog.marker.setText("2:30")
                dialog.reminder.setText("9h ngày mai")
                dialog._save()
                self.assertEqual(dialog.result(), QtWidgets.QDialog.Accepted)
                self.assertEqual(store.pages[0]["url"], "https://youtu.be/demo?t=150")
                self.assertGreater(store.pages[0]["reminder"], time.time())
            finally:
                dialog.close()

    def test_pet_follows_moved_window_and_owl_recovers_when_it_disappears(self):
        old = P.Seg(220, 40, 280, 17, 32)
        moved = P.Seg(260, 380, 620, 17, 372)
        grounds = [P.Seg(700, 0, 800, ("g", 0), 0), P.Seg(900, 820, 1600, ("g", 1), 0)]
        with patch.multiple(self.a, segs=[moved, *grounds], on=old.key, on_left=old.left,
                            px=150, y=old.y, state="idle", vx=0, vy=0):
            self.a._physics(0.033)
            self.assertEqual((self.a.px, self.a.y, self.a.on_left), (490, 260, moved.left))
        with patch.multiple(self.o, segs=grounds, on=old.key, on_left=old.left, px=150, y=220), \
                patch.object(self.o, "start_fly") as fly:
            self.o._physics(0.033)
            self.assertEqual(fly.call_args.args[0]["key"], grounds[0].key)

    def test_group_gather_uses_species_movement_and_alternative_route(self):
        self._calm()
        patches = []
        try:
            for p in self.pets:
                self._settle(p)
            for p in self.pets:
                ground = next(s for s in p.segs if isinstance(s.key, tuple) and s.key[0] == "g")
                p.px, p.y, p.on, p.on_left = ground.x1 - 50, ground.y, ground.key, ground.left
                p._set("idle", 60)
                patches.append(patch.object(p, "pending_jump", None))
                patches[-1].start()
            with patch("winutil.cursor_pos", return_value=(ground.x0 + 190, ground.y - 50)):
                self.fr.call_group()
            self.fr.tick()
            self.assertEqual([p.state for p in self.pets], ["slide", "curl", "fly", "surf"])
            self.a.goto = None
            self.a._set("idle", 0.5)
            with patch.object(self.a, "start_goto") as reroute:
                self.fr.tick()
                reroute.assert_called_once()
        finally:
            self.fr.gathering = None
            for handle in patches:
                handle.stop()
            for p in self.pets:
                p.goto = p.fly_goal = p.surf = None
                p.vx = p.vy = 0
                p._set("idle" if p.on is not None else "fall", 0.5)

    def test_panel_updates_when_macro_added(self):
        self.a.open_panel()
        dlg = self.a._panel_dlg
        dlg._navigate("macros")

        def macro_buttons():
            return [b.text() for b in dlg.findChildren(QtWidgets.QPushButton) if b.text().startswith("Mở: ")]

        before = macro_buttons()
        self.a.cfg.setdefault("macros", {})["macro mới thử"] = ["gmail"]       # như khi thêm từ Cài đặt hoặc menu
        spin(1.6)
        self.assertIn("Mở: macro mới thử", macro_buttons())
        self.assertEqual(len(macro_buttons()), len(before) + 1)
        del self.a.cfg["macros"]["macro mới thử"]
        spin(1.6)
        self.assertNotIn("Mở: macro mới thử", macro_buttons())
        dlg.close()
        self.assertEqual(ERRORS, [])

    def test_panel_routes_tools_to_selected_pet_and_returns_to_settings(self):
        from command_ui import CommandBox

        self.a.open_panel()
        panel = self.a._panel_dlg
        self.addCleanup(panel.close)
        panel._navigate("overview")
        panel._navigate("settings")
        settings = panel._pages["settings"]["scroll"].widget()
        next(b for b in settings.findChildren(QtWidgets.QPushButton) if b.text() == "Heo Ú").click()
        self.assertIs(panel.tabs.currentWidget(), panel._pages["settings_pig"]["scroll"])
        self.assertTrue(panel.tabs.currentWidget().widget().findChildren(QtWidgets.QCheckBox))
        panel._back_button.click()
        self.assertIs(panel.tabs.currentWidget(), panel._pages["settings"]["scroll"])
        panel._navigate("macros")
        try:
            macros = dict(self.a.cfg.get("macros", {}), demo=["gmail"])
            with patch.dict(self.a.cfg, {"macros": macros}), patch.object(self.b, "run_macro") as run, \
                    patch.object(self.b, "set_timer") as timer:
                panel._rebuild_page("macros")
                page = panel._pages["macros"]["scroll"].widget()
                choice = page.findChild(QtWidgets.QComboBox)
                choice.setCurrentIndex(choice.findData("pig"))
                page = panel._pages["macros"]["scroll"].widget()
                self.assertIs(page.findChild(CommandBox).executor, self.b)
                buttons = {b.text(): b for b in page.findChildren(QtWidgets.QPushButton)}
                buttons["Mở: demo"].click()
                buttons["Đặt hẹn giờ..."].click()
                run.assert_called_once_with("demo")
                timer.assert_called_once_with()
        finally:
            panel._switch_macro_pet("penguin")
        self.assertEqual(ERRORS, [])

    def test_panel_has_tab_per_pet_with_own_colors(self):
        self.a.open_panel()
        dlg = self.a._panel_dlg
        titles = [dlg.tabs.tabText(i) for i in range(dlg.tabs.count())]
        self.assertEqual(titles[:5], ["Tổng quan", "Cánh Cụt", "Heo Ú", "Cú Lười", "Bạch Tuộc"])
        import panel_ui
        styles = {sp: panel_ui.pet_style(sp) for sp in panel_ui.PET_ORDER}
        self.assertEqual(len(set(styles.values())), 4)                 # mỗi pet một bảng màu
        self.assertNotIn("#5c328c", panel_ui.NEUTRAL_STYLE)            # tổng quan trắng đen, không tím
        for sp in panel_ui.PET_ORDER:
            dlg._navigate(sp)
            spin(0.8)
        bars = dlg.findChildren(QtWidgets.QProgressBar)
        self.assertGreaterEqual(len(bars), 4 * 4 + 1)                  # 4 chỉ số mỗi pet + giận của cánh cụt
        for sp, label in zip(panel_ui.PET_ORDER, ("Trượt băng tuyết", "Cuộn tròn rồi lăn", "Bay lên", "Ngụp lặn")):
            page = dlg._pages[sp]["scroll"].widget()
            controls = page.findChildren(QtWidgets.QCheckBox)
            present = next(c for c in controls if c.text() == "Có mặt trên màn hình")
            self.assertTrue(present.isEnabled())
            self.assertIn(label, [b.text() for b in page.findChildren(QtWidgets.QPushButton)])
            self.assertIn("Chơi bóng", [b.text() for b in page.findChildren(QtWidgets.QPushButton)])
        penguin_page = dlg._pages["penguin"]["scroll"].widget()
        present = next(c for c in penguin_page.findChildren(QtWidgets.QCheckBox) if c.text() == "Có mặt trên màn hình")
        self._calm()
        self._settle(self.a)
        spin(0.6)                                                      # trang có thể tự dựng lại khi chỉ số đổi: lấy nút sau cùng
        penguin_page = dlg._pages["penguin"]["scroll"].widget()
        present = next(c for c in penguin_page.findChildren(QtWidgets.QCheckBox) if c.text() == "Có mặt trên màn hình")
        buttons = [b.text() for b in penguin_page.findChildren(QtWidgets.QPushButton)]
        self.assertIn("Cõng bạn trượt băng", buttons)
        self.assertIn("Cõng bạn lăn tròn", [b.text() for b in dlg._pages["pig"]["scroll"].widget().findChildren(QtWidgets.QPushButton)])
        slide = next(b for b in penguin_page.findChildren(QtWidgets.QPushButton) if b.text() == "Trượt băng tuyết")
        slide.click()
        self.assertEqual(self.a.state, "slide")
        try:
            present.setChecked(False)
            self.assertNotIn(self.a, self.fr.active())
            self.assertFalse(self.a.isVisible())
            self.assertIn(self.b, self.fr.active())
            self.assertTrue(self.b.isVisible())
            self.assertIs(self.fr.role("macro"), self.b)
            self.a.toggle_hidden()
            self.assertFalse(self.b.isVisible())
            self.a.toggle_hidden()
            self.assertTrue(self.b.isVisible())
            self.assertFalse(self.a.isVisible())
        finally:
            self.fr.set_enabled(self.a, True)
        dlg.close()
        self.assertEqual(ERRORS, [])

    def test_panel_macro_edit_rename_delete_and_reminders(self):
        self.a.open_panel()
        dlg = self.a._panel_dlg
        dlg._navigate("macros")
        macros = self.a.cfg.setdefault("macros", {})
        dlg._store_macro(None, "thử một", ["gmail"])
        dlg._store_macro(None, "thử hai", ["youtube"])
        dlg._store_macro("thử một", "thử ba", ["gmail", "drive"])       # đổi tên giữ nguyên vị trí
        names = list(macros)
        self.assertEqual(macros["thử ba"], ["gmail", "drive"])
        self.assertLess(names.index("thử ba"), names.index("thử hai"))
        self.assertNotIn("thử một", macros)
        spin(1.6)
        labels = [b.text() for b in dlg.findChildren(QtWidgets.QPushButton)]
        self.assertIn("Mở: thử ba", labels)
        self.assertIn("Mở: thử hai", labels)
        n = len(self.a.reminders.items)
        self.a.reminders.add(time.time() + 3600, "việc thử bảng")
        dlg._navigate("reminders")
        spin(1.6)
        self.assertTrue(any("việc thử bảng" in l.text() for l in dlg.findChildren(QtWidgets.QLabel)))
        self.a.reminders.clear()
        for k in ("thử ba", "thử hai"):
            macros.pop(k, None)
        spin(1.6)
        self.assertEqual(len(self.a.reminders.items), 0)
        dlg.close()
        self.assertEqual(ERRORS, [])

    def _calm(self):
        """Dừng mọi cảnh của nhóm bạn và việc ăn uống còn sót, để test hành vi của từng pet không bị chen ngang."""
        self.fr.timer.stop()                                            # không cho nhóm bạn tự diễn cảnh chen ngang
        self.addCleanup(self.fr.timer.start)
        self.fr.queue = None
        self.fr.gathering = None
        if self.fr.scene:
            self.fr._end(self.fr.scene)
        for p in self.pets:
            del p.foods[:]
            p.social = False
            p.cfg["chatty"] = False

    def _settle(self, p):
        """Đợi pet đứng trên một mặt phẳng rồi giữ yên (không để nó tự chọn việc khác)."""
        t0 = time.time()
        while time.time() - t0 < 6 and (p.on is None or p.state in ("jump", "fall")):
            spin(0.1)
        p._set("idle", 60.0)
        p.vx = 0.0
        spin(0.2)

    def test_only_pig_rolls_with_smoke_and_bounce(self):
        for p in (self.a, self.o, self.c):                              # các pet khác không có khung cuộn tròn
            self.assertNotIn("curl", p.frames)
        self.assertIn("curl", self.b.frames)
        self._calm()
        self._settle(self.b)
        self.b.roll(dur=3.0, direction=1)
        smoke, states, bounces, ys = 0, set(), 0, []
        t0 = time.time()
        last_dir = self.b.dir
        while time.time() - t0 < 4.5:
            spin(0.05)
            smoke = max(smoke, sum(1 for q in self.b.particles if q["kind"] == "smoke"))
            states.add(self.b.state)
            ys.append(self.b.y)
            if self.b.dir != last_dir:
                bounces += 1
                last_dir = self.b.dir
        self.assertIn("roll", states)
        self.assertTrue(states - {"curl", "roll"})                      # lăn có hạn giờ: hết giờ chuyển sang trạng thái khác
        self.assertGreater(smoke, 0)                                    # có khói
        self.assertGreater(max(ys) - min(ys), 5)                        # có nảy lên xuống như bóng
        spin(2.5)
        self.b.goto = None
        self._settle(self.b)
        self.assertIsNotNone(self.b.on)
        seg = self.b._seg_here()
        tx =self.b.px + (160 if seg is None or self.b.px + 160 < seg.x1 - 20 else -160)
        g = dict(x=tx, run=False, tol=14.0, until=time.time() + 9, finished=False, done=False)
        self.b.roll(dur=6.0, direction=1 if tx > self.b.px else -1, goto=g, quiet=True)     # lăn như một cách di chuyển
        t0 = time.time()
        while time.time() - t0 < 11 and not g["finished"]:
            spin(0.1)
        self.assertTrue(g["finished"])
        self.assertIsNone(self.b.goto)
        self.b._set("idle", 1.0)
        self._settle(self.b)
        self.o.do_roll()                                                # cú nhờ heo lăn thay
        spin(0.8)
        self.assertIn(self.b.state, ("curl", "roll"))
        self.b.roll_ang = 0.0
        self.b._set("idle", 1.0)
        self.assertEqual(ERRORS, [])

    def test_penguin_walk_slide_and_landing(self):
        self._calm()
        for p in (self.b, self.o, self.c):                              # chỉ cánh cụt có khung trượt băng
            self.assertNotIn("slide", p.frames)
        self.assertIn("slide", self.a.frames)
        self._settle(self.a)
        ground = next(s for s in self.a.segs if isinstance(s.key, tuple) and s.key[0] == "g")
        self.a.px, self.a.y, self.a.on, self.a.on_left = (ground.x0 + ground.x1) / 2, ground.y, ground.key, ground.left
        self.a.st["energy"] = 100
        with patch.dict(self.a.cfg, {"slide": True, "follow_mouse": False, "sleepy": False}):
            with patch.object(P.random, "choices", return_value=["walk"]):
                for chance, expected in ((0.8, "walk"), (0.8, "walk"), (0.3, "slide"), (0.3, "slide")):
                    with patch.object(P.random, "random", return_value=chance):
                        self.a._pick()
                    self.assertEqual(self.a.state, expected)
                    if expected == "slide":
                        self.assertGreaterEqual(self.a.slide_total, 0.9)
                        self.assertLessEqual(self.a.slide_total, 4.2)
        self.a.start_slide(direction=1, dur=1.5)
        kinds, states = set(), set()
        t0 = time.time()
        while time.time() - t0 < 2.2:
            spin(0.05)
            kinds |= {q["kind"] for q in self.a.particles}
            states.add(self.a.state)
        self.assertTrue(states & {"slide", "dizzy"})                   # (có tường chắn ngay thì dừng sớm)
        self.assertTrue({"spray", "track"} <= kinds)                    # bụi tuyết + vệt băng
        self.assertTrue(states - {"slide"})                             # trượt có hạn: sau đó chuyển sang trạng thái khác
        # trượt băng như một cách di chuyển tới toạ độ x
        self._settle(self.a)
        seg0 = self.a._seg_here()
        tx = self.a.px + (200 if self.a.px + 200 < seg0.x1 - 40 else -200)
        g = dict(x=tx, run=False, tol=14.0, until=time.time() + 9, finished=False, done=False)
        self.a.start_slide(dur=4.0, direction=1 if tx > self.a.px else -1, goto=g, quiet=True)
        t0 = time.time()
        while time.time() - t0 < 11 and not g["finished"]:
            spin(0.1)
        self.assertTrue(g["finished"])
        self.assertIsNone(self.a.goto)
        # Rơi từ trên cao thì tiếp đất như bình thường.
        self._settle(self.a)
        seg = self.a._seg_here()
        self.assertIsNotNone(seg)
        self.a.px = (seg.x0 + seg.x1) / 2
        self.a.on = None
        self.a.y = seg.y - 300
        self.a.vy, self.a.vx = 0.0, 80.0
        self.a._set("fall", 99)
        self.a.particles.clear()
        deadline = time.time() + 2.0
        while self.a.on is None and time.time() < deadline:
            spin(0.02)
        self.assertIsNotNone(self.a.on)
        self.assertNotEqual(self.a.state, "slide")
        self.assertFalse({"spray", "track", "flake"} & {q["kind"] for q in self.a.particles})
        self.assertEqual(ERRORS, [])

    def test_penguin_keeps_sliding_over_platform_edges(self):
        self._calm()
        p = self.a
        self._settle(p)
        left, top, right, bottom = p.vbounds
        center = (left + right) / 2
        high = P.Seg(bottom - 300, left, center, "high-test", left)
        middle = P.Seg(bottom - 150, center, center + 150, "middle-test", center)
        low = P.Seg(bottom, left, right, "low-test", left)
        p.px, p.y, p.on = center - 3, high.y, high.key
        p.vx = p.vy = 0
        p.drop_key = None
        p.particles.clear()

        with patch.object(p, "segs", [high, middle, low]), patch.object(p, "walls", []):
            p.start_slide(v0=250, direction=1, dur=0.5, quiet=True)
            visited = []
            airborne = False
            for _ in range(125):
                if p.on is None:
                    airborne = True
                    self.assertEqual(p.state, "slide")
                p._ai(0.02)
                p._physics(0.02)
                if p.on in (middle.key, low.key) and p.on not in visited:
                    visited.append(p.on)
                    self.assertEqual(p.state, "slide")
                    self.assertGreater(p.vx, 0)
                    self.assertGreaterEqual(p.state_t, 0.55)
                if p.on == low.key:
                    break
            self.assertTrue(airborne)
            self.assertEqual(visited, [middle.key, low.key])
        self._settle(p)

    def test_four_pet_tower_surfs_and_flaps(self):
        self._calm()
        team = self.fr.tower_team()
        self.assertEqual(team, (self.c, self.b, self.a, self.o))
        octopus, pig, penguin, owl = team
        for p in team:
            self._settle(p)
        seg = next(s for s in octopus.segs if isinstance(s.key, tuple) and s.key[0] == "g")
        self.assertIsNotNone(seg)
        center = (seg.x0 + seg.x1) / 2
        for p, offset in zip(team, (0, -85, 135, 220)):
            p.px, p.y, p.on, p.on_left = center + offset, seg.y, seg.key, seg.left
            p.vy = 0.0
        self.assertTrue(self.fr.route("bốn bạn xếp tháp lướt nước", octopus))
        self.assertEqual(self.fr.scene["name"], "tower")
        compressed_layers = []
        impact = self.fr._tower_impact

        def record_impact(carriers, strength=0.16):
            impact(carriers, strength)
            if tuple(carriers) == (octopus, pig):
                compressed_layers.append(pig.tower_compression > 0 and octopus.tower_compression > 0)

        impact_patch = patch.object(self.fr, "_tower_impact", side_effect=record_impact)
        impact_patch.start()
        self.addCleanup(impact_patch.stop)
        self.fr.timer.start()
        try:
            expected_states = ("surf", "roll", "slide", "fly")
            starts = {p: p.px for p in team}
            moved = set()
            saw_half_submerged = False
            saw_ripple = False
            balance_offsets = []
            deadline = time.time() + 18
            while time.time() < deadline:
                spin(0.08)
                if (owl.ride_on, penguin.ride_on, pig.ride_on) == (penguin, pig, octopus):
                    if owl.tower_balance is not None:
                        self.assertIsNone(octopus.surf)
                        direction = 1 if owl.tower_balance[2] > 0 else -1
                        balance_offsets.append(direction * (owl.px - octopus.px))
                    if octopus.surf and octopus.surf["phase"] == "glide":
                        break
                    continue
                if pig.ride_on is octopus:
                    saw_ripple |= any(p["kind"] == "ripple" for p in octopus.particles)
                for p, state in zip(team, expected_states):
                    if p.ride_on is None and p.state == state and abs(p.px - starts[p]) > 8 * p.u:
                        moved.add(p)
                if octopus.surf and octopus.surf["phase"] == "glide" and pig.ride_on is None:
                    saw_half_submerged |= abs(octopus.sink - octopus.half_sink) < 0.01     # nửa người: mặt nước dưới miệng (mắt, miệng, hai tay hở)
            self.assertEqual(moved, set(team))
            self.assertTrue(saw_half_submerged)
            self.assertTrue(saw_ripple)
            self.assertEqual(compressed_layers, [True])
            primary_lean = max(balance_offsets, default=0)
            counter_lean = -min(balance_offsets, default=0)
            self.assertGreater(primary_lean, 3 * owl.u)
            self.assertGreater(counter_lean, 0.5 * owl.u)
            self.assertLess(counter_lean, primary_lean * 0.65)
            self.assertTrue(all(p.tower_balance is None for p in team))
            self.assertIsNotNone(octopus.surf)
            self.assertEqual(octopus.surf["phase"], "glide")
            self.assertAlmostEqual(octopus.sink, octopus.half_sink, delta=0.01)
            self.assertEqual(octopus.cur_anim(), "surf")
            self.assertEqual((owl.ride_on, penguin.ride_on, pig.ride_on), (penguin, pig, octopus))
            self.assertEqual(owl.cur_anim(), "fly")
            self.assertGreater(octopus.y, pig.y)
            self.assertGreater(pig.y, penguin.y)
            self.assertGreater(penguin.y, owl.y)
            start_x = octopus.px
            spin(0.45)
            self.assertGreater(abs(octopus.px - start_x), 12)
            self.assertAlmostEqual(owl.px, octopus.px, delta=25)
        finally:
            if self.fr.scene:
                self.fr._end(self.fr.scene)
            spin(1.4)
        self.assertIsNone(octopus.surf)
        self.assertTrue(all(p.ride_on is None for p in team))
        self.assertTrue(all(p.tower_balance is None and p.tower_compression == 0 for p in team))
        self.assertEqual(ERRORS, [])

    def test_owl_flapping_drops_leaves_and_clouds(self):
        owl = self.o
        self._calm()
        self._settle(owl)
        self.assertTrue(owl.isVisible())
        owl.particles.clear()
        owl.start_fly(dict(x=owl.px + 200, key=owl.on, y=owl.y - 150, tol=16, until=time.time() + 6,
                           finished=False, done=False))
        kinds = set()
        for _ in range(16):
            spin(0.15)
            kinds |= {q["kind"] for q in owl.particles}
        owl.land()
        spin(1.0)
        self.assertTrue({"leaf", "spark"} <= kinds, kinds)   # mây có thể chưa xuất hiện nếu bay chậm
        fx = {"leaf", "cloud", "spark"}
        for sp in self.pets:                                    # loài khác không có hiệu ứng vỗ cánh
            if sp is not owl:
                self.assertFalse({q["kind"] for q in sp.particles} & fx)
        owl.particles.clear()
        owl._set("tower_flap", 99)                              # dang cánh trên tháp cũng có hiệu ứng
        seen = set()
        for _ in range(20):
            spin(0.15)
            seen |= {q["kind"] for q in owl.particles}
        self.assertTrue(seen & {"leaf", "spark", "cloud"})
        owl._set("idle", 0.5)
        self.assertEqual(ERRORS, [])

    def _backride_check(self, carrier, rider, scene, states):
        self._calm()
        for p in (carrier, rider):
            self._settle(p)
        seg = next(s for s in carrier.segs if isinstance(s.key, tuple) and s.key[0] == "g")
        center = (seg.x0 + seg.x1) / 2
        for p, off in ((carrier, -120), (rider, -40)):
            p.px, p.y, p.on, p.on_left = center + off, seg.y, seg.key, seg.left
            p.vy = 0.0
        self.fr._run(scene, carrier, rider)
        self.fr.timer.start()
        seen = set()
        try:
            deadline = time.time() + 30
            while time.time() < deadline and not (rider.ride_on is carrier and carrier.state in states):
                spin(0.08)
            self.assertIs(rider.ride_on, carrier)
            self.assertIn(carrier.state, states)
            for _ in range(10):
                spin(0.1)
                seen.add(carrier.state)
                if rider.ride_on is carrier:
                    self.assertLess(rider.y, carrier.y)         # ngồi trên lưng, cao hơn người cõng
                    self.assertAlmostEqual(rider.px, carrier.px, delta=carrier.sw)
        finally:
            if self.fr.scene:
                self.fr._end(self.fr.scene)
            spin(1.2)
        self.assertIsNone(rider.ride_on)
        self.assertEqual(ERRORS, [])

    def test_penguin_carries_friend_while_sliding(self):
        self._backride_check(self.a, self.o, "slideride", ("slide",))

    def test_pig_carries_friend_while_rolling(self):
        self._backride_check(self.b, self.a, "rollride", ("curl", "roll"))

    def test_scene_starts_and_ends_cleanly(self):
        a, b = self.a, self.b
        ok = self.fr.start("hug", a, b)
        self.assertTrue(ok)
        spin(1.0)
        self.fr.queue = None                                     # nếu đang chờ gặp nhau thì thôi, đừng bắt đầu muộn
        if self.fr.scene:
            self.fr._end(self.fr.scene)                          # kết thúc sớm: phải thả cả hai về bình thường
        spin(0.5)
        self.assertFalse(a.social or b.social)
        self.assertEqual(ERRORS, [])


if __name__ == "__main__":
    unittest.main()
