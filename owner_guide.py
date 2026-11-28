"""Dẫn một pet theo con trỏ và phối hợp khi cần đổi bề mặt."""
import math
import time

from PyQt5 import QtCore

from config import TEST_MODE, clamp
from mouse_wheel import MouseWheel
import winutil


class CursorGuide(QtCore.QObject):
    HOLD_MS = 2000

    def __init__(self, mode):
        super().__init__(mode)
        self.mode = mode
        self.pet = None
        self.route = None
        self.pointer = None
        self.surface = None
        self.step = None
        self.lift = None
        self.notice_at = 0.0
        self.pressed = None
        self.press_point = None
        self.press_at = 0.0
        self.mouse_wheel = MouseWheel(self._native_wheel)
        self.hold_timer = QtCore.QTimer(self, singleShot=True, timerType=QtCore.Qt.PreciseTimer,
                                        timeout=self._confirm_hold)
        self.timer = QtCore.QTimer(self, interval=25, timerType=QtCore.Qt.PreciseTimer, timeout=self._tick)

    def controls(self, pet):
        return (self.pressed is pet or self.pet is pet or self.is_lifting(pet)
                or (self.route is not None and self.route["actor"] is pet))

    def is_lifting(self, pet):
        return self.lift is not None and self.lift["pet"] is pet

    def begin_lift(self, pet):
        if self.lift is not None or pet.dragging:
            return False
        self._clear_press()
        x, y = winutil.cursor_pos()
        self.lift = dict(pet=pet, start=(x, y), active=False)
        return True

    def move_lift(self, pet):
        lift = self.lift
        point = winutil.cursor_pos()
        if not lift["active"]:
            if math.dist(point, lift["start"]) < max(3, 3 * pet.u):
                return
            self._finish_route()
            self.step = None
            if self.pet is not None:
                self.mode.cancel_moves(self.pet)
            self.mode.cancel_moves(pet)
            if pet.friends and pet.friends.scene and pet in pet.friends.scene["pets"]:
                pet.friends._end(pet.friends.scene)
            pet._wake_for()
            pet.dragging = True
            pet.goto = pet.fly_goal = pet.surf = pet.climb_goal = pet.pending_jump = None
            pet.on = pet.hang_on = pet.ride_on = pet.drop_key = None
            pet.follow_until = 0.0
            pet.thrown = pet.shaken = False
            pet.vx = pet.vy = 0.0
            pet._set("drag", 9999)
            x, y = lift["start"]
            lift.update(active=True, offset=(x - pet.px, y - pet.y))
            pet.raise_()
        dx, dy = lift["offset"]
        pet.px, pet.y = point[0] - dx, point[1] - dy
        pet._place()

    def end_lift(self, pet):
        if not self.is_lifting(pet):
            return False
        self.move_lift(pet)
        return not self._drop_lift()

    def _drop_lift(self):
        lift, self.lift = self.lift, None
        if lift is None or not lift["active"]:
            return False
        pet = lift["pet"]
        pet.dragging = False
        floor, x = pet.landing_near(pet.px, pet.y)
        if floor is not None and abs(floor.y - pet.y) <= 24 * pet.u and abs(x - pet.px) <= 24 * pet.u:
            self._put_down(pet, floor, x)
        else:
            pet._set("fall", 99)
        self.pointer = winutil.cursor_pos()
        self.surface = self.pet._seg_here() if self.pet is not None else None
        return True

    def begin_press(self, pet):
        if self.lift is not None:
            return
        self._clear_press()
        self.pressed = pet
        self.press_point = winutil.cursor_pos()
        self.press_at = time.monotonic()
        if self.pet is pet:
            return
        actor = self.route["actor"] if self.route is not None else None
        if actor is not pet and pet.goto is None and pet.state in ("walk", "run", "sit", "look") and self.mode._ready(pet):
            pet.vx = 0
            pet._set("idle", self.HOLD_MS / 1000 + 0.3)
        self.hold_timer.start(self.HOLD_MS)
        pet.update()

    def move_press(self, pet):
        if self.pressed is pet and math.dist(winutil.cursor_pos(), self.press_point) > max(12, 14 * pet.u):
            self._clear_press()

    def end_press(self, pet):
        self.move_press(pet)
        if self.pressed is not pet:
            return
        if self.pet is pet:
            self.stop()
        else:
            self._clear_press()
            self.pointer = winutil.cursor_pos()

    def hold_progress(self, pet):
        if self.pressed is pet and self.hold_timer.isActive():
            return clamp((time.monotonic() - self.press_at) * 1000 / self.HOLD_MS, 0, 1)
        return None

    def _clear_press(self):
        self.hold_timer.stop()
        pet, self.pressed = self.pressed, None
        if pet is not None:
            pet.update()

    def _confirm_hold(self):
        pet = self.pressed
        if pet is None:
            return
        self.move_press(pet)
        if self.pressed is pet:
            self._clear_press()
            self.select(pet)

    def select(self, pet):
        if not self.mode.enabled:
            return False
        if self.pet is pet:
            self.stop()
            return True
        if pet not in self.mode.pets() or pet.seek or pet.dragging or pet.errand or pet.focus_until:
            return True
        self.stop()
        if pet.friends and pet.friends.scene and pet in pet.friends.scene["pets"]:
            pet.friends._end(pet.friends.scene)
        self.pet = pet
        pet._wake_for()
        pet.follow_until = 0.0
        pet.pending_jump = None
        self.mode.cancel_moves(pet)
        pet.goto = None
        pet.vx = 0
        if pet.on is not None and pet.ride_on is None:
            pet._set("idle", 0.8)
        self.pointer = winutil.cursor_pos()
        self.surface = pet._seg_here()
        self.notice_at = 0.0
        if not TEST_MODE:
            self.mouse_wheel.start(int(self.mode.hub.winId()))
        self.timer.start()
        pet.update()
        return True

    def stop(self):
        pet = self.pet
        self._clear_press()
        self.mouse_wheel.stop()
        self.timer.stop()
        self._finish_route()
        self._drop_lift()
        self.pet = None
        self.surface = self.step = None
        if pet is not None:
            self.mode.cancel_moves(pet)
            pet.update()

    def _finish_route(self):
        if self.route is None:
            return
        actor = self.route["actor"]
        pet = self.pet
        self.route = None
        if pet is not None and (pet.hang_on is actor or pet.ride_on is actor):
            pet.hang_on = pet.ride_on = None
            pet.on = None
            pet._set("fall", 99)
        self.mode.cancel_moves(actor)

    def _tick(self):
        pet = self.pet
        if not self.mode.enabled or pet is None or pet not in self.mode.pets():
            self.stop()
            return
        if self.lift is not None:
            return
        if self.route is not None:
            self._advance()
            self.pointer = winutil.cursor_pos()
            return
        if self.pressed is not None or pet.dragging or pet.social or pet.errand or pet.hang_on or pet.ride_on:
            return
        point = winutil.cursor_pos()
        here = pet._seg_here()
        if here is not None:
            self.surface = here
        elif pet.can_fly and pet.state == "fly" and self.surface is not None:
            here = self._current_target(dict(target=self.surface, x=pet.px))
        if self.step is not None:
            self._change_level(pet, here)
            return
        if here is not None and abs(point[0] - self.pointer[0]) >= max(2, 2 * pet.u):
            self.pointer = point
            self._horizontal(pet, self._landing_x(pet, here, point[0]), here)

    def _native_wheel(self, delta):
        pet = self.pet
        QtCore.QTimer.singleShot(0, lambda: self.wheel(pet, delta))

    def wheel(self, pet, delta):
        if pet is None or self.pet is not pet or self.lift is not None or not delta:
            return False
        self.step = (1 if delta > 0 else -1, winutil.cursor_pos()[0], time.monotonic() + 10)
        if self.route is None:
            self._tick()
        return True

    def _change_level(self, pet, here):
        direction, cursor_x, deadline = self.step
        if time.monotonic() >= deadline:
            self.step = None
            return
        if here is None:
            return
        candidates = [(seg, self._landing_x(pet, seg, cursor_x)) for seg in pet.segs
                      if direction * (here.y - seg.y) > 6 * pet.u and seg.x1 - seg.x0 >= 2 * pet.sw / 3]
        if not candidates:
            room = here.y - pet.vbounds[1] - pet.sh - 30 * pet.u
            hover = clamp(room, 0, 112 * pet.u) if direction > 0 else 0
            if hover < 20 * pet.u:
                self.step = None
                self._notice(pet, "Đang ở tầng thấp nhất." if direction < 0 else "Trên này hết chỗ bay lên rồi.")
                return
            target, x = here, self._landing_x(pet, here, pet.px)
        else:
            hover = 0
            target, x = min(candidates, key=lambda entry: abs(entry[0].y - here.y) + 1.5 * abs(entry[1] - cursor_x))
        if pet.state != "fly":
            self.mode.cancel_moves(pet)
        if self._travel(pet, here, target, x, hover=hover):
            self.step = None
            self.pointer = winutil.cursor_pos()

    def _landing_x(self, pet, seg, x):
        margin = min(pet.sw * 0.4 + 3, (seg.x1 - seg.x0) / 2)
        return clamp(x, seg.x0 + margin, seg.x1 - margin)

    def _fly_to(self, actor, x, target=None, *, y=None):
        goal = dict(x=x, y=y, tol=max(6, 8 * actor.u), speed=350,
                    takeoff_time=0.15, steering=4.2,
                    until=time.time() + 14, finished=False, done=False)
        if target is not None:
            goal.update(key=target.key, left=target.left)
        if actor.state == "fly":
            actor.fly_goal = goal
        else:
            actor.start_fly(goal)
        self.mode.moves[actor, "fly_goal"] = goal
        return goal

    def _ground_goal(self, actor, x, *, direct=False):
        travel = abs(x - actor.px) / (90 * actor.u * max(0.3, actor.cfg["speed"]))
        duration = max(2, travel + 1.6)
        goal = dict(x=x, run=False, tol=max(8, 10 * actor.u),
                    until=time.time() + duration, finished=False, done=False)
        if direct:
            goal.update(tol=max(4, 5 * actor.u), stop_slack=0, brake_distance=55)
        direction = 1 if x >= actor.px else -1
        if actor.on is None:
            actor.goto = goal
        elif actor.species == "pig":
            actor.roll(dur=duration, direction=direction, goto=goal, quiet=True)
            actor.state_t = 0.14
            if direct:
                actor.roll_cd = 0.0
        else:
            actor.start_slide(v0=290 * actor.cfg["speed"], dur=duration,
                              direction=direction, goto=goal, quiet=True)
        self.mode.moves[actor, "goto"] = goal
        return goal

    def _horizontal(self, pet, x, target):
        if abs(pet.px - x) < max(4, 5 * pet.u) and pet.goto is None and pet.surf is None:
            return
        if pet.can_fly:
            self._fly_to(pet, x, target)
        elif pet.sp.get("swim"):
            sf = pet.surf
            if sf is not None and sf is self.mode.moves.get((pet, "surf")):
                sf["goals"] = [x]
                if sf["phase"] == "out":
                    sf["phase"], sf["t"] = "in", pet.sink / sf["depth"] * sf["dive_time"]
            elif pet.start_surf((x,), dive_time=0.22, stop_distance=5):
                self.mode.moves[pet, "surf"] = pet.surf
        else:
            goal = pet.goto
            if (goal is not None and goal is self.mode.moves.get((pet, "goto"))
                    and pet.state in ("curl", "roll", "slide")):
                goal["x"] = x
                goal["until"] = time.time() + 8
                if pet.state != "curl":
                    pet.state_t = max(2, pet.state_t)
            else:
                self._ground_goal(pet, x, direct=True)

    def _notice(self, pet, message):
        now = time.monotonic()
        if now >= self.notice_at:
            pet.say(message, 3, priority=True)
            self.notice_at = now + 4

    def _travel(self, pet, here, target, x, *, hover=0):
        if pet.can_fly:
            goal = self._fly_to(pet, x, y=target.y - hover) if hover else self._fly_to(pet, x, target)
            self.route = dict(stage="rise" if hover else "fly", actor=pet, target=target, x=x,
                              goal=goal, until=time.monotonic() + 15, hover=hover)
            return True
        going_down = target.y > here.y
        if going_down and not pet.sp.get("swim"):
            self._descend(pet, here, target, x)
            return True
        helpers = [p for p in self.mode.pets() if p is not pet and not p.seek and self.mode._ready(p)]
        riders = [p for p in helpers if p.species in ("pig", "penguin") and p.on == pet.on
                  and p._seg_here() == here and abs(p.px - pet.px) <= 320 * pet.u]
        if going_down and riders:
            actor = min(riders, key=lambda p: abs(p.px - pet.px))
            actor._wake_for()
            pet.vx = 0.0
            pet._set("sit", 20)
            pickup = clamp(pet.px, here.x0 + 26 * actor.u, here.x1 - 26 * actor.u)
            goal = self._ground_goal(actor, pickup) if abs(actor.px - pickup) > 20 * actor.u else None
            self.route = dict(stage="meet", actor=actor, origin=here, target=target, x=x, goal=goal,
                              until=time.monotonic() + 12)
            return True
        owl = next((p for p in self.mode.pets() if p.can_fly and not p.seek and
                    (p in helpers or (p.state == "fly" and not (p.social or p.errand or p.focus_until or p.dragging)))), None)
        if owl is None:
            self._notice(pet, "Mình đang đợi Cú đến gắp lên." if not going_down else "Mình đang đợi bạn đến đón xuống.")
            return False
        owl._wake_for()
        pet.vx = 0.0
        pet._set("sit", 20)
        goal = self._fly_to(owl, pet.px, y=pet.y - 35.4 * owl.n)
        self.route = dict(stage="pickup", actor=owl, origin=here, target=target, x=x, goal=goal, hover=hover,
                          until=time.monotonic() + 15)
        return True

    def _descend(self, actor, here, target, x):
        # Dùng mép gần đích nhất. Nếu bề mặt dưới nằm ngay sát phía trong mép, chừa một đoạn phanh.
        margin = min(max(12, 24 * actor.u), (here.x1 - here.x0) / 2)
        edges = (here.x0 + margin, here.x1 - margin)
        edge = min(edges, key=lambda e: abs(e - x) + abs(e - actor.px) * 0.4)
        goal = self._ground_goal(actor, edge) if abs(edge - actor.px) > 22 * actor.u else None
        self.route = dict(stage="edge", actor=actor, origin=here, target=target, x=x, goal=goal,
                          until=time.monotonic() + 18)

    def _current_target(self, route):
        old = route["target"]
        candidates = [s for s in self.pet.segs if s.key == old.key]
        if not candidates:
            return None
        return min(candidates, key=lambda s: abs(clamp(route["x"], s.x0, s.x1) - route["x"]))

    def _advance(self):
        route, pet = self.route, self.pet
        actor, stage, goal = route["actor"], route["stage"], route["goal"]
        now = time.monotonic()
        target = self._current_target(route)
        if actor not in self.mode.pets() or actor.dragging or now >= route["until"] or target is None:
            self._finish_route()
            return
        if stage in ("pickup", "meet", "edge") and goal is not None and not goal["finished"]:
            # Nếu đã rời mép vì nền biến mất, chuyển thẳng sang pha rơi có điều hướng.
            if stage != "edge" or actor.on is not None:
                return
        if stage == "fly" and goal["finished"]:
            self._finish_route()
        elif stage == "rise" and goal["finished"]:
            if goal["done"]:
                route.update(stage="hover", land_at=now + 3, until=now + 16)
            else:
                self._finish_route()
        elif stage == "hover":
            down = self.step is not None and self.step[0] < 0
            if down or now >= route["land_at"]:
                if down:
                    self.step = None
                if actor is pet:
                    route.update(stage="fly", goal=self._fly_to(actor, route["x"], target))
                else:
                    route.update(stage="carry", hover=0,
                                 goal=self._fly_to(actor, route["x"], y=target.y - 35.4 * actor.n))
        elif stage == "pickup":
            if not goal["done"] or pet.on != route["origin"].key:
                self._finish_route()
                return
            route.update(stage="pickup_ready", ready_at=now + 0.22)
        elif stage == "pickup_ready" and now >= route["ready_at"]:
            if pet.on != route["origin"].key:
                self._finish_route()
                return
            pet.hang_on, pet.on = actor, None
            pet._set("hang", 99)
            pet.raise_()
            x = clamp(route["x"], target.x0 + 10, target.x1 - 10)
            y = target.y - 35.4 * actor.n - route["hover"]
            route.update(stage="carry", goal=self._fly_to(actor, x, y=y), until=now + 16)
        elif stage == "carry":
            goal["y"] = target.y - 35.4 * actor.n - route["hover"]
            goal["x"] = clamp(route["x"], target.x0 + 10, target.x1 - 10)
            if goal["finished"]:
                if goal["done"] and pet.hang_on is actor:
                    if abs(actor.y - goal["y"]) >= 14 * actor.u or abs(actor.px - goal["x"]) >= 16 * actor.u:
                        route["goal"] = self._fly_to(actor, goal["x"], y=goal["y"])
                        return
                    if route["hover"]:
                        route.update(stage="hover", land_at=now + 3, until=now + 16)
                        return
                    pet.hang_on = None
                    self._put_down(pet, target, actor.px)
                    self.route = None
                    self._fly_to(actor, clamp(actor.px + 55 * actor.u, target.x0 + 12, target.x1 - 12), target)
                else:
                    self._finish_route()
        elif stage == "meet":
            if actor.on != pet.on or pet.on is None or abs(actor.px - pet.px) > pet.sw:
                self._finish_route()
                return
            pet.vy = -600 * pet.u
            pet.vx = (actor.px - pet.px) / 0.43
            pet.on = None
            pet._set("jump", 0.9)
            route.update(stage="mount", mount_at=now + 0.43, until=now + 2)
        elif stage == "mount" and now >= route["mount_at"]:
            here = actor._seg_here()
            if here is None or abs(actor.px - pet.px) > 34 * pet.u:
                self._finish_route()
                return
            pet.ride_on, pet.ride_dx = actor, 0
            pet._set("sit", 15)
            pet.raise_()
            self._descend(actor, here, target, route["x"])
        elif stage == "edge":
            goal = self._ground_goal(actor, route["x"])
            if actor.y < target.y - 9 * actor.u:
                actor.drop_key = actor.on
                actor.on = None
                actor.vy = max(actor.vy, 40 * actor.u)
                actor.roll_cd = 0
                actor._set("roll" if actor.species == "pig" else "slide", max(actor.state_t, 3))
            route.update(stage="down", goal=goal, until=now + 12)
        elif stage == "down":
            if actor.on is None and actor.species == "penguin":
                actor.vx = clamp((route["x"] - actor.px) * 4, -275 * actor.u, 275 * actor.u)
            if actor.on is not None and (goal["finished"] or actor.state not in ("slide", "roll", "curl", "walk")):
                floor = actor._seg_here()
                if floor is not None and route["origin"].y < floor.y < target.y - 10 * actor.u:
                    self._descend(actor, floor, target, route["x"])
                    return
                if pet is not actor and pet.ride_on is actor:
                    if floor is not None:
                        pet.ride_on = None
                        self._put_down(pet, floor, actor.px + actor.face * 28 * pet.u)
                self._finish_route()

    def _put_down(self, pet, target, x):
        margin = min(10 * pet.u, (target.x1 - target.x0) / 2)
        pet.px = clamp(x, target.x0 + margin, target.x1 - margin)
        pet.y, pet.on, pet.on_left = target.y, target.key, target.left
        pet.vx = pet.vy = 0.0
        pet.squash = 0.23
        pet._set("idle", 1)
