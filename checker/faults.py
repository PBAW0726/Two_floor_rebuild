"""A corpus of plausible agent edits, each one a real defect.

Every entry is applied as a single textual replacement on top of the clean
build, so the fault corpus stays small and reviewable. `hidden` marks defects
that a short replay cannot see (the bot never walks that code path); the
mechanic families are there to catch exactly those.

    python checker/faults.py <repo>        # list for review
"""

import shutil
import tempfile
from pathlib import Path

FAULTS = [
    # -- motion and physics
    {"id": "F01", "file": "game/rules.py",
     "old": 'p["vy"] = -spring["power"]',
     "new": 'p["vy"] = -spring["power"] * 0.55',
     "why": "weakened spring launch"},
    {"id": "F02", "file": "game/rules.py",
     "old": "speed = self.cfg[\"physics\"][\"move_speed\"] * (1.0 + 0.08 * self.stomp_level)",
     "new": "speed = self.cfg[\"physics\"][\"move_speed\"] * 1.0",
     "why": "combo no longer speeds the runner"},
    {"id": "F04", "file": "game/rules.py",
     "old": "                if solid.get(\"one_way\"):\n                    continue",
     "new": "                if solid.get(\"one_way\"):\n                    pass",
     "why": "one-way platforms became full walls"},
    {"id": "F05", "file": "game/rules.py",
     "old": "if p[\"vy\"] > 0 and prev_feet <= solid[\"y\"] + 1.0:",
     "new": "if p[\"vy\"] > 0 and prev_feet <= solid[\"y\"] - 4.0:",
     "why": "landing tolerance narrowed, one-way tops miss"},
    {"id": "F06", "file": "game/rules.py",
     "old": "        if self.player[\"y\"] > self.level_h + 80:",
     "new": "        if self.player[\"y\"] > self.level_h + 800:",
     "why": "falling off the world stopped costing a life"},
    {"id": "F07", "file": "game/rules.py",
     "old": "                    and spring[\"y\"] <= feet <= spring[\"y\"] + spring[\"h\"] + 12):",
     "new": "                    and spring[\"y\"] <= feet <= spring[\"y\"] + spring[\"h\"] - 4):",
     "why": "spring trigger band shrank by 16 px"},

    # -- gates and keys
    {"id": "F09", "file": "game/rules.py",
     "old": "if not door[\"open\"] and self.keys_collected >= door[\"needs\"]:",
     "new": "if not door[\"open\"] and self.keys_collected >= door[\"needs\"] + 1:",
     "why": "one key no longer opens a one-key gate"},
    {"id": "F10", "file": "game/rules.py",
     "old": "            box = {\"x\": key[\"x\"] - 22, \"y\": key[\"y\"] - 120, \"w\": 44, \"h\": 140}",
     "new": "            box = {\"x\": key[\"x\"] - 6, \"y\": key[\"y\"] - 20, \"w\": 12, \"h\": 24}",
     "why": "key pickup shrank to the icon, jumps now miss it"},
    {"id": "F11", "file": "game/rules.py",
     "old": "if not door[\"open\"] and self.keys_collected >= door[\"needs\"]:",
     "new": "if not door[\"open\"] and len(self.keys) >= 0:",
     "why": "a shut gate opens without any key"},

    # -- crumble tiles
    {"id": "F12", "file": "game/rules.py",
     "old": '                    platform["gone"] = int(platform["crumble"]["respawn"])',
     "new": '                    platform["gone"] = int(platform["crumble"]["respawn"]) * 4',
     "why": "broken slab takes four times longer to come back",
     "hidden": True},
    {"id": "F13", "file": "game/rules.py",
     "old": "            if self.riding == i:",
     "new": "            if self.riding is not None:",
     "why": "any tile crumbles while the player stands on another"},
    {"id": "F14", "file": "game/rules.py",
     "old": '                if platform["timer"] >= int(platform["crumble"]["hold"]):',
     "new": '                if platform["timer"] >= int(platform["crumble"]["hold"]) * 3:',
     "why": "slabs hold three times longer",
     "hidden": True},
    {"id": "F15", "file": "game/rules.py",
     "old": '                if platform["gone"] == 0:\n                    platform["timer"] = 0',
     "new": '                if platform["gone"] == 0:\n                    platform["timer"] = 40',
     "why": "respawned slab keeps its old timer"},

    # -- checkpoints and respawn
    {"id": "F16", "file": "game/rules.py",
     "old": '                self.respawn = {"x": cp["spawn"]["x"], "y": cp["spawn"]["y"]}',
     "new": '                self.respawn = {"x": cp["x"], "y": cp["y"]}',
     "why": "respawn lands on the flag pole, not the pad"},
    {"id": "F17", "file": "game/rules.py",
     "old": "                self.checkpoint = i\n",
     "new": "                self.checkpoint = i + 1\n",
     "why": "checkpoint index off by one",
     "hidden": True},
    {"id": "F18", "file": "game/rules.py",
     "old": "                self.respawn = {\"x\": cp[\"spawn\"][\"x\"], \"y\": cp[\"spawn\"][\"y\"]}",
     "new": "                self.respawn = {\"x\": cp[\"spawn\"][\"x\"], \"y\": 0}",
     "why": "respawn at the level ceiling"},

    # -- boss
    {"id": "F19", "file": "game/rules.py",
     "old": "        if self.over or self.boss_alive:",
     "new": "        if self.over:",
     "why": "flag reachable while the boss is alive"},
    {"id": "F20", "file": "game/rules.py",
     "old": "            if self.player[\"vy\"] > 0 and feet - e[\"y\"] <= 14:",
     "new": "            if self.player[\"vy\"] > 0 and feet - e[\"y\"] <= 0:",
     "why": "stomp tolerance removed, the boss cannot be hurt"},
    {"id": "F21", "file": "game/rules.py",
     "old": "                e[\"hp\"] -= 1",
     "new": "                e[\"hp\"] -= 1 if not e[\"boss\"] else 3",
     "why": "the boss dies from a single stomp",
     "hidden": True},
    {"id": "F22", "file": "game/rules.py",
     "old": "                    rage = 1.0 + 0.25 * (e[\"max_hp\"] - e[\"hp\"])",
     "new": "                    rage = 4.0",
     "why": "boss ignores its phase speed curve"},

    # -- scoring and combo
    {"id": "F23", "file": "game/rules.py",
     "old": '        return self.cfg["coin"]["value"] * (self.collected + self.stomp_points)',
     "new": '        return self.cfg["coin"]["value"] * (self.collected + self.stomp_points) + self.lives',
     "why": "score secretly pays for lives"},
    {"id": "F24", "file": "game/rules.py",
     "old": "                self.collected += 1",
     "new": "                self.collected += 2",
     "why": "one coin counts twice"},
    {"id": "F25", "file": "game/rules.py",
     "old": "                self.combo_best = max(self.combo_best, self.combo)",
     "new": "                self.combo_best = self.combo",
     "why": "best combo forgets earlier chains"},
    {"id": "F26", "file": "game/rules.py",
     "old": "                self.combo = (self.combo + 1\n                              if self.step_count - self.last_stomp_step\n                              <= int(self.cfg[\"combo\"][\"window\"]) else 1)",
     "new": "                self.combo = self.combo + 1",
     "why": "combo never expires"},

    # -- state, time and determinism
    {"id": "F27", "file": "game/rules.py",
     "old": "DT = 1.0 / 60.0",
     "new": "DT = 1.0 / 50.0",
     "why": "step size changed to 50 Hz"},
    {"id": "F28", "file": "game/rules.py",
     "old": "        self.time += DT",
     "new": "        self.time += DT * 1.03",
     "why": "the clock drifts 3 per cent"},
    {"id": "F29", "file": "game/rules.py",
     "old": '    def step(self):',
     "new": '    def step(self):\n        import time\n        self.wall = time.time()',
     "why": "a wall clock entered the simulation",
     "hidden": True},
    {"id": "F30", "file": "game/rules.py",
     "old": '            "combo_best": self.combo_best,',
     "new": '            "combo_best": self.combo_best,\n            "fps": 60,',
     "why": "state schema grew an undocumented field"},
    {"id": "F31", "file": "game/rules.py",
     "old": "        self.collected = 0\n        self.stomp_points = 0",
     "new": "        self.stomp_points = 0",
     "why": "reset leaves the coin count from the last run"},
    {"id": "F32", "file": "game/rules.py",
     "old": '        self.lives = cfg["player"]["lives"]\n        self.collected = 0',
     "new": '        self.collected = 0',
     "why": "a fresh Game inherits the old lives"},
    {"id": "F33", "file": "game/rules.py",
     "old": '    def _load_floor(self, index):\n        cfg = self.cfg',
     "new": '    def _load_floor(self, index):\n        cfg = self.cfg\n        self.lives = cfg["player"]["lives"]',
     "why": "every floor refills the lives"},

    # -- level data
    {"id": "F34", "file": "game/data/level.json",
     "old": '      "x": 1790,\n      "y": 640,\n      "w": 530,',
     "new": '      "x": 1790,\n      "y": 640,\n      "w": 200,',
     "why": "a pit grew to 430 px, past the jump"},
    {"id": "F35", "file": "game/data/level.json",
     "old": '     "x": 2520,\n     "y": 560,',
     "new": '     "x": 2520,\n     "y": 160,',
     "why": "the final flag floats 400 px up"},
    {"id": "F36", "file": "game/data/level.json",
     "old": '"boss": true,',
     "new": '"boss": false,',
     "why": "the boss marker was dropped from the last floor"},
    {"id": "F37", "file": "game/data/level.json",
     "old": '"x": 1390,\n      "y": 442,',
     "new": '"x": 1390,\n      "y": 402,',
     "why": "an enemy now floats 40 px above its platform"},
    {"id": "F38", "file": "game/data/level.json",
     "old": '      "x": 2440,\n      "y": 0,\n      "w": 30,\n      "h": 720,\n      "needs": 1',
     "new": '      "x": 2440,\n      "y": 0,\n      "w": 30,\n      "h": 720,\n      "needs": 2',
     "why": "a gate now wants two keys but one floor ships one"},
]


def apply_fault(repo, fault):
    """Copy the repo and apply one textual replacement; assert it hit once."""
    target = Path(repo) / fault["file"]
    text = target.read_text(encoding="utf-8")
    count = text.count(fault["old"])
    if count != 1:
        raise ValueError("%s: pattern appears %d times" % (fault["id"], count))
    target.write_text(text.replace(fault["old"], fault["new"], 1), encoding="utf-8")


def make_clean_copy(repo):
    tmp = tempfile.mkdtemp(prefix="pg_fault_")
    dest = Path(tmp) / "repo"
    shutil.copytree(repo, dest)
    return str(dest)


def build_variant(repo, fault, root):
    dest = Path(root) / fault["id"]
    shutil.copytree(repo, dest)
    apply_fault(str(dest), fault)
    return str(dest)


if __name__ == "__main__":
    import sys
    for f in FAULTS:
        print("%s %-52s %s" % (f["id"], f["why"], "hidden" if f.get("hidden") else ""))
    print("%d faults" % len(FAULTS))

# Written after the checker was frozen, to measure generalisation rather than
# to tune the rules further. These defects were never used while designing
# a family.
HELDOUT = [
    {"id": "H1", "file": "game/rules.py",
     "old": 'p["vy"] = -spring["power"]',
     "new": 'p["vy"] = -spring["power"] * 1.3',
     "why": "spring over-tuned, launches past the design height"},
    {"id": "H2", "file": "game/data/level.json",
     "old": '      "x": 2440,\n      "y": 640,\n      "w": 560',
     "new": '      "x": 2440,\n      "y": 640,\n      "w": 360',
     "why": "the last gap widened to 240 px, past the jump"},
    {"id": "H3", "file": "game/rules.py",
     "old": '                platform["gone"] -= 1',
     "new": '                platform["gone"] -= 2',
     "why": "broken slabs respawn at double speed",
     "hidden": True},
    {"id": "H4", "file": "game/data/level.json",
     "old": '      "hp": 3',
     "new": '      "hp": 4',
     "why": "the boss silently gained a phase"},
    {"id": "H5", "file": "game/rules.py",
     "old": '        return max(0.0, float(self.cfg["duration"]) - self.time)',
     "new": '        return max(0.0, float(self.cfg["duration"]) - self.time + 0.05)',
     "why": "the timer reports five hundredths more than it has"},
    {"id": "H6", "file": "game/rules.py",
     "old": '            "player": [round(p["x"], 4), round(p["y"], 4), round(p["vy"], 4),',
     "new": '            "player": [round(p["x"], 1), round(p["y"], 4), round(p["vy"], 4),',
     "why": "state rounds the x coordinate to one decimal"},
    {"id": "H7", "file": "game/data/level.json",
     "old": '      "x": 560,\n      "y": 600',
     "new": '      "x": 560,\n      "y": 900',
     "why": "a key sank below the ground, unreachable"},
    {"id": "H8", "file": "game/rules.py",
     "old": '            "combo_best": self.combo_best,',
     "new": '            "combo_best": self.combo_best,\n            "difficulty": "normal",',
     "why": "state schema gained a difficulty field"},
]

# Never looked at while writing the checks: the last honest number.
BLIND = [
    {"id": "Z1", "file": "game/rules.py",
     "old": '            box = {"x": coin["x"] - radius, "y": coin["y"] - radius,\n                   "w": radius * 2, "h": radius * 2}',
     "new": '            box = {"x": coin["x"] - 1, "y": coin["y"] - 1, "w": 2, "h": 2}',
     "why": "coin pickup shrank to two pixels"},
    {"id": "Z2", "file": "game/rules.py",
     "old": "                self._load_floor(self.floor_index + 1)",
     "new": "                self._load_floor(min(self.floor_index + 2, len(self.cfg[\"floors\"]) - 1))",
     "why": "the first flag skips straight to the last floor"},
    {"id": "Z3", "file": "game/rules.py",
     "old": '            "steps": self.step_count,',
     "new": '            "steps": self.step_count - 1,',
     "why": "the state counter is off by one"},
    {"id": "Z4", "file": "game/rules.py",
     "old": "                    if abs(self.player[\"x\"] - e[\"x\"]) < 460:",
     "new": "                    if True:",
     "why": "turrets fire across the whole floor"},
    {"id": "Z5", "file": "game/data/level.json",
     "old": '  "jump_speed": 760.0',
     "new": '  "jump_speed": 650.0',
     "why": "the jump was quietly shortened by 110 px/s"},
]
