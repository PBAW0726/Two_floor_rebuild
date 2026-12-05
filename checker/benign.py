"""Refactors that change no behaviour: a good checker must accept them."""

BENIGN = [
    {"id": "R1", "file": "game/rules.py",
     "old": "def steps(seconds):\n    return round(seconds / DT)",
     "new": "def steps(seconds):\n    \"\"\"Convert seconds to whole fixed steps.\"\"\"\n    ticks = seconds / DT\n    return round(ticks)"},
    {"id": "R2", "file": "game/rules.py",
     "old": "        vx = (1 if self.right else 0) - (1 if self.left else 0)",
     "new": "        vx = int(self.right) - int(self.left)"},
    {"id": "R3", "file": "game/rules.py",
     "old": "            if p[\"x\"] < 0.0:\n                p[\"x\"] = 0.0\n            elif p[\"x\"] > self.level_w - p[\"w\"]:\n                p[\"x\"] = self.level_w - p[\"w\"]",
     "new": "            p[\"x\"] = max(0.0, min(self.level_w - p[\"w\"], p[\"x\"]))"},
    {"id": "R4", "file": "game/rules.py",
     "old": "        return sum(1 for k in self.keys if k[\"taken\"])",
     "new": "        taken = [k for k in self.keys if k[\"taken\"]]\n        return len(taken)"},
    {"id": "R5", "file": "game/rules.py",
     "old": "        radius = self.cfg[\"coin\"][\"radius\"]\n        for coin in self.coins:",
     "new": "        coin_cfg = self.cfg[\"coin\"]\n        radius = coin_cfg[\"radius\"]\n        for coin in list(self.coins):"},
    {"id": "R6", "file": "game/rules.py",
     "old": "def overlaps(a, b):\n    return (a[\"x\"] < b[\"x\"] + b[\"w\"] and a[\"x\"] + a[\"w\"] > b[\"x\"]\n            and a[\"y\"] < b[\"y\"] + b[\"h\"] and a[\"y\"] + a[\"h\"] > b[\"y\"])",
     "new": "def overlaps(a, b):\n    if a[\"x\"] >= b[\"x\"] + b[\"w\"] or a[\"x\"] + a[\"w\"] <= b[\"x\"]:\n        return False\n    if a[\"y\"] >= b[\"y\"] + b[\"h\"] or a[\"y\"] + a[\"h\"] <= b[\"y\"]:\n        return False\n    return True"},
]
