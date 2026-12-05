"""Nine Floors v7 - the whole game state, one floor at a time.

Everything that decides the game lives here: no pygame, no drawing, no sound.
Three floors are data (data/level.json); this file only knows how to run them.
The step is fixed at 1/60 s, so a run is a pure function of the input script.
"""

import json
import math
from pathlib import Path

DT = 1.0 / 60.0
DATA_PATH = Path(__file__).resolve().parent / "data" / "level.json"


def load_data(path=DATA_PATH):
    with open(path, encoding="utf-8") as f:
        cfg = json.load(f)
    if "floors" not in cfg:
        cfg["floors"] = [
            {"level": cfg["level"], "world": cfg["world"]},
            {"level": cfg["level2"], "world": cfg["world2"]},
        ]
    return cfg


def steps(seconds):
    return round(seconds / DT)


def overlaps(a, b):
    return (a["x"] < b["x"] + b["w"] and a["x"] + a["w"] > b["x"]
            and a["y"] < b["y"] + b["h"] and a["y"] + a["h"] > b["y"])


class Game:
    """Three floors, three lives, checkpoints, keys, crumble tiles, a boss."""

    def __init__(self, cfg=None):
        self.cfg = cfg if cfg is not None else load_data()
        self.reset()

    # ---- setting up ----
    def reset(self):
        cfg = self.cfg
        self.time = 0.0
        self.step_count = 0
        self.lives = cfg["player"]["lives"]
        self.collected = 0
        self.stomp_points = 0
        self.combo = 0
        self.combo_best = 0
        self.last_stomp_step = -10 ** 6
        self.over = False
        self.won = False
        self.left = False
        self.right = False
        self.jump_held = False
        self.jumping = False
        self._jump = False
        self.jump_buffer = 0
        self.invuln = 0
        self.fx = []
        self.checkpoint = -1
        self.respawn = None
        self._load_floor(0)

    def _load_floor(self, index):
        cfg = self.cfg
        self.floor_index = index
        data = cfg["floors"][index]
        self.level = data["level"]
        self.world = data["world"]
        self.level_w = self.level["width"]
        self.level_h = self.level["height"]
        spawn = self.level["spawn"]
        self.player = {
            "x": float(spawn["x"]),
            "y": float(spawn["y"]),
            "w": cfg["player"]["w"],
            "h": cfg["player"]["h"],
            "vy": 0.0,
            "on_ground": False,
        }
        self.platforms = []
        for p in self.world["platforms"]:
            q = dict(p)
            q["bx"] = float(p["x"])
            q["by"] = float(p["y"])
            q["x"] = float(p["x"])
            q["y"] = float(p["y"])
            q["dx"] = 0.0
            q["dy"] = 0.0
            crumble = p.get("crumble")
            q["crumble"] = dict(crumble) if crumble else None
            q["timer"] = 0
            q["gone"] = 0
            self.platforms.append(q)
        self.doors = [{"x": float(d["x"]), "y": float(d["y"]),
                       "w": float(d["w"]), "h": float(d["h"]),
                       "needs": int(d.get("needs", 1)), "open": False}
                      for d in self.world.get("doors", [])]
        self.keys = [{"x": float(k["x"]), "y": float(k["y"]), "taken": False}
                     for k in self.world.get("keys", [])]
        self.checkpoints = [{"x": float(c["x"]), "y": float(c["y"]),
                             "w": float(c["w"]), "h": float(c["h"]),
                             "spawn": {"x": float(c["spawn"]["x"]),
                                       "y": float(c["spawn"]["y"])}}
                            for c in self.world.get("checkpoints", [])]
        self.springs = [{"x": float(s["x"]), "y": float(s["y"]),
                         "w": float(s["w"]), "h": float(s["h"]),
                         "power": float(s["power"])}
                        for s in self.world.get("springs", [])]
        self.riding = None
        self.lasers = []
        self.coins = [{"x": float(c["x"]), "y": float(c["y"]), "taken": False}
                      for c in self.world["coins"]]
        self.enemies = [{"x": float(e["x"]), "y": float(e["y"]),
                         "w": float(e["w"]), "h": float(e["h"]),
                         "left": float(e["left"]), "right": float(e["right"]),
                         "speed": float(e["speed"]), "dir": 1.0,
                         "hp": int(e.get("hp", 1)), "max_hp": int(e.get("hp", 1)),
                         "boss": bool(e.get("boss", False)),
                         "laser_interval": e.get("laser_interval"),
                         "laser_wait": steps(e.get("laser_interval", 0))
                         if e.get("laser_interval") else None,
                         "laser_speed": float(e.get("laser_speed", 420))}
                        for e in self.world["enemies"]]
        self.checkpoint = -1
        self.respawn = {"x": float(spawn["x"]), "y": float(spawn["y"])}
        self.invuln = steps(cfg["player"]["invuln"])

    # ---- read-only helpers ----
    @property
    def score(self):
        return self.cfg["coin"]["value"] * (self.collected + self.stomp_points)

    @property
    def time_left(self):
        return max(0.0, float(self.cfg["duration"]) - self.time)

    @property
    def keys_collected(self):
        return sum(1 for k in self.keys if k["taken"])

    @property
    def doors_open(self):
        return sum(1 for d in self.doors if d["open"])

    @property
    def boss_alive(self):
        return any(e["boss"] and e["hp"] > 0 for e in self.enemies)

    def solids(self):
        """Platforms and locked doors that block movement right now."""
        out = []
        for p in self.platforms:
            if p["gone"] > 0:
                continue
            out.append(p)
        for d in self.doors:
            if not d["open"]:
                out.append(d)
        return out

    # ---- what the player does ----
    def set_input(self, left=False, right=False):
        self.left = bool(left)
        self.right = bool(right)

    def jump(self):
        self._jump = True
        self.jump_buffer = 8

    def set_jump_held(self, held):
        held = bool(held)
        if held and not self.jump_held:
            self.jump()
        self.jump_held = held

    # ---- the fixed step ----
    def step(self):
        if self.over:
            return
        self.step_count += 1
        self.time += DT
        self.impact = 0.0
        self._move_platforms()
        self._carry()
        self._move_x()
        self._move_y()
        self._resolve_doors()
        self._update_crumbles()
        self._springs()
        self._move_enemies()
        self._move_lasers()
        self._take_coins()
        self._take_keys()
        self._open_doors()
        self._check_checkpoints()
        self._touch_enemies()
        self._check_goal()
        self._check_fall_and_time()
        if self.invuln > 0:
            self.invuln -= 1

    def _move_platforms(self):
        for p in self.platforms:
            axis = p.get("axis")
            if not axis:
                p["dx"] = p["dy"] = 0.0
                continue
            old_x, old_y = p["x"], p["y"]
            angle = self.time * (p["speed"] / max(1.0, p["range"]))
            offset = p["range"] * math.sin(angle)
            if axis == "x":
                p["x"] = p["bx"] + offset
            else:
                p["y"] = p["by"] + offset
            p["dx"] = p["x"] - old_x
            p["dy"] = p["y"] - old_y

    def _carry(self):
        if self.riding is None:
            return
        platform = self.platforms[self.riding]
        self.player["x"] += platform["dx"]
        self.player["y"] += platform["dy"]

    def _move_x(self):
        p = self.player
        speed = self.cfg["physics"]["move_speed"] * (1.0 + 0.08 * self.stomp_level)
        vx = (1 if self.right else 0) - (1 if self.left else 0)
        if vx:
            vx *= speed
            p["x"] += vx * DT
            if p["x"] < 0.0:
                p["x"] = 0.0
            elif p["x"] > self.level_w - p["w"]:
                p["x"] = self.level_w - p["w"]
            for solid in self.solids():
                if solid.get("one_way"):
                    continue
                if not overlaps(p, solid):
                    continue
                if vx > 0:
                    p["x"] = solid["x"] - p["w"]
                else:
                    p["x"] = solid["x"] + solid["w"]

    def _move_y(self):
        p = self.player
        physics = self.cfg["physics"]
        if p["on_ground"] and (self._jump or self.jump_buffer > 0):
            p["vy"] = -physics["jump_speed"] * (1.0 + 0.06 * self.stomp_level)
            p["on_ground"] = False
            self.jumping = True
            self.jump_buffer = 0
        self._jump = False
        if self.jump_buffer > 0:
            self.jump_buffer -= 1
        if self.jumping and not self.jump_held and p["vy"] < -physics["min_jump_speed"]:
            p["vy"] = -physics["min_jump_speed"]
        p["vy"] = min(p["vy"] + physics["gravity"] * DT, physics["max_fall"])
        prev_feet = p["y"] + p["h"] - p["vy"] * DT
        p["y"] += p["vy"] * DT
        was_ground = p["on_ground"]
        p["on_ground"] = False
        for solid in self.solids():
            if not overlaps(p, solid):
                continue
            if solid.get("one_way"):
                if p["vy"] > 0 and prev_feet <= solid["y"] + 1.0:
                    p["y"] = solid["y"] - p["h"]
                    p["vy"] = 0.0
                    p["on_ground"] = True
                continue
            if p["vy"] > 0:
                p["y"] = solid["y"] - p["h"]
                self.impact = p["vy"]
                p["vy"] = 0.0
                p["on_ground"] = True
            elif p["vy"] < 0:
                p["y"] = solid["y"] + solid["h"]
                p["vy"] = 0.0
        if p["on_ground"]:
            self.jumping = False
            if not was_ground:
                self.combo = 0
        self._find_riding()

    def _resolve_doors(self):
        p = self.player
        for door in self.doors:
            if door["open"] or not overlaps(p, door):
                continue
            left_gap = p["x"] + p["w"] - door["x"]
            right_gap = door["x"] + door["w"] - p["x"]
            if min(left_gap, right_gap) == left_gap:
                p["x"] = door["x"] - p["w"]
            else:
                p["x"] = door["x"] + door["w"]
            p["x"] = max(0.0, min(self.level_w - p["w"], p["x"]))

    def _find_riding(self):
        self.riding = None
        p = self.player
        if not p["on_ground"]:
            return
        for i, platform in enumerate(self.platforms):
            if platform["gone"] > 0:
                continue
            if (abs(p["y"] + p["h"] - platform["y"]) <= 0.6
                    and p["x"] + p["w"] > platform["x"]
                    and p["x"] < platform["x"] + platform["w"]):
                self.riding = i
                return

    def _update_crumbles(self):
        for i, platform in enumerate(self.platforms):
            if not platform["crumble"]:
                continue
            if platform["gone"] > 0:
                platform["gone"] -= 1
                if platform["gone"] == 0:
                    platform["timer"] = 0
                continue
            if self.riding == i:
                platform["timer"] += 1
                if platform["timer"] >= int(platform["crumble"]["hold"]):
                    platform["gone"] = int(platform["crumble"]["respawn"])
                    platform["timer"] = 0
                    self.fx.append({"kind": "crumble", "x": platform["x"],
                                    "y": platform["y"]})

    def _springs(self):
        p = self.player
        if p["vy"] <= 0:
            return
        feet = p["y"] + p["h"]
        for spring in self.springs:
            if (p["x"] + p["w"] > spring["x"] and p["x"] < spring["x"] + spring["w"]
                    and spring["y"] <= feet <= spring["y"] + spring["h"] + 12):
                p["vy"] = -spring["power"]
                p["on_ground"] = False
                self.jumping = False
                self.fx.append({"kind": "spring", "x": spring["x"],
                                "y": spring["y"]})

    @property
    def stomp_level(self):
        return min(2, self.combo_best // 2)

    def _move_enemies(self):
        for e in self.enemies:
            if e["laser_wait"] is not None:
                e["laser_wait"] -= 1
                if e["laser_wait"] <= 0:
                    phase = e["max_hp"] - e["hp"]
                    gap = steps(e["laser_interval"]) - 12 * phase
                    e["laser_wait"] = max(steps(0.5), gap)
                    if abs(self.player["x"] - e["x"]) < 460:
                        self.lasers.append({"x": e["x"] + e["w"] / 2,
                                            "y": e["y"] + 8, "w": 26, "h": 10,
                                            "dir": 1.0 if self.player["x"] > e["x"] else -1.0,
                                            "speed": e["laser_speed"]})
            if e["boss"]:
                dx = self.player["x"] - e["x"]
                if abs(dx) < 420:
                    e["dir"] = 1.0 if dx > 0 else -1.0
                    rage = 1.0 + 0.25 * (e["max_hp"] - e["hp"])
                    speed = e["speed"] * rage
                else:
                    speed = 70.0
                e["x"] += e["dir"] * speed * DT
                if e["x"] <= e["left"]:
                    e["x"] = e["left"]
                    e["dir"] = 1.0
                elif e["x"] + e["w"] >= e["right"]:
                    e["x"] = e["right"] - e["w"]
                    e["dir"] = -1.0
                continue
            e["x"] += e["dir"] * e["speed"] * DT
            if e["x"] <= e["left"]:
                e["x"] = e["left"]
                e["dir"] = 1.0
            elif e["x"] + e["w"] >= e["right"]:
                e["x"] = e["right"] - e["w"]
                e["dir"] = -1.0

    def _move_lasers(self):
        p = self.player
        keep = []
        for laser in self.lasers:
            laser["x"] += laser["dir"] * laser["speed"] * DT
            if laser["x"] < -80 or laser["x"] > self.level_w + 80:
                continue
            if self.invuln == 0 and overlaps(p, laser):
                self._lose_life("laser")
                return
            keep.append(laser)
        self.lasers = keep

    def _take_coins(self):
        radius = self.cfg["coin"]["radius"]
        for coin in self.coins:
            if coin["taken"]:
                continue
            box = {"x": coin["x"] - radius, "y": coin["y"] - radius,
                   "w": radius * 2, "h": radius * 2}
            if overlaps(self.player, box):
                coin["taken"] = True
                self.collected += 1
                self.fx.append({"kind": "coin", "x": coin["x"], "y": coin["y"]})

    def _take_keys(self):
        for key in self.keys:
            if key["taken"]:
                continue
            box = {"x": key["x"] - 22, "y": key["y"] - 120, "w": 44, "h": 140}
            if overlaps(self.player, box):
                key["taken"] = True
                self.fx.append({"kind": "key", "x": key["x"], "y": key["y"]})

    def _open_doors(self):
        for door in self.doors:
            if not door["open"] and self.keys_collected >= door["needs"]:
                door["open"] = True
                self.fx.append({"kind": "door", "x": door["x"], "y": door["y"]})

    def _check_checkpoints(self):
        for i, cp in enumerate(self.checkpoints):
            if i <= self.checkpoint:
                continue
            if overlaps(self.player, cp):
                self.checkpoint = i
                self.respawn = {"x": cp["spawn"]["x"], "y": cp["spawn"]["y"]}
                self.fx.append({"kind": "checkpoint", "x": cp["x"], "y": cp["y"]})

    def _touch_enemies(self):
        if self.over:
            return
        for e in list(self.enemies):
            if not overlaps(self.player, e):
                continue
            feet = self.player["y"] + self.player["h"]
            if self.player["vy"] > 0 and feet - e["y"] <= 14:
                e["hp"] -= 1
                self.player["vy"] = -self.cfg["physics"]["stomp_bounce"]
                self.jumping = False
                self.combo = (self.combo + 1
                              if self.step_count - self.last_stomp_step
                              <= int(self.cfg["combo"]["window"]) else 1)
                self.last_stomp_step = self.step_count
                self.combo_best = max(self.combo_best, self.combo)
                if e["hp"] <= 0:
                    self.enemies.remove(e)
                    self.stomp_points += min(self.combo,
                                             int(self.cfg["combo"]["max"]))
                    self.fx.append({"kind": "stomp", "x": e["x"], "y": e["y"],
                                    "boss": e["boss"], "combo": self.combo})
                else:
                    self.fx.append({"kind": "boss_hit", "x": e["x"], "y": e["y"],
                                    "phase": e["max_hp"] - e["hp"]})
                return
            if self.invuln > 0:
                continue
            self._lose_life("enemy")
            return

    def _check_goal(self):
        if self.over or self.boss_alive:
            return
        if overlaps(self.player, self.world["goal"]):
            if self.floor_index < len(self.cfg["floors"]) - 1:
                self._load_floor(self.floor_index + 1)
                self.fx.append({"kind": "floor", "index": self.floor_index})
            else:
                self.over = True
                self.won = True
                self.fx.append({"kind": "end", "won": True})

    def _check_fall_and_time(self):
        if self.over:
            return
        if self.player["y"] > self.level_h + 80:
            self._lose_life("fall")
        elif self.time >= float(self.cfg["duration"]) - 1e-9:
            self.over = True
            self.won = False
            self.fx.append({"kind": "end", "won": False})

    def _lose_life(self, why):
        self.lives -= 1
        self.combo = 0
        self.fx.append({"kind": "hurt", "why": why, "lives": self.lives})
        if self.lives <= 0:
            self.lives = 0
            self.over = True
            self.won = False
            self.fx.append({"kind": "end", "won": False})
            return
        self.player["x"] = float(self.respawn["x"])
        self.player["y"] = float(self.respawn["y"])
        self.player["vy"] = 0.0
        self.player["on_ground"] = False
        self.invuln = steps(self.cfg["player"]["invuln"])
        self.riding = None
        self.lasers = []
        for platform in self.platforms:
            platform["timer"] = 0
            platform["gone"] = 0
        for enemy, start in zip(self.enemies, self.world["enemies"]):
            enemy["x"] = float(start["x"])
            enemy["y"] = float(start["y"])
            enemy["dir"] = 1.0
            enemy["hp"] = int(start.get("hp", 1))
            if enemy["laser_interval"]:
                enemy["laser_wait"] = steps(enemy["laser_interval"])

    # ---- one dictionary, used by the replay digest ----
    def state(self):
        p = self.player
        return {
            "time": round(self.time, 6),
            "steps": self.step_count,
            "floor": self.floor_index,
            "player": [round(p["x"], 4), round(p["y"], 4), round(p["vy"], 4),
                       p["on_ground"], self.lives, self.invuln],
            "coins": [int(c["taken"]) for c in self.coins],
            "collected": self.collected,
            "keys": [int(k["taken"]) for k in self.keys],
            "score": self.score,
            "stomp_points": self.stomp_points,
            "combo": self.combo,
            "combo_best": self.combo_best,
            "checkpoint": self.checkpoint,
            "enemies": [[round(e["x"], 4), round(e["y"], 4), e["dir"], e["hp"],
                         e["max_hp"]] for e in self.enemies],
            "doors": [int(d["open"]) for d in self.doors],
            "platforms": [[round(p["x"], 3), round(p["y"], 3), p["timer"], p["gone"]]
                          for p in self.platforms],
            "lasers": [[round(l["x"], 3), l["y"]] for l in self.lasers],
            "over": self.over,
            "won": self.won,
        }