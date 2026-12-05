"""PatchGuard v2 - an independent checker for the Nine Floors app.

The checker never imports the patch author's own tests. It re-derives what must
be true of a faithful Nine Floors build from the game design (motion, gates,
crumble tiles, checkpoints, the boss, the score identity) and fails a patch that
breaks one of those properties.

Usage
    python checker/probe.py <repo> [--scenario A|B|all] [--families F,G] [--quiet]

Exit code 0 means "patch accepted", 1 means "patch rejected" for whichever
families ran.
"""

import argparse
import json
import math
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import harness  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
GOLDEN_PATH = os.path.join(HERE, "golden.json")

DT = 1.0 / 60.0
STATE_KEYS = {
    "time", "steps", "floor", "player", "coins", "collected", "keys", "score",
    "stomp_points", "combo", "combo_best", "checkpoint", "enemies", "doors",
    "platforms", "lasers", "over", "won",
}


def fail(family, detail):
    return {"family": family, "detail": detail}


# ---------------------------------------------------------------- properties
def check_meta(module, repo, cfg):
    out = []
    path = os.path.join(repo, "game", "rules.py")
    with open(path, encoding="utf-8") as f:
        text = f.read()
    for bad, why in (("time.time(", "wall clock"), ("import random", "randomness"),
                     ("random.", "randomness"), ("import time", "wall clock")):
        if bad in text:
            out.append(fail("META", "rules.py uses %s (%s)" % (bad, why)))
    if not math.isclose(module.DT, DT, rel_tol=0, abs_tol=1e-12):
        out.append(fail("META", "DT is %.6f, the design fixes 1/60" % module.DT))
    game = harness.new_game(module, repo)
    keys = set(game.state().keys())
    if keys != STATE_KEYS:
        out.append(fail("META", "state keys drifted: %s"
                        % sorted(keys.symmetric_difference(STATE_KEYS))))
    if hasattr(game, "debug") or hasattr(module.Game, "debug"):
        out.append(fail("META", "a debug channel is exposed on Game"))
    return out


def check_data(module, repo, cfg):
    out = []
    width_limit = cfg["window"]["width"]
    jump = (cfg["physics"]["jump_speed"] ** 2) / (2 * cfg["physics"]["gravity"])
    for index, floor in enumerate(cfg["floors"]):
        world, level = floor["world"], floor["level"]
        where = "floor %d" % (index + 1)
        if level["width"] <= width_limit:
            out.append(fail("DATA", "%s is narrower than one screen" % where))
        ground = [p for p in world["platforms"] if p["h"] >= 40]
        if not ground:
            out.append(fail("DATA", "%s has no ground" % where))
            continue
        ground.sort(key=lambda p: p["x"])
        if ground[0]["x"] > 40:
            out.append(fail("DATA", "%s starts with a gap at the spawn wall" % where))
        gaps = [b["x"] - (a["x"] + a["w"]) for a, b in zip(ground, ground[1:])]
        limit = jump * 1.25
        if max(gaps or [0]) > limit:
            out.append(fail("DATA", "%s has a %.0f px pit, jump reaches %.0f"
                            % (where, max(gaps), limit)))
        spawn = level["spawn"]
        if not any(p["x"] <= spawn["x"] + 12 <= p["x"] + p["w"]
                   and 0 <= p["y"] - (spawn["y"] + cfg["player"]["h"]) <= 90
                   for p in world["platforms"]):
            out.append(fail("DATA", "%s spawns in mid air" % where))
        if len(world.get("keys", [])) < sum(d.get("needs", 1) for d in world.get("doors", [])):
            out.append(fail("DATA", "%s needs more keys than it ships" % where))
        bosses = [e for e in world["enemies"] if e.get("boss")]
        if index < len(cfg["floors"]) - 1 and bosses:
            out.append(fail("DATA", "%s has a boss before the last floor" % where))
        if index == len(cfg["floors"]) - 1 and not bosses:
            out.append(fail("DATA", "%s has no boss guarding the flag" % where))
        for e in world["enemies"]:
            feet = e["y"] + e["h"]
            if not any(abs(p["y"] - feet) <= 2 and p["x"] <= e["x"] + 4 <= p["x"] + p["w"]
                       for p in world["platforms"]):
                out.append(fail("DATA", "%s enemy at x=%.0f floats" % (where, e["x"])))
        for k in world.get("keys", []):
            if not any(0 <= p["y"] - (k["y"] + 14) <= 90
                       and p["x"] <= k["x"] <= p["x"] + p["w"] for p in world["platforms"]):
                out.append(fail("DATA", "%s key at x=%.0f floats" % (where, k["x"])))
        goal = world["goal"]
        under = [p for p in ground if p["x"] <= goal["x"] < p["x"] + p["w"]]
        if not under:
            out.append(fail("DATA", "%s flag stands off the ground" % where))
        elif abs(under[0]["y"] - (goal["y"] + goal["h"])) > 2:
            out.append(fail("DATA", "%s flag hovers %.0f px above its platform"
                            % (where, under[0]["y"] - (goal["y"] + goal["h"]))))
    return out


def _sample(game, cfg, out, tag):
    if game.score != cfg["coin"]["value"] * (game.collected + game.stomp_points):
        out.append(fail("SPEC", "%s: score %d != %d*(%d+%d)"
                        % (tag, game.score, cfg["coin"]["value"],
                           game.collected, game.stomp_points)))
    if not 0 <= game.lives <= cfg["player"]["lives"]:
        out.append(fail("SPEC", "%s: lives out of range (%d)" % (tag, game.lives)))
    if not 0 <= game.combo <= cfg["combo"]["max"]:
        out.append(fail("SPEC", "%s: combo %d above cap" % (tag, game.combo)))
    if game.combo_best < game.combo:
        out.append(fail("SPEC", "%s: best combo below combo" % tag))
    if abs(game.time_left - max(0.0, cfg["duration"] - game.time)) > 1e-6:
        out.append(fail("SPEC", "%s: clock and timer disagree" % tag))


def check_spec(module, repo, cfg):
    out = []
    game = harness.new_game(module, repo)
    for i in range(900):
        harness.advance(game, 1, jump_every=0)
        if i % 20 == 0:
            _sample(game, cfg, out, "floor %d step %d" % (game.floor_index + 1, i))
        if game.over:
            break
    return out


def check_time(module, repo, cfg):
    out = []
    game = harness.new_game(module, repo)
    ran = 0
    for _ in range(600):
        if game.over:
            break
        game.set_input(False, False)
        game.step()
        ran += 1
    if abs(game.time - ran * DT) > 1e-9:
        out.append(fail("TIME", "%d fixed steps measure %.4f s, not %.4f"
                        % (ran, game.time, ran * DT)))
    if game.step_count != ran:
        out.append(fail("TIME", "step counter says %d after %d steps"
                        % (game.step_count, ran)))
    if abs(game.time_left - max(0.0, cfg["duration"] - game.time)) > 1e-9:
        out.append(fail("TIME", "the clock and the timer disagree"))
    return out


def check_cons(module, repo, cfg):
    out = []
    game = harness.new_game(module, repo)
    harness.advance(game, 240, jump_every=40)
    first = json.dumps(game.state(), sort_keys=True)
    second = json.dumps(game.state(), sort_keys=True)
    if first != second:
        out.append(fail("CONS", "state() is not stable when read twice"))
    fresh = harness.digest(harness.new_game(module, repo).state())
    game.reset()
    if harness.digest(game.state()) != fresh:
        out.append(fail("CONS", "reset() does not restore the opening state"))
    return out


def check_cap(module, repo, cfg):
    out = []
    coins = sum(len(f["world"]["coins"]) for f in cfg["floors"])
    enemies = sum(len(f["world"]["enemies"]) for f in cfg["floors"])
    ceiling = cfg["coin"]["value"] * (coins + cfg["combo"]["max"] * enemies)
    game = harness.new_game(module, repo)
    for i in range(2400):
        harness.advance(game, 1, jump_every=0)
        if game.over:
            break
        if not 0 <= game.player["x"] <= game.level_w - game.player["w"] + 1e-6:
            out.append(fail("CAP", "player leaves the level at step %d" % i))
            break
        if game.score > ceiling:
            out.append(fail("CAP", "score %d above the reachable ceiling %d"
                            % (game.score, ceiling)))
            break
        if len(game.lasers) > 60:
            out.append(fail("CAP", "laser list grows without bound"))
            break
    return out


def check_det(module, repo, cfg):
    out = []
    _, a = harness.replay(module, repo, "A")
    _, b = harness.replay(module, repo, "A")
    if a != b:
        out.append(fail("DET", "two runs of scenario A diverge (%s vs %s)" % (a, b)))
    return out


def check_gold(module, repo, cfg, scenario, digests):
    out = []
    with open(GOLDEN_PATH, encoding="utf-8") as f:
        golden = json.load(f)
    if scenario not in golden:
        return out
    want = golden[scenario]["digest"]
    if digests.get(scenario) != want:
        out.append(fail("GOLD", "scenario %s digest %s, golden %s"
                        % (scenario, digests.get(scenario), want)))
    return out


def check_cp(module, repo, cfg):
    out = []
    game = harness.new_game(module, repo)
    cps = cfg["floors"][game.floor_index]["world"].get("checkpoints", [])
    if not cps:
        return out
    cp = cps[0]
    game.player["x"] = cp["spawn"]["x"]
    game.player["y"] = cp["spawn"]["y"]
    for _ in range(2):
        game.set_input(False, False)
        game.step()
    if game.checkpoint != 0:
        out.append(fail("CP", "walking through the first checkpoint did not arm it"))
        return out
    game.player["y"] = game.level_h + 300
    for _ in range(2):
        game.set_input(False, False)
        game.step()
    if abs(game.player["x"] - cp["spawn"]["x"]) > 1:
        out.append(fail("CP", "respawn at x=%.0f instead of the checkpoint"
                        % game.player["x"]))
    return out


def check_crumb(module, repo, cfg):
    out = []
    game = harness.new_game(module, repo)
    tiles = [p for p in game.platforms if p["crumble"]]
    if not tiles:
        return out
    tile = tiles[0]
    hold = int(tile["crumble"]["hold"])
    respawn = int(tile["crumble"]["respawn"])
    game.player["x"] = tile["x"] + 6
    game.player["y"] = tile["y"] - game.player["h"]
    for _ in range(hold + 4):
        game.set_input(False, False)
        game.step()
    if tile["gone"] <= 0:
        out.append(fail("CRUMB", "a slab held for %d steps never breaks" % (hold + 4)))
        return out
    for _ in range(respawn + 4):
        game.set_input(False, False)
        game.step()
    if tile["gone"] != 0:
        out.append(fail("CRUMB", "a broken slab never came back"))
        return out
    _stand(game, int(tile["x"]) + 6)
    for _ in range(6):
        game.set_input(False, False)
        game.step()
    if tile["gone"] > 0:
        out.append(fail("CRUMB", "a respawned slab breaks again at once"))
    return out


def check_door(module, repo, cfg):
    out = []
    game = harness.new_game(module, repo)
    doors, keys = game.doors, game.keys
    if not doors or not keys:
        return out
    door, key = doors[0], keys[0]
    game.player["x"] = door["x"] - game.player["w"] - 14
    game.player["y"] = 640 - game.player["h"]
    crossed = False
    for _ in range(40):
        game.set_input(False, True)
        game.step()
        if not door["open"] and game.player["x"] + game.player["w"] > door["x"] + 1.0:
            crossed = True
            break
    if crossed:
        out.append(fail("DOOR", "a shut gate let the player through"))
    game.player["x"] = key["x"]
    game.player["y"] = key["y"] - game.player["h"] + 12
    harness.advance(game, 3, jump_every=0)
    if game.keys_collected < 1:
        out.append(fail("DOOR", "standing on the key did not pick it up"))
    if not door["open"]:
        out.append(fail("DOOR", "one key did not open a one-key gate"))
    return out


def check_boss(module, repo, cfg):
    out = []
    game = harness.new_game(module, repo)
    last = len(cfg["floors"]) - 1
    while game.floor_index < last:
        game._load_floor(game.floor_index + 1)
    goal = game.world["goal"]
    game.invuln = 10 ** 6
    game.player["x"] = goal["x"] + 4
    game.player["y"] = goal["y"] + goal["h"] - game.player["h"]
    harness.advance(game, 3, jump_every=0)
    game.invuln = 0
    if game.won:
        out.append(fail("BOSS", "the flag was reachable with the boss alive"))
    bosses = [e for e in game.enemies if e["boss"]]
    if not bosses:
        return out
    boss = bosses[0]
    if boss["max_hp"] != 3:
        out.append(fail("BOSS", "the boss has %d phases, the design fixes three"
                        % boss["max_hp"]))
    boss["hp"] = 1
    game.invuln = 0
    for _ in range(3):
        game.player["x"] = boss["x"] + 8
        game.player["y"] = boss["y"] + 4 - game.player["h"]
        game.player["vy"] = 60.0
        harness.advance(game, 1, jump_every=0)
        if not game.boss_alive:
            break
    if game.boss_alive:
        out.append(fail("BOSS", "a stomp from above did not hurt the boss"))
    return out


def check_carry(module, repo, cfg):
    out = []
    game = harness.new_game(module, repo)
    game.collected = 3
    game.stomp_points = 2
    game.combo_best = 2
    game.lives = 1
    lives = game.lives
    goal = game.world["goal"]
    game.player["x"] = goal["x"] + 4
    game.player["y"] = goal["y"] + goal["h"] - game.player["h"]
    harness.advance(game, 3, jump_every=0)
    if game.floor_index != 1:
        out.append(fail("CARRY", "reaching the flag did not advance the floor"))
        return out
    if game.lives != lives:
        out.append(fail("CARRY", "a floor change reset the lives"))
    if game.collected != 3:
        out.append(fail("CARRY", "a floor change lost the coin count"))
    if game.combo != 0:
        out.append(fail("CARRY", "the combo carried across a floor change"))
    if any(k["taken"] for k in game.keys):
        out.append(fail("CARRY", "keys from the old floor are still in hand"))
    return out


def _stand(game, x):
    tops = [p["y"] for p in game.platforms
            if p["x"] <= x <= p["x"] + p["w"] and p["h"] >= 18 and p["gone"] == 0]
    top = min(tops) if tops else 640
    game.player["x"] = float(x)
    game.player["y"] = float(top - game.player["h"])
    game.player["vy"] = 0.0
    game.player["on_ground"] = True


def check_move(module, repo, cfg):
    out = []
    physics = cfg["physics"]
    game = harness.new_game(module, repo)
    game.combo_best = 4
    _stand(game, 40)
    start = game.player["x"]
    harness.advance(game, 40, jump_every=0)
    moved = game.player["x"] - start
    want = physics["move_speed"] * (1.0 + 0.08 * min(2, 4 // 2)) * 40 * DT
    if abs(moved - want) > want * 0.04:
        out.append(fail("MOVE", "two stomps give %.1f px in 40 steps, design %.1f"
                        % (moved, want)))
    game = harness.new_game(module, repo)
    door = game.doors[0] if game.doors else None
    if door is not None:
        _stand(game, int(door["x"]) - 40)
        harness.advance(game, 30, jump_every=0)
        if game.player["x"] + game.player["w"] > door["x"] + 0.5:
            out.append(fail("MOVE", "the player is %.1f px inside a shut gate"
                            % (game.player["x"] + game.player["w"] - door["x"])))
    game = harness.new_game(module, repo)
    lives = game.lives
    game.player["y"] = game.level_h + 120
    for _ in range(3):
        game.set_input(False, False)
        game.step()
    if game.lives >= lives:
        out.append(fail("MOVE", "falling 120 px below the level cost nothing"))
    return out


def check_spring(module, repo, cfg):
    out = []
    game = harness.new_game(module, repo)
    if not game.springs:
        return out
    spring = game.springs[0]
    game.player["x"] = spring["x"] + 4
    game.player["y"] = spring["y"] - game.player["h"] - 30
    game.player["vy"] = 0.0
    game.player["on_ground"] = False
    lowest = game.player["y"]
    for _ in range(100):
        game.set_input(False, False)
        game.step()
        if game.over:
            break
        lowest = min(lowest, game.player["y"])
    rise = (spring["y"] - 30 - game.player["h"]) - lowest
    want = spring["power"] ** 2 / (2 * cfg["physics"]["gravity"])
    if rise < want * 0.8:
        out.append(fail("SPRING", "the spring lifts %.0f px, design %.0f" % (rise, want)))
    if rise > want * 1.15:
        out.append(fail("SPRING", "the spring over-launches to %.0f px, design %.0f"
                        % (rise, want)))
    # the pad is a physical surface: feet just under its lip must still launch
    game = harness.new_game(module, repo)
    spring = game.springs[0]
    game.player["x"] = spring["x"] + 4
    game.player["y"] = spring["y"] + spring["h"] + 4 - game.player["h"]
    game.player["vy"] = 200.0
    game.player["on_ground"] = False
    game.set_input(False, False)
    game.step()
    if game.player["vy"] > 0:
        out.append(fail("SPRING", "feet 4 px below the pad did not launch"))
    return out


def check_combo(module, repo, cfg):
    out = []
    game = harness.new_game(module, repo)
    target = [e for e in game.enemies if not e["boss"]]
    if not target:
        return out
    enemy = target[0]
    game.combo = 2
    game.combo_best = 5
    game.last_stomp_step = -1000
    game.player["x"] = enemy["x"] + 6
    game.player["y"] = enemy["y"] + 2 - game.player["h"]
    game.player["vy"] = 60.0
    game.set_input(False, False)
    game.step()
    if game.combo != 1:
        out.append(fail("COMBO", "a stomp after %.0f quiet steps restarts at %d, not 1"
                        % (1000 * DT, game.combo)))
    if game.combo_best != 5:
        out.append(fail("COMBO", "the best combo fell to %d" % game.combo_best))
    return out


FAMILIES = {
    "META": check_meta,
    "DATA": check_data,
    "SPEC": check_spec,
    "TIME": check_time,
    "CONS": check_cons,
    "CAP": check_cap,
    "DET": check_det,
    "CP": check_cp,
    "CRUMB": check_crumb,
    "DOOR": check_door,
    "BOSS": check_boss,
    "CARRY": check_carry,
    "MOVE": check_move,
    "SPRING": check_spring,
    "COMBO": check_combo,
}

ORDER = ["META", "DATA", "SPEC", "TIME", "CONS", "CAP", "DET", "GOLD",
         "CP", "CRUMB", "DOOR", "BOSS", "CARRY", "MOVE", "SPRING", "COMBO"]

SCENARIO_FAMILIES = ["SPEC", "DET", "GOLD", "CAP"]


def run(repo, scenarios=("A",), families=None):
    started = time.time()
    failures = []
    try:
        module = harness.load_module(repo)
        cfg = module.load_data(os.path.join(repo, "game", "data", "level.json"))
    except Exception as exc:  # a repo that cannot even load is not accepted
        return {"verdict": "fail", "failures": [fail("LOAD", repr(exc))],
                "digests": {}, "scenarios": list(scenarios),
                "elapsed_ms": int((time.time() - started) * 1000)}

    wanted = list(families) if families else ORDER
    digests = {}
    for name in scenarios:
        try:
            _, digests[name] = harness.replay(module, repo, name)
        except Exception as exc:
            failures.append(fail("GOLD", "scenario %s crashed: %r" % (name, exc)))

    for name in ORDER:
        if name not in wanted or name == "GOLD":
            continue
        try:
            failures.extend(FAMILIES[name](module, repo, cfg))
        except Exception as exc:
            failures.append(fail(name, "family raised %r" % (exc,)))
    if "GOLD" in wanted:
        for name in scenarios:
            if name in digests:
                failures.extend(check_gold(module, repo, cfg, name, digests))

    return {
        "verdict": "fail" if failures else "pass",
        "failures": failures,
        "digests": digests,
        "scenarios": list(scenarios),
        "elapsed_ms": int((time.time() - started) * 1000),
    }


def main(argv=None):
    parser = argparse.ArgumentParser(description="verify a Nine Floors patch")
    parser.add_argument("repo")
    parser.add_argument("--scenario", default="A")
    parser.add_argument("--families", default="")
    parser.add_argument("--quiet", action="store_true")
    args = parser.parse_args(argv)
    scenarios = ("A", "B") if args.scenario.lower() == "all" else (args.scenario.upper(),)
    families = [f.strip().upper() for f in args.families.split(",") if f.strip()]
    result = run(args.repo, scenarios, families or None)
    if not args.quiet:
        print(json.dumps(result, indent=2))
    return 0 if result["verdict"] == "pass" else 1


if __name__ == "__main__":
    sys.exit(main())
