"""Render a handful of frames to PNG without opening a window."""

import os
import sys
from pathlib import Path

os.environ["SDL_VIDEODRIVER"] = "dummy"
os.environ["SDL_AUDIODRIVER"] = "dummy"
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import pygame
from main import H, Renderer, W
from rules import Game, load_data


def place(game, x, floor=None):
    if floor is not None:
        game._load_floor(floor)
    tops = [p["y"] for p in game.platforms
            if p["x"] <= x + 12 and p["x"] + p["w"] >= x + 12 and p["h"] >= 18]
    top = min(tops) if tops else 640
    game.player.update(x=x, y=top - game.player["h"], vx=0.0, vy=0.0)
    game.invuln = 10 ** 6


def advance(game, steps, jump=None):
    for i in range(steps):
        game.set_input(False, True)
        if jump and i % jump == 0:
            game.jump()
            game.set_jump_held(True)
        game.step()
        game.set_jump_held(False)


def main():
    pygame.init()
    pygame.display.set_mode((W, H))
    screen = pygame.display.get_surface()
    renderer = Renderer(screen)
    out = Path(sys.argv[1] if len(sys.argv) > 1 else "shots")
    out.mkdir(parents=True, exist_ok=True)

    game = Game(load_data())
    renderer.draw(game, started=False)
    pygame.image.save(screen, str(out / "00_title.png"))

    game.reset()
    place(game, 700)
    advance(game, 130, jump=45)
    renderer.feed(game, 0.016)
    renderer.draw(game)
    pygame.image.save(screen, str(out / "01_floor1.png"))

    game.reset()
    place(game, 2300)
    advance(game, 60, jump=40)
    renderer.feed(game, 0.016)
    renderer.draw(game)
    pygame.image.save(screen, str(out / "02_key_door.png"))

    game.reset()
    place(game, 1545, floor=0)
    advance(game, 45)
    renderer.feed(game, 0.016)
    renderer.draw(game)
    pygame.image.save(screen, str(out / "03_crumble.png"))

    game.reset()
    place(game, 880, floor=1)
    advance(game, 90, jump=38)
    renderer.feed(game, 0.016)
    renderer.draw(game)
    pygame.image.save(screen, str(out / "04_floor2.png"))

    game.reset()
    place(game, 2140, floor=2)
    advance(game, 12)
    renderer.feed(game, 0.016)
    renderer.draw(game)
    pygame.image.save(screen, str(out / "05_boss.png"))

    game.over = True
    game.won = True
    game.lives = 2
    game.collected = 19
    game.stomp_points = 6
    game.combo_best = 4
    game.steps_left = int(41.2 * 60)
    renderer.draw(game)
    pygame.image.save(screen, str(out / "06_clear.png"))
    print("shots in", out)


if __name__ == "__main__":
    main()
