"""Build data/level.json for Nine Floors v7 (standard library only).

The level is data, not code: this script only writes the three floor
dictionaries so the numbers stay readable and can be regenerated.
"""

import json
from pathlib import Path

OUT = Path(__file__).resolve().parent.parent / "data" / "level.json"

CONFIG = {
    "window": {"width": 480, "height": 720},
    "duration": 150.0,
    "physics": {"gravity": 1800.0, "jump_speed": 760.0, "move_speed": 220.0,
                "max_fall": 900.0, "min_jump_speed": 760.0, "stomp_bounce": 420.0},
    "player": {"w": 28, "h": 36, "lives": 3, "invuln": 1.0},
    "coin": {"value": 10, "radius": 9},
    "combo": {"window": 55, "max": 5},
}


def ground(x, w):
    return {"x": x, "y": 640, "w": w, "h": 80}


def plat(x, y, w=140, h=18):
    return {"x": x, "y": y, "w": w, "h": h, "one_way": True}


def crumble(x, y, w, hold=45, respawn=150):
    return {"x": x, "y": y, "w": w, "h": 18, "one_way": True,
            "crumble": {"hold": hold, "respawn": respawn}}


def walker(x, y, left, right, speed=70, w=32, h=28):
    return {"x": x, "y": y, "w": w, "h": h, "left": left, "right": right,
            "speed": speed}


def turret(x, y, left, right, speed=55, interval=2.2, laser=420):
    e = walker(x, y, left, right, speed)
    e["laser_interval"] = interval
    e["laser_speed"] = laser
    return e


def boss(x, y, left, right):
    return {"x": x, "y": y, "w": 64, "h": 56, "left": left, "right": right,
            "speed": 95, "hp": 3, "boss": True,
            "laser_interval": 3.2, "laser_speed": 330}


FLOOR_1 = {
    "level": {"width": 3200, "height": 720, "spawn": {"x": 80, "y": 560},
              "name": "ROOFTOPS"},
    "world": {
        "platforms": [
            ground(0, 820), ground(940, 760), ground(1810, 630), ground(2560, 640),
            plat(300, 560, 130), plat(520, 470, 120), plat(720, 380, 120),
            plat(1080, 540, 150), plat(1300, 460, 140), plat(1520, 560, 150),
            crumble(1560, 520, 140, 40, 160),
            plat(1950, 460, 140), plat(2160, 380, 120), plat(2250, 500, 130),
            plat(2700, 540, 160), plat(2900, 450, 140),
        ],
        "springs": [
            {"x": 2480, "y": 700, "w": 70, "h": 20, "power": 860},
        ],
        "keys": [{"x": 560, "y": 600}, {"x": 2300, "y": 600}],
        "doors": [{"x": 2440, "y": 0, "w": 30, "h": 720, "needs": 1}],
        "checkpoints": [{"x": 1200, "y": 580, "w": 26, "h": 60,
                         "spawn": {"x": 1200, "y": 600}}],
        "coins": [
            {"x": 330, "y": 520}, {"x": 550, "y": 430}, {"x": 750, "y": 340},
            {"x": 1110, "y": 500}, {"x": 1330, "y": 420}, {"x": 1560, "y": 520},
            {"x": 1810, "y": 500}, {"x": 1990, "y": 420}, {"x": 2190, "y": 340},
            {"x": 2390, "y": 480}, {"x": 2730, "y": 500}, {"x": 2940, "y": 410},
            {"x": 640, "y": 600}, {"x": 1460, "y": 600},
        ],
        "enemies": [
            walker(430, 612, 380, 600, 70),
            turret(1310, 432, 1305, 1430, 45, 2.8, 380),
            walker(1960, 432, 1955, 2085, 55),
            walker(2700, 612, 2640, 2860, 80),
        ],
        "goal": {"x": 3140, "y": 560, "w": 60, "h": 80},
    },
}

FLOOR_2 = {
    "level": {"width": 3000, "height": 720, "spawn": {"x": 80, "y": 560},
              "name": "THE WORKS"},
    "world": {
        "platforms": [
            ground(0, 780), ground(900, 780), ground(1790, 530),
            ground(2440, 560),
            plat(320, 540, 120), plat(1060, 420, 120),
            {"x": 1300, "y": 470, "w": 110, "h": 18, "axis": "y",
             "range": 50, "speed": 100, "one_way": True},
            crumble(1200, 540, 120, 40, 140),
            crumble(1980, 540, 120, 40, 140),
            plat(2100, 420, 120), plat(2560, 420, 120),
        ],
        "springs": [{"x": 2820, "y": 620, "w": 70, "h": 20, "power": 780}],
        "keys": [{"x": 980, "y": 600}, {"x": 2510, "y": 600}],
        "doors": [{"x": 2700, "y": 0, "w": 30, "h": 720, "needs": 1}],
        "checkpoints": [{"x": 1000, "y": 580, "w": 26, "h": 60,
                         "spawn": {"x": 1000, "y": 600}},
                        {"x": 1800, "y": 580, "w": 26, "h": 60,
                         "spawn": {"x": 1800, "y": 600}}],
        "coins": [
            {"x": 260, "y": 560}, {"x": 520, "y": 480}, {"x": 830, "y": 540},
            {"x": 1090, "y": 460}, {"x": 1370, "y": 520}, {"x": 1800, "y": 520},
            {"x": 1970, "y": 520}, {"x": 2100, "y": 440}, {"x": 2200, "y": 540},
            {"x": 2450, "y": 480}, {"x": 2650, "y": 480}, {"x": 2740, "y": 380},
            {"x": 2870, "y": 560}, {"x": 2925, "y": 400},
        ],
        "enemies": [
            walker(300, 612, 240, 560, 55),
            turret(1080, 392, 1075, 1180, 45, 3.0, 380),
            walker(1880, 612, 1840, 2080, 50),
            walker(2900, 612, 2860, 2980, 60),
        ],
        "goal": {"x": 2900, "y": 560, "w": 80, "h": 80},
    },
}

FLOOR_3 = {
    "level": {"width": 2600, "height": 720, "spawn": {"x": 80, "y": 560},
              "name": "SKYLINE"},
    "world": {
        "platforms": [
            ground(0, 900), ground(1010, 590), ground(1710, 890),
            plat(360, 520, 140), plat(620, 430, 120),
            plat(1150, 550, 140), plat(1380, 470, 140), plat(1560, 540, 120),
            crumble(1440, 620, 140, 35, 130),
            plat(1850, 500, 140), plat(2050, 430, 120),
        ],
        "springs": [{"x": 210, "y": 620, "w": 70, "h": 20, "power": 820}],
        "keys": [],
        "doors": [],
        "checkpoints": [{"x": 1350, "y": 580, "w": 26, "h": 60,
                         "spawn": {"x": 1350, "y": 600}}],
        "coins": [
            {"x": 390, "y": 480}, {"x": 650, "y": 390}, {"x": 760, "y": 520},
            {"x": 1180, "y": 510}, {"x": 1410, "y": 430}, {"x": 1600, "y": 500},
            {"x": 1690, "y": 640}, {"x": 1880, "y": 460}, {"x": 2080, "y": 390},
            {"x": 2200, "y": 560}, {"x": 2360, "y": 480}, {"x": 2460, "y": 400},
        ],
        "enemies": [
            walker(420, 612, 360, 700, 65),
            turret(1390, 442, 1385, 1500, 40, 3.2, 360),
            boss(2250, 584, 1900, 2300),
        ],
        "goal": {"x": 2520, "y": 560, "w": 70, "h": 80},
    },
}


def main():
    cfg = dict(CONFIG)
    cfg["floors"] = [FLOOR_1, FLOOR_2, FLOOR_3]
    # v6 compatibility: keep "level"/"world" pointing at floor 1 and the
    # second floor under "level2"/"world2", so older tools still load.
    cfg["level"] = FLOOR_1["level"]
    cfg["world"] = FLOOR_1["world"]
    cfg["level2"] = FLOOR_2["level"]
    cfg["world2"] = FLOOR_2["world"]
    cfg["random_seed"] = 7
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(cfg, indent=1), encoding="utf-8")
    print("wrote", OUT, len(OUT.read_text(encoding="utf-8")), "bytes")


if __name__ == "__main__":
    main()
