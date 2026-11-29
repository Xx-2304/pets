"""Tương tác với app: mở app theo lệnh, biểu tượng desktop, cửa sổ, phản ứng theo ứng dụng, giám sát hệ thống."""
from common import *  # noqa: F401,F403


class AppsMixin:
    @staticmethod
    def _shortcut_flavor(name):
        key = name.casefold()
        if any(word in key for word in ("music", "nhạc", "spotify", "audio")):
            return "boba", "#bf95fb", "note"
        if any(word in key for word in ("photo", "ảnh", "picture", "gallery")):
            return "icecream", "#ffaccc", "spark"
        if any(word in key for word in ("folder", "thư mục", "downloads", "documents", "tải xuống")):
            return "bread", "#ffd070", "puff"
        return "cookie", "#f7c998", "star"

    def request_shortcut_snack(self, name, *, group_meal=False, from_menu=False):
        if not name or self.focus_quiet or self.social or self.dragging or self.errand or self.foods:
            return False
        if (not self.isVisible() or not self.cfg["desktop_icons"] or self.hub.owner_play.busy(self)
                or not any(icon["name"] == name for icon in self.icons)):
            return False
        now = time.time()
        if getattr(self.hub, "shortcut_bites", {}).get(name, 0) > now:
            return False
        job = getattr(self, "shortcut_snack", None)
        if (self.goto or job) and not from_menu:
            return False
        if job and job["name"] == name and job["from_menu"]:
            return True
        if from_menu and self.goto:
            self.goto["finished"] = True
            self.goto = None
        if from_menu:
            self.follow_until = 0
        self.shortcut_snack = {"name": name, "phase": "visit", "until": now + 22,
                               "group_meal": group_meal, "from_menu": from_menu}
        self._wake_for()
        if from_menu:
            self._shortcut_snack_tick(now)
        return True

    def _shortcut_snack_auto(self, now):
        hungry = self.st["hunger"] <= 55
        bored = self.st["happy"] <= 35
        if (getattr(self, "shortcut_snack", None) or now < getattr(self, "shortcut_snack_next", 0)
                or not self.cfg["foodie"] or not self.cfg["desktop_icons"] or self.focus_quiet
                or not (hungry or bored) or self.on is None or self.state not in ("idle", "sit", "look")
                or self.foods or self.ball or self.seek or self.goto or self.errand or self.social
                or self.dragging or self.hub.owner_play.busy(self)):
            return
        self.shortcut_snack_next = now + 6
        for target in self._shortcut_snack_targets(now, prefer_favorites=True):
            if self.request_shortcut_snack(target.key[1]):
                self.shortcut_snack_next = now + random.uniform(70, 115)
                self._shortcut_snack_tick(now)
                return

    def _shortcut_snack_targets(self, now, *, prefer_favorites=False):
        floor = self._seg_here()
        favorites = set(self.hub.cfg.get("shortcut_snacks", ())) if prefer_favorites else set()
        unavailable = {name for name, until in getattr(self.hub, "shortcut_bites", {}).items() if until > now}
        group = self.hub.friends
        if group:
            unavailable.update(job["name"] for pet in group.active() if pet is not self
                               and (job := getattr(pet, "shortcut_snack", None)))
        nearby = self._reachable(floor)
        targets = [seg for seg in self.segs if isinstance(seg.key, tuple) and seg.key[0] == "i"
                   and seg.key[1] not in unavailable
                   and (seg.key == self.on or self.can_fly or self.sp.get("swim") or seg in nearby
                        or (floor is not None and 0 <= floor.y - seg.y <= 170 * self.u
                            and floor.x0 <= seg.left <= floor.x1))]
        return sorted(targets, key=lambda seg: (seg.key != self.on, seg.key[1] not in favorites,
                                                abs(seg.left - self.px) + abs(seg.y - self.y)))

    def _shortcut_snack_tick(self, now):
        job = getattr(self, "shortcut_snack", None)
        if job is None:
            return
        if now >= job["until"]:
            if job["phase"] == "visit":
                self.say("Mình chưa tới được shortcut. Thử để lộ biểu tượng hoặc chọn Cú hay Bạch Tuộc nhé.", 4, priority=True)
            self.shortcut_snack = None
            return
        if self.focus_quiet or self.dragging or self.social or self.hub.owner_play.busy(self):
            self.shortcut_snack = None
            return
        name = job["name"]
        if self.on != ("i", name):
            if job["phase"] in ("sniff", "bite"):
                job["phase"] = "visit"
            if self.on is not None and not (self.goto or self.errand or self.hang_on or self.ride_on) \
                    and now >= job.get("retry_at", 0):
                job["retry_at"] = now + (.24 if job["from_menu"] else 1)
                self._snack_approach(name)
            return
        if job["phase"] == "visit":
            if job["from_menu"]:
                job.update(phase="bite", pose_at=now, bite_at=now + .28)
                self.vx = 0
                self._set("peck", .4)
                return
            job.update(phase="sniff", pose_at=now, bite_at=now + .48)
            self.vx = 0
            self._set("look", .7)
            return
        if now < job["bite_at"]:
            return
        if job["phase"] == "sniff":
            job.update(phase="bite", pose_at=now, bite_at=now + .28)
            self._set("peck", .4)
            return
        self.shortcut_snack = None
        self._bite_shortcut(name, now, group_meal=job.get("group_meal", False))

    def _snack_approach(self, name):
        target = next((s for s in self.segs if s.key == ("i", name)), None)
        if target is None:
            return False
        if self.visit_desktop_meetup(name):
            return True
        floor = self._seg_here()
        x = (target.x0 + target.x1) / 2
        if floor is None or self.state not in ("idle", "walk", "run", "sit", "look", "happy", "eat"):
            return False
        approach = clamp(x, floor.x0 + 12 * self.u, floor.x1 - 12 * self.u)
        if abs(self.px - approach) > 28 * self.u:
            self.start_goto(approach, run=True, tol=16 * self.u, timeout=12)
            return True
        nearby = [s for s in self._reachable(floor)
                  if abs(x - clamp(x, s.x0, s.x1)) + abs(s.y - target.y) <
                     abs(x - self.px) + abs(self.y - target.y) - 15]
        if nearby:
            step = min(nearby, key=lambda s: abs(x - clamp(x, s.x0, s.x1)) + abs(s.y - target.y))
            self._jump_to(step, x)
            return True
        return False

    def _bite_shortcut(self, name, now, *, group_meal=False):
        icon = next((item for item in self.icons if item["name"] == name), None)
        if icon is None:
            return
        cooldowns = getattr(self.hub, "shortcut_bites", {})
        self.hub.shortcut_bites = cooldowns
        for key, expires in list(cooldowns.items()):
            if expires <= now:
                del cooldowns[key]
        if name in cooldowns:
            self.say("Món này đang mọc lại!", 1.8)
            return
        area = QtCore.QRect(icon["ix0"], icon["iy0"], icon["ix1"] - icon["ix0"], icon["iy1"] - icon["iy0"])
        x, y = area.center().x(), area.top()
        if area.isEmpty() or any(l <= x < r and t <= area.center().y() < b for _, l, t, r, b in winutil.visible_windows()):
            self.say("Shortcut đang bị cửa sổ che.", 3.0, priority=True)
            return
        cooldowns[name] = now + 10
        food, tint, _ = self._shortcut_flavor(name)
        fx = ShortcutBite(area, self.species, tint)
        self.fx.append(fx)
        effects = getattr(self.hub, "shortcut_bite_effects", {})
        self.hub.shortcut_bite_effects = effects
        effects[name] = fx
        def cleanup(*_, effects=effects, name=name, fx=fx, owner=self):      # gắn sẵn biến: tín hiệu destroyed có thể tới muộn, khi khung hàm đã bị dọn
            if effects.get(name) is fx:
                effects.pop(name, None)
            if fx in owner.fx:
                owner.fx.remove(fx)
        fx.destroyed.connect(cleanup)
        self._raise_pets_above_bite()
        fx.broken.connect(lambda: self._drop_pets_after_bite(name, fx))
        self.shortcut_recoil_at = now + ShortcutBite.BREAK_TIME
        self.shortcut_chip_color = fx.crumb_colors[len(fx.crumb_colors) // 2].name()
        scene = self.hub.desktop_weather
        weather = scene.kind
        if weather == "snow":
            for patch in scene.deposits:
                if patch.key == ("i", name) and patch.kind == "snow":
                    patch.level *= .45
            self.emit("flake", 5)
        if weather == "rain" or self.species == "octopus":
            self.emit_splash(5)
        if group_meal:
            self._share_shortcut_crumb(food, x, y, weather, everyone=True)
        self._eat_shortcut_portion(food)

    def _eat_shortcut_portion(self, food):
        self.shortcut_chew_at = time.time()
        self._eat_portion(food)

    def _raise_pets_above_bite(self):
        group = self.hub.friends
        for pet in group.active() if group else [self]:
            if pet.isVisible():
                pet.raise_()

    def _drop_pets_after_bite(self, name, effect):
        key = ("i", name)
        if not effect.isVisible():
            return
        self.shortcut_recoil_at = time.time()
        group = self.hub.friends
        for pet in group.active() if group else [self]:
            depth = effect.depth_at(pet.px)
            pet.segs = [s._replace(y=effect.image_rect.top() + (depth if pet.on == key else effect.depth_at(s.left)))
                        if s.key == key else s for s in pet.segs]
            if pet.on == key and depth > 1 and not pet.dragging:
                pet.shortcut_fall = (name, time.time() + 8)
                pet.on = None
                pet.drop_key = key if pet.species == "owl" else None
                pet.vx = 0
                pet.vy = 36 * pet.u
                pet.shortcut_chew_on_land = pet is self and pet.state == "eat"
                pet._set("fall", 99)

    def _share_shortcut_crumb(self, food, x, y, weather, *, everyone=False):
        group = self.hub.friends
        if group is None:
            return
        candidates = [pet for pet in group.active() if pet is not self and pet.isVisible() and (everyone or pet.on is not None)
                      and not (pet.social or pet.dragging or pet.focus_quiet or pet.goto or pet.errand or pet.foods
                               or self.hub.owner_play.busy(pet))
                      and (everyone or abs(pet.px - x) < 270 * pet.u and abs(pet.y - y) < 215 * pet.u)]
        if not candidates:
            return
        favorite = "owl" if weather == "wind" else "octopus" if weather == "rain" else "penguin" if self.species == "pig" else ""
        candidates.sort(key=lambda p: (p.species != favorite, abs(p.px - x) + abs(p.y - y)))
        gust = 55 if weather == "wind" else 0
        for i, guest in enumerate(candidates if everyone else candidates[:1]):
            floor = guest._seg_here() if everyone else None
            if everyone and floor is None:
                floor, _ = guest.landing_near(guest.px, guest.y + 40 * guest.u)
            if floor is not None:
                drop_x = clamp(guest.px + (36 + i * 9) * guest.face, floor.x0 + 6, floor.x1 - 6)
                at = (drop_x, floor.y - 45 * guest.u)
            else:
                at = (x + gust + (24 + i * 12) * self.face, y - 8)
            guest.drop_food(food, at=at)

    def rescue_shortcut_pet(self, name):
        hub = self.hub
        if not name or hub.focus_quiet or getattr(hub, "shortcut_rescue", None):
            return False
        pets = hub.friends.active() if hub.friends else [hub]
        now = time.time()
        victims = [p for p in pets if (getattr(p, "shortcut_fall", None) or ("", 0))[0] == name
                   and p.shortcut_fall[1] > now and p.isVisible() and not (p.dragging or p.hang_on or p.social)]
        for victim in victims:
            for helper in pets:
                if (helper is victim or helper.species not in ("owl", "octopus") or not helper.isVisible()
                        or helper.on is None or helper.social or helper.dragging or helper.goto or helper.foods
                        or helper.errand or hub.owner_play.busy(helper)):
                    continue
                if helper.can_fly:
                    target, x = victim.landing_near(victim.px, victim.y + 45 * victim.u)
                    if target is None:
                        continue
                    goal = dict(x=victim.px, y=victim.y - 35 * helper.n, key=None, tol=15,
                                until=now + 5, finished=False, done=False, speed=465)
                    helper.start_fly(goal)
                    hub.shortcut_rescue = (helper, victim, target, x, goal, False)
                    return True
                floor = helper._seg_here()
                if floor and abs(helper.px - victim.px) < 105 * helper.u and abs(helper.y - victim.y) < 90 * helper.u:
                    helper._set("wave", 1.4)
                    helper.emit_splash(6)
                    victim.px = clamp(helper.px + 32 * helper.u, floor.x0 + 4, floor.x1 - 4)
                    victim.y, victim.on, victim.on_left = floor.y, floor.key, floor.left
                    victim.vx = victim.vy = 0
                    victim.shortcut_fall = None
                    victim._set("happy", 1.6)
                    return True
        return False

    def _shortcut_rescue_tick(self):
        job = getattr(self, "shortcut_rescue", None)
        if job is None:
            return
        helper, victim, target, x, goal, carrying = job
        if helper.fly_goal is not goal or victim.dragging or not helper.isVisible() or helper.focus_quiet:
            if victim.hang_on is helper:
                victim.hang_on = None
                victim._set("fall", 99)
            self.shortcut_rescue = None
            return
        if not carrying:
            goal["x"], goal["y"] = victim.px, victim.y - 35 * helper.n
        if not goal["finished"]:
            return
        if goal["done"] and not carrying:
            victim.hang_on, victim.on = helper, None
            victim._set("hang", 99)
            goal = dict(x=x, y=target.y - 35 * helper.n, key=None, tol=13,
                        until=time.time() + 6, finished=False, done=False)
            helper.start_fly(goal)
            self.shortcut_rescue = (helper, victim, target, x, goal, True)
            return
        if victim.hang_on is helper:
            victim.hang_on = None
            victim._set("fall", 99)
            victim.vy = 0
            victim.shortcut_fall = None
        helper.land()
        self.shortcut_rescue = None

    def start_web(self, cmd):
        """Mở một trang web / kết quả tìm kiếm (bằng Chrome): pet vẫy tay một chút rồi mở."""
        if self.cfg["foodie"] and has_food_words(cmd["label"]):      # tìm đồ ăn: pet hóng hớt
            cmd = dict(cmd, say=random.choice(self.MSG["food_search"]))
        self.errand = dict(name=cmd["label"], path=cmd["url"], key=None, t0=time.time(), due=None,
                           jumped=False, done=cmd.get("done"))
        self.say(cmd["say"], 3.5, priority=True, sound="click")

    def wake_up(self):
        if self.state == "sleep":
            self.wake(random.choice(self.MSG["wake"]), sound="yawn")
        else:
            self.say("Mình đang thức mà!", 2.5, priority=True)

    def start_errand(self, query):
        self._wake_for()
        hit = appfinder.find(query, self.cfg["shortcuts"])
        if hit is None:
            self.say(random.choice(self.MSG["errand_fail"]).format(q=query[:20]), 5, priority=True, sound="alert")
            return
        hn = appfinder.norm(hit["name"])
        key = next((("i", ic["name"]) for ic in self.icons if appfinder.norm(ic["name"]) == hn), None)
        self.errand = dict(name=hit["name"], path=hit["path"], key=key, t0=time.time(), due=None, jumped=False)
        self.say(random.choice(self.MSG["errand_ok"]).format(n=hit["name"][:22]), 3, priority=True, sound="click")

    def _errand_tick(self):
        e = self.errand
        if not e:
            return
        now = time.time()
        self.last_icon_talk = now                           # đang bận việc, không nói chuyện biểu tượng
        if e["due"] is not None:
            if now >= e["due"]:
                self._finish_errand()
            return
        if self.state in ("sleep", "drag"):
            return
        if self.state not in ("idle", "walk", "run", "sit", "look", "wave", "happy", "think", "peck") \
                and now - e["t0"] <= 6:                      # đang bận điệu bộ khác: chờ một chút
            return
        if e["key"] is not None and self.on == e["key"]:     # đang đứng trên biểu tượng: mổ rồi mở
            e["due"] = now + 1.8
            self._set("peck", 1.8)
            self.icon_fx(e["key"][1])
            return
        if e["key"] is not None and not e["jumped"] and self.on is not None \
                and self.state in ("idle", "walk", "run", "sit", "look", "wave", "happy", "think"):
            cand = [c for c in self._reachable(self._seg_here()) if c.key == e["key"]]
            if cand:
                e["jumped"] = True
                self._jump_to(cand[0])
                return
            if self.sp.get("swim"):                                 # bạch tuộc: không với tới thì chui qua nước tới biểu tượng
                tg = next((q for q in self.segs if q.key == e["key"]), None)
                if tg is not None and self.dive_to((tg.x0 + tg.x1) / 2, target=tg, quiet=True) is not None:
                    e["jumped"] = True
                    return
        if e["key"] is None or e["jumped"] is False or now - e["t0"] > 6:
            if self.on is not None:                          # không tới được biểu tượng: vẫy tay rồi mở luôn
                e["due"] = now + 1.4
                self._set("wave", 1.4)
            elif now - e["t0"] > 6:
                e["due"] = now

    def _finish_errand(self):
        e, self.errand = self.errand, None
        try:
            open_target(e["path"], self.cfg["chrome_links"])
        except Exception as ex:
            self.say(f"Ối, không mở được {e['name'][:20]}: {ex}", 5, priority=True, sound="alert")
            return
        self.emit("star", 4)
        if self.on is not None:
            self._set("happy", 1.6)
        done = e.get("done") or random.choice(self.MSG["errand_done"]).format(n=e["name"])
        self.say(done, 3.5, priority=True, sound="happy")

    def icon_fx(self, name):
        """Làm biểu tượng 'rung rinh': chụp ảnh biểu tượng rồi cho bản sao rung ngay trên đó."""
        ic = next((i for i in self.icons if i["name"] == name), None)
        if ic is None:
            return
        x, y = ic["bx0"], ic["iy0"] - 4
        w, h = ic["bx1"] - ic["bx0"], (ic["iy1"] - ic["iy0"]) + 56
        scr = QtGui.QGuiApplication.screenAt(QtCore.QPoint(x + w // 2, y + h // 2)) \
            or QtGui.QGuiApplication.primaryScreen()
        pm = scr.grabWindow(0, x - scr.geometry().x(), y - scr.geometry().y(), w, h)
        if pm.isNull():
            return
        fx = IconWiggle(pm, x, y)
        self.fx.append(fx)
        QtCore.QTimer.singleShot(1600, lambda f=fx: self.fx.remove(f) if f in self.fx else None)

    def refresh_icons(self):
        previous = {icon["name"]: (icon["ix0"], icon["iy0"]) for icon in getattr(self, "icons", ())}
        if self.companion and self.cfg["desktop_icons"] == self.hub.cfg["desktop_icons"]:
            self.icons = list(self.hub.icons) if self.cfg["desktop_icons"] else []
        else:
            self.icons = winutil.desktop_icons() if self.cfg["desktop_icons"] else []
        if self is self.hub and getattr(self, "shortcut_bite_effects", None):
            self._follow_shortcut_bites()
        names = self.hub.cfg.get("desktop_meetups", [])
        for icon in self.icons:
            name = icon["name"]
            if name in names and name in previous and previous[name] != (icon["ix0"], icon["iy0"]):
                if abs(self.px - previous[name][0]) < 430 * self.u:
                    self.meetup_pending = name

    def _follow_shortcut_bites(self):
        windows = winutil.visible_windows()
        icons = {ic["name"]: ic for ic in self.icons}
        for name, effect in tuple(self.shortcut_bite_effects.items()):
            icon = icons.get(name)
            if icon is None:
                effect.hide()
                continue
            rect = QtCore.QRect(icon["ix0"], icon["iy0"], icon["ix1"] - icon["ix0"], icon["iy1"] - icon["iy0"])
            center = rect.center()
            if rect.isEmpty() or any(l <= center.x() < r and t <= center.y() < b for _, l, t, r, b in windows):
                effect.hide()
                continue
            restack = not effect.isVisible() or effect.image_rect != rect
            effect.reanchor(rect)
            if not effect.isVisible():
                effect.show()
            if restack:
                self._raise_pets_above_bite()

    def visit_desktop_meetup(self, name=None):
        if (not self.cfg["desktop_icons"] or self.on is None or self.foods or self.ball
                or self.hang_on or self.ride_on or self.hub.owner_play.busy(self)):
            return False
        names = [name] if name else self.hub.cfg.get("desktop_meetups", [])
        targets = [s for s in self.segs if isinstance(s.key, tuple) and s.key[0] == "i" and s.key[1] in names]
        if not targets:
            return False
        if not self.can_fly and not self.sp.get("swim"):
            reachable = self._reachable(self._seg_here())
            targets = [s for s in targets if s in reachable or s.key == self.on]
        if not targets:
            return False
        seg = min(targets, key=lambda s: abs(s.left - self.px) + abs(s.y - self.y))
        x = (seg.x0 + seg.x1) / 2
        self._wake_for()
        if self.on == seg.key:
            self._meetup_mark(seg)
        elif self.can_fly:
            self.start_fly(dict(x=x, key=seg.key, left=seg.left, y=None, tol=12,
                                until=time.time() + 8, finished=False, done=False))
        elif self.sp.get("swim"):
            return self.dive_to(x, target=seg, quiet=True) is not None
        else:
            self._jump_to(seg, x)
        return True

    def _meetup_mark(self, seg):
        self.meetup_mark_until = time.time() + 7
        self._set({"penguin": "peck", "pig": "sit", "owl": "wave", "octopus": "happy"}[self.species], 1.8)
        self.emit({"penguin": "flake", "pig": "puff", "owl": "leaf", "octopus": "bubble"}[self.species], 3)

    def _meetup_tick(self, now):
        if getattr(self, "shortcut_snack", None):
            return
        names = self.hub.cfg.get("desktop_meetups", [])
        if not names or self.focus_quiet or self.social or self.dragging or self.goto or self.errand or self.seek:
            self.meetup_mark_key = None
            return
        if not self.isVisible() or self.state not in ("idle", "walk", "sit", "look", "happy"):
            return
        seg = self._seg_here()
        if seg is None:
            return
        if isinstance(seg.key, tuple) and seg.key[0] == "i" and seg.key[1] in names:
            if getattr(self, "meetup_mark_key", None) != seg.key:
                self.meetup_mark_key = seg.key
                self._meetup_mark(seg)
            return
        self.meetup_mark_key = None
        pending = getattr(self, "meetup_pending", None)
        if pending in names and self.visit_desktop_meetup(pending):
            self.meetup_pending = None

    def _icon_quip(self, name):
        low = name.lower()
        n = name if len(name) <= 22 else name[:21] + "…"
        for keys, lines in ICON_QUIPS:
            if any(k in low for k in keys):
                return random.choice(lines).format(n=n)
        return random.choice(ICON_GENERIC).format(n=n)

    def _on_icon(self, name):
        """Đáp xuống một biểu tượng desktop: nói vài câu và làm điệu bộ dễ thương."""
        now = time.time()
        if getattr(self, "shortcut_snack", None):
            return
        if not self.cfg["desktop_icons"] or now - self.last_icon_talk < 9:
            return
        self.last_icon_talk = now
        nibble = self.cfg["foodie"] and self.st["hunger"] < 60 and random.random() < 0.5   # đói: định gặm biểu tượng
        self.say(random.choice(self.MSG["icon_hungry"]).format(n=name[:20]) if nibble else self._icon_quip(name), 4.5,
                 priority=True, sound="click")
        act, dur = random.choice((("peck", 2.4), ("sit", 6.0), ("happy", 1.8), ("wave", 2.4),
                                  ("dance", 3.5), ("look", 2.5)))
        if nibble:
            act, dur = "peck", 2.6
        self._set(act, dur)
        if act == "peck" and (nibble or random.random() < 0.7):
            self.icon_fx(name)
        if act == "dance":
            self.emit("note", 3)
        elif act == "happy":
            self.emit("heart", 2)

    def _on_window_land(self, hwnd):
        """Đáp xuống thanh tiêu đề một cửa sổ: thỉnh thoảng bình luận về ứng dụng đó."""
        now = time.time()
        if not self.cfg["react_windows"] or now - self.last_perch_talk < 20 or random.random() > 0.4:
            return
        self.last_perch_talk = now
        self.say(random.choice(self.MSG["perch"]).format(n=winutil.window_label(hwnd)), 4, sound="click")
        act, dur = random.choice((("peck", 2.0), ("sit", 5.0), ("look", 2.5)))
        self._set(act, dur)

    def go_icon(self):
        self._wake_for()
        if not self.icons:
            self.say("Mình chưa thấy biểu tượng nào trên desktop!", 3.5, priority=True)
            return
        cand = [c for c in self._reachable(self._seg_here())
                if isinstance(c.key, tuple) and c.key[0] == "i"] if self.on is not None else []
        if cand:
            self._jump_to(min(cand, key=lambda c: abs((c.x0 + c.x1) / 2 - self.px)))
            self.say("Để mình ghé thăm!", 2.5, priority=True, sound="click")
        elif self.sp.get("swim"):                                   # bạch tuộc: xa thì lặn tới thăm
            tg = [q for q in self.segs if isinstance(q.key, tuple) and q.key[0] == "i"]
            if tg:
                tg = min(tg, key=lambda q: abs((q.x0 + q.x1) / 2 - self.px)) if random.random() < 0.5 else random.choice(tg)
                self.say("Lặn tới thăm nè!", 2.5, priority=True, sound="click")
                self.dive_to((tg.x0 + tg.x1) / 2, target=tg, quiet=True)
            else:
                self.say("Mình chưa thấy biểu tượng nào ở đây!", 3, priority=True)
        else:
            self.say("Xa quá, để mình leo lên!", 3, priority=True)
            self.go_climb()

    def _note_windows(self, wins):
        keys = {w[0] for w in wins}
        self.win_keys = keys
        for hw in keys:
            if hw not in self.win_labels:
                self.win_labels[hw] = winutil.window_label(hw)
        if self.known_wins is None:
            self.known_wins = set(keys)
            return
        old, self.known_wins = self.known_wins, set(keys)
        new, closed = keys - old, old - keys
        if self.focus_quiet:
            for hw in closed:
                self.win_labels.pop(hw, None)
            return
        if new:
            self.bump_anger(1.5)                                    # cửa sổ mới mở ra cũng làm mình bực
        now = time.time()
        calm = self.on is not None and self.state in ("idle", "walk", "sit", "look")
        if new and self.cfg["react_windows"] and now - self.last_newwin > 25 and calm:
            self.last_newwin = now
            hw = next(iter(new))
            lines = self.MSG["newwin"] + self.MSG["newwin_n"]
            self.say(random.choice(lines).format(n=self.win_labels.get(hw, "cửa sổ")), 3.5, sound="click")
            if random.random() < 0.6:
                self.pending_jump = hw                             # nhảy sang xem cửa sổ mới
        elif closed and self.cfg["react_windows"] and now - self.last_bye > 30 and calm and random.random() < 0.6:
            label = self.win_labels.get(next(iter(closed)))
            if label:
                self.last_bye = now
                self.say(random.choice(self.MSG["bye"]).format(n=label), 3, sound="click")
                self._set("wave", 1.8)
        for hw in [h for h in self.win_labels if h not in keys]:
            del self.win_labels[hw]

    def check_foreground(self):
        fg = winutil.foreground()
        if not fg:
            return
        hwnd, title, name, rect = fg
        if not self.companion and name in winutil.BROWSERS:
            self.last_browser_window = fg
        if self.cfg["hide_fullscreen"]:
            full = winutil.is_fullscreen(hwnd, rect)
            if full and not self.auto_hidden:
                self.auto_hidden = True
                self.hide()
            elif not full and self.auto_hidden:
                self.auto_hidden = False
                if not self.hidden_by_user:
                    self.show()
        if (self.hub.owner_play.guide.controls(self) or self.focus_quiet or not self.cfg["react_apps"]
                or name in ("python.exe", "pythonw.exe") or self.state == "sleep"):
            return
        app_key = appreact.identify(title.lower(), name, winutil.window_class(hwnd))
        prev_app, self.last_app = self.last_app, app_key
        if app_key is not None:                                   # Facebook / YouTube / ChatGPT / Claude / Teams / thư mục...
            if app_key != prev_app and self.friends is not None:
                self.friends.app_react(app_key, hwnd, title)
            self.last_cat = self.categorize(title.lower(), name)
            return
        cat = self.categorize(title.lower(), name)
        if cat == "food" and not self.cfg["foodie"]:
            return
        if cat is None or cat == self.last_cat:
            return
        self.last_cat = cat
        if time.time() - self.last_react < 90:
            return
        self.last_react = time.time()
        self.say(random.choice(self.MSG[cat]), 5)
        if cat in ("video", "code") and self.on is not None:
            self._set("sit", 10)
        elif cat == "game":
            self._set("play", 3)
            self.emit("star", 3)
        elif cat == "music" and self.on is not None:
            self._set("dance", 8)
            self.emit("note", 3)
        elif cat == "meeting" and self.on is not None:
            self._set("sit", 20)
        elif cat == "food" and self.on is not None:
            self._set("beg", 8)

    @staticmethod
    def categorize(title, proc):
        games = {"valorant.exe", "valorant-win64-shipping.exe", "league of legends.exe", "leagueclient.exe",
                 "genshinimpact.exe", "csgo.exe", "cs2.exe", "dota2.exe", "robloxplayerbeta.exe", "gta5.exe",
                 "fortniteclient-win64-shipping.exe", "minecraft.exe"}
        if proc in games or "minecraft" in title:
            return "game"
        if has_food_words(title):
            return "food"
        if proc == "spotify.exe" or any(k in title for k in ("spotify", "soundcloud", "zing mp3", "nhaccuatui",
                                                             "youtube music")):
            return "music"
        if proc in ("zoom.exe", "teams.exe", "ms-teams.exe") or any(
                k in title for k in ("zoom meeting", "microsoft teams", "meet -")):
            return "meeting"
        if proc in ("cmd.exe", "powershell.exe", "pwsh.exe"):
            return "terminal"
        if proc == "notepad.exe":
            return "notepad"
        if proc in ("code.exe", "devenv.exe", "pycharm64.exe", "cursor.exe", "notepad++.exe", "idea64.exe") \
                or "visual studio" in title:
            return "code"
        if proc in ("vlc.exe", "potplayermini64.exe", "mpc-hc64.exe") or any(
                k in title for k in ("youtube", "netflix", "twitch", "bilibili", "disney+")):
            return "video"
        if any(k in title for k in ("facebook", "messenger", "tiktok", "instagram", "zalo", "reddit", "twitter")) \
                or proc in ("zalo.exe", "telegram.exe", "discord.exe"):
            return "social"
        if proc in ("winword.exe", "excel.exe", "powerpnt.exe"):
            return "office"
        if proc in ("chrome.exe", "msedge.exe", "firefox.exe", "brave.exe", "opera.exe"):
            return "browser"
        return None

    def check_system(self):
        if self.focus_quiet or not (self.ncfg["alerts"] and self.is_notifier()):
            return
        sb = self.main if self.companion else self                 # nơi giữ số đo nhiệt độ / mạng
        now = time.time()

        def alert(key, text, cooldown=300):
            if now - self.last_alert.get(key, 0) > cooldown:
                self.last_alert[key] = now
                self.say(text, 6, priority=True, sound="alert")

        cpu = psutil.cpu_percent(None)
        self.cpu_hi = self.cpu_hi + 1 if cpu > 90 else 0
        if self.cpu_hi >= 3:
            alert("cpu", f"CPU đang {int(cpu)}% — máy nóng lắm rồi!")
        ram = psutil.virtual_memory().percent
        if ram > 90:
            alert("ram", f"RAM đầy {int(ram)}%! Đóng bớt ứng dụng đi bạn.")
        if sb.temp_c and sb.temp_c > 85:
            alert("temp", f"Máy nóng {int(sb.temp_c)}°C! Bật quạt hoặc nghỉ ngơi chút nhé.")
        try:
            b = psutil.sensors_battery()
        except Exception:
            b = None
        if b is not None:
            if self.last_plugged is not None and b.power_plugged != self.last_plugged:
                self.say("Đã cắm sạc!" if b.power_plugged else "Đã rút sạc.", 4, sound="click")
            self.last_plugged = b.power_plugged
            if not b.power_plugged and b.percent <= 20:
                alert("bat", f"Pin còn {int(b.percent)}%! Cắm sạc đi bạn.", 600)
        if sb.net_ok != self.last_net_ok:
            self.last_net_ok = sb.net_ok
            if sb.net_ok:
                self.say("Có mạng lại rồi!", 4, sound="click")
            else:
                self.say("Mất mạng rồi...", 5, priority=True, sound="alert")

    def _net_thread(self):
        while True:
            try:
                socket.create_connection(("1.1.1.1", 53), timeout=2).close()
                self.net_ok = True
            except OSError:
                self.net_ok = False
            time.sleep(30)

    def _temp_thread(self):
        cmd = ["powershell", "-NoProfile", "-Command",
               "(Get-CimInstance -Namespace root/wmi -ClassName MSAcpi_ThermalZoneTemperature "
               "| Select-Object -First 1).CurrentTemperature"]
        while True:
            try:
                out = subprocess.run(cmd, capture_output=True, text=True, timeout=10,
                                     creationflags=0x08000000).stdout.strip()
                self.temp_c = float(out) / 10.0 - 273.15
            except Exception:
                self.temp_c = None
                return  # máy không cho đọc nhiệt độ -> thôi
            time.sleep(180)
