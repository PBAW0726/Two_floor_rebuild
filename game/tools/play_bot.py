"""A greedy bot used only to check that the three floors can be finished.

It reads the same state the rules expose; it is not part of the game build.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from rules import Game, load_data


def ground_ahead(game, px, reach=40):
    """True when there is no solid whose top is under the player within reach."""
    feet = game.player["y"] + game.player["h"]
    for solid in game.solids():
        if abs(solid["y"] - feet) > 24:
            continue
        if solid["x"] - 4 <= px + reach and solid["x"] + solid["w"] >= px + 4:
            return True
    return False


def enemy_ahead(game, px, reach=110):
    feet = game.player["y"] + game.player["h"]
    for e in game.enemies:
        if e["x"] - px < -10:
            continue
        if e["x"] - (px + 28) < reach and abs((e["y"] + e["h"]) - feet) < 60:
            return True
    return False


def wall_ahead(game, px, reach=36):
    """A low platform side that a runner would walk into."""
    feet = game.player["y"] + game.player["h"]
    for solid in game.solids():
        gap = solid["x"] - (px + 28)
        if 0 < gap < reach and solid["y"] + solid["h"] <= feet and solid["y"] >= feet - 150:
            return True
    return False


def door_ahead(game, px, reach=60):
    for d in game.doors:
        if d["open"]:
            continue
        if 0 < d["x"] - (px + 28) < reach:
            return True
    return False


def play(max_steps=9000, verbose=False):
    game = Game(load_data())
    stuck = 0
    last_x = None
    for i in range(max_steps):
        if game.over:
            break
        px = game.player["x"]
        jump = False
        if game.player["on_ground"]:
            jump = (not ground_ahead(game, px) or enemy_ahead(game, px)
                    or door_ahead(game, px) or wall_ahead(game, px))
        game.set_input(False, True)
        if jump:
            game.jump()
        game.step()
        if last_x is not None and abs(px - last_x) < 0.5:
            stuck += 1
        else:
            stuck = 0
        last_x = px
        if stuck > 240:
            # walk back a little, then try again
            game.set_input(True, False)
            game.step()
        if verbose and i % 300 == 0:
            print(i, "floor", game.floor_index, "x", round(px), "lives", game.lives)
    return game


if __name__ == "__main__":
    g = play(verbose=True)
    print("floor", g.floor_index, "x", round(g.player["x"]), "lives", g.lives,
          "coins", g.collected, "won", g.won, "over", g.over,
          "steps", g.step_count)
