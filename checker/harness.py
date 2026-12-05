"""Load the target repository's rules module and run fixed-step scenarios."""

import hashlib
import importlib.util
import json
import sys

COUNTER = [0]

# A scenario is a list of (step, action) shots; the rest of the time the bot
# holds right and lets the jump buffering do the rest. Keeping the script
# as data makes the replay digest reproducible across machines.
SCENARIOS = {
    "A": {"steps": 3600, "jump_every": 45},
    "B": {"steps": 5400, "jump_every": 33},
}


def load_module(repo):
    counter = COUNTER[0]
    COUNTER[0] += 1
    path = "%s/game/rules.py" % repo
    name = "target_rules_%d" % counter
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


def new_game(module, repo):
    cfg = module.load_data("%s/game/data/level.json" % repo)
    return module.Game(cfg)


def _bot_wants_jump(game):
    p = game.player
    feet = p["y"] + p["h"]
    ahead = p["x"] + p["w"] + 28
    if not p["on_ground"]:
        return False
    supported = False
    for platform in game.platforms:
        if platform["gone"] > 0:
            continue
        if platform["x"] <= ahead <= platform["x"] + platform["w"]:
            if feet - 4 <= platform["y"] <= feet + 6:
                supported = True
            elif feet - 34 < platform["y"] < feet - 6 and platform["y"] + platform["h"] > feet:
                return True  # a low wall to hop
    if not supported and feet > game.level_h - 120:
        return True  # pit ahead
    for e in game.enemies:
        gap = e["x"] - (p["x"] + p["w"])
        if -6 <= gap <= 54 and abs(e["y"] + e["h"] - feet) < 70:
            return True
    for d in game.doors:
        if not d["open"]:
            gap = d["x"] - (p["x"] + p["w"])
            if 0 <= gap <= 70:
                return True
    for t in game.platforms:
        if t["crumble"] and t["gone"] > 0:
            if 0 <= t["x"] - (p["x"] + p["w"]) <= 70:
                return True
    return False


def bot_step(game, hold):
    """One step of a deterministic right-running bot; returns the new hold."""
    game.set_input(False, True)
    if hold > 0:
        game.set_jump_held(True)
        hold -= 1
    else:
        game.set_jump_held(False)
        if _bot_wants_jump(game):
            game.jump()
            game.set_jump_held(True)
            hold = 11
    game.step()
    return hold


def bot_run(game, steps, sink=None):
    hold = 0
    for i in range(steps):
        if game.over:
            break
        hold = bot_step(game, hold)
        if sink is not None and i % 15 == 0:
            sink(game, i)
    return game


def advance(game, steps, jump_every=45, right=True):
    for i in range(steps):
        if game.over:
            return
        game.set_input(False, right)
        if jump_every and i % jump_every == 0:
            game.jump()
            game.set_jump_held(True)
        game.step()
        game.set_jump_held(False)


def digest(state):
    blob = json.dumps(state, sort_keys=True, separators=(",", ":"))
    return hashlib.sha1(blob.encode("utf-8")).hexdigest()[:16]


def replay(module, repo, name):
    """Hash the trajectory, not just the last frame: a patch that moves the
    player 3 px differently for 60 s must not look identical."""
    scenario = SCENARIOS[name]
    game = new_game(module, repo)
    hasher = hashlib.sha1()

    def sink(g, i):
        sample = [i, g.floor_index, round(g.player["x"], 2), round(g.player["y"], 2),
                  g.lives, g.collected, g.keys_collected, g.combo,
                  round(g.time, 4), int(g.boss_alive)]
        hasher.update(json.dumps(sample).encode("utf-8"))

    bot_run(game, scenario["steps"], sink)
    hasher.update(json.dumps(game.state(), sort_keys=True).encode("utf-8"))
    return game, hasher.hexdigest()[:16]
