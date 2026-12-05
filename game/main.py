"""Nine Floors v7 - window, camera, drawing and input. No rules live here."""

import asyncio
import math
import os
import random

os.environ.setdefault("PYGAME_HIDE_SUPPORT_PROMPT", "1")

import pygame

from rules import DT, Game, load_data

CFG = load_data()
W = CFG["window"]["width"]
H = CFG["window"]["height"]

# ---- palettes ------------------------------------------------------------
THEMES = [
    {  # 1. rooftops at dusk
        "sky": [(26, 34, 62), (92, 84, 128), (214, 142, 108)],
        "far": (52, 58, 90), "mid": (38, 44, 70), "near": (26, 30, 48),
        "ground": (66, 82, 74), "ground_top": (126, 158, 104),
        "dirt": (54, 60, 58), "accent": (246, 196, 92), "glass": (90, 110, 140),
    },
    {  # 2. the works
        "sky": [(16, 22, 38), (46, 54, 78), (110, 92, 96)],
        "far": (40, 46, 62), "mid": (32, 36, 52), "near": (22, 24, 36),
        "ground": (74, 76, 86), "ground_top": (132, 120, 96),
        "dirt": (52, 52, 60), "accent": (250, 176, 88), "glass": (88, 96, 112),
    },
    {  # 3. skyline at night
        "sky": [(8, 12, 30), (18, 26, 54), (44, 62, 96)],
        "far": (30, 40, 70), "mid": (22, 30, 56), "near": (14, 18, 34),
        "ground": (54, 62, 92), "ground_top": (104, 140, 178),
        "dirt": (34, 40, 60), "accent": (120, 200, 240), "glass": (140, 180, 220),
    },
]

TEXT = (244, 246, 252)
DIM = (176, 186, 204)
WARM = (250, 214, 140)
BAD = (232, 96, 88)
GOOD = (128, 220, 156)


def theme(game):
    return THEMES[min(game.floor_index, len(THEMES) - 1)]


def font(size, bold=False):
    for name in ("lato", "notosans", "liberationsans", "dejavusans"):
        path = pygame.font.match_font(name, bold=bold)
        if path:
            return pygame.font.Font(path, size)
    return pygame.font.Font(None, size)


def lerp(a, b, t):
    return a + (b - a) * t


def mix(c1, c2, t):
    return (int(lerp(c1[0], c2[0], t)), int(lerp(c1[1], c2[1], t)),
            int(lerp(c1[2], c2[2], t)))


def camera_x(game):
    target = game.player["x"] + game.player["w"] / 2 - W / 2
    return max(0.0, min(game.level_w - W, target))


class Renderer:
    """Everything that touches pixels."""

    def __init__(self, surface):
        self.surface = surface
        self.big = font(44, bold=True)
        self.title = font(30, bold=True)
        self.mid = font(20, bold=True)
        self.body = font(15)
        self.small = font(12, bold=True)
        self.tiny = font(11)
        self.particles = []
        self.shake = 0.0
        self.flash = 0.0
        self.intro = 0.0
        self.intro_floor = 0
        self.stars = [(random.Random(i).uniform(0, 1),
                       random.Random(i + 99).uniform(0, 0.55))
                      for i in range(70)]
        self._sky_cache = {}

    # ---- effects ----
    def feed(self, game, dt):
        for fx in game.fx:
            kind = fx.get("kind")
            if kind == "coin":
                for i in range(7):
                    a = i / 7.0 * math.tau
                    self.particles.append({"x": fx["x"], "y": fx["y"],
                                           "vx": math.cos(a) * 90, "vy": math.sin(a) * 90 - 40,
                                           "life": 0.5, "max": 0.5, "size": 3,
                                           "color": WARM})
            elif kind == "stomp":
                for i in range(10):
                    a = i / 10.0 * math.tau
                    self.particles.append({"x": fx["x"] + 16, "y": fx["y"] + 14,
                                           "vx": math.cos(a) * 120, "vy": math.sin(a) * 60 - 30,
                                           "life": 0.45, "max": 0.45, "size": 4,
                                           "color": (220, 226, 236)})
                self.shake = 4.0
            elif kind == "boss_hit":
                self.flash = 0.35
                self.shake = 6.0
            elif kind == "hurt":
                self.flash = 0.5
                self.shake = 8.0
                for i in range(14):
                    a = i / 14.0 * math.tau
                    self.particles.append({"x": game.player["x"] + 14,
                                           "y": game.player["y"] + 18,
                                           "vx": math.cos(a) * 150, "vy": math.sin(a) * 120 - 40,
                                           "life": 0.6, "max": 0.6, "size": 4,
                                           "color": BAD})
            elif kind == "spring":
                for i in range(8):
                    self.particles.append({"x": fx["x"] + 35, "y": fx["y"],
                                           "vx": random.uniform(-60, 60), "vy": -random.uniform(40, 140),
                                           "life": 0.4, "max": 0.4, "size": 3,
                                           "color": (200, 240, 255)})
            elif kind == "key":
                self.particles.append({"x": fx["x"], "y": fx["y"],
                                       "vx": 0, "vy": -60, "life": 0.6, "max": 0.6,
                                       "size": 5, "color": WARM})
            elif kind == "checkpoint":
                self.flash = 0.2
            elif kind == "door":
                self.shake = 3.0
            elif kind == "floor":
                self.intro = 2.2
                self.intro_floor = fx["index"]
        game.fx = []
        self.shake = max(0.0, self.shake - dt * 22)
        self.flash = max(0.0, self.flash - dt * 1.8)
        self.intro = max(0.0, self.intro - dt)
        for p in self.particles:
            p["x"] += p["vx"] * dt
            p["y"] += p["vy"] * dt
            p["vy"] += 220 * dt
            p["life"] -= dt
        self.particles = [p for p in self.particles if p["life"] > 0]

    # ---- background ----
    def _sky(self, th):
        key = id(th)
        if key in self._sky_cache:
            return self._sky_cache[key]
        surf = pygame.Surface((W, H))
        top, mid_c, low = th["sky"]
        for y in range(0, H, 4):
            t = y / H
            c = mix(top, mid_c, min(1.0, t * 2.2)) if t < 0.45 else mix(mid_c, low, (t - 0.45) / 0.55)
            pygame.draw.rect(surf, c, (0, y, W, 4))
        self._sky_cache[key] = surf
        return surf

    def draw_sky(self, th, cam, floor):
        self.surface.blit(self._sky(th), (0, 0))
        if floor == 2:
            for i, (sx, sy) in enumerate(self.stars):
                x = int((sx * W - cam * 0.06) % (W + 20)) - 10
                y = int(sy * H * 0.7)
                tw = 0.5 + 0.5 * math.sin(pygame.time.get_ticks() * 0.002 + i)
                pygame.draw.circle(self.surface, (190 + int(50 * tw),) * 3, (x, y), 1)
            pygame.draw.circle(self.surface, (228, 236, 252), (W - 120, 96), 26)
            pygame.draw.circle(self.surface, (206, 218, 240), (W - 112, 90), 18)

    def draw_clouds(self, th, cam, floor, t):
        if floor > 1:
            return
        cloud = pygame.Surface((180, 70), pygame.SRCALPHA)
        for (dx, dy, r) in ((40, 40, 26), (78, 32, 32), (116, 40, 24), (146, 44, 18)):
            pygame.draw.circle(cloud, (255, 226, 210, 38), (dx, dy), r)
        for i in range(4):
            x = int((i * 190 - cam * 0.12 + t * 6) % (W + 220) - 110)
            self.surface.blit(cloud, (x, 120 + (i * 47) % 120))

    def draw_hills(self, th, cam, floor):
        if floor == 0:
            for i in range(6):
                x = int((i * 260 - cam * 0.25) % (W + 520) - 260)
                pygame.draw.polygon(self.surface, th["far"],
                                    [(x, 470), (x + 130, 350), (x + 260, 470)])
                pygame.draw.polygon(self.surface, mix(th["far"], th["sky"][2], 0.25),
                                    [(x + 60, 470), (x + 160, 390), (x + 230, 470)])
        elif floor == 1:
            for i in range(8):
                x = int((i * 180 - cam * 0.3) % (W + 360) - 180)
                h = 200 + (i * 37) % 130
                pygame.draw.rect(self.surface, th["far"], (x, 470 - h, 120, h))
                pygame.draw.rect(self.surface, th["far"], (x + 84, 470 - h - 46, 26, 46))
                for k in range(3):
                    pygame.draw.rect(self.surface, (220, 120, 80),
                                     (x + 14 + k * 34, 470 - h + 18, 14, 10))
        else:
            for i in range(6):
                x = int((i * 230 - cam * 0.3) % (W + 460) - 230)
                h = 170 + (i * 61) % 150
                w = 90 + (i * 23) % 40
                pygame.draw.rect(self.surface, th["far"], (x, 470 - h, w, h))
                for wy in range(int(470 - h + 14), 460, 26):
                    for wx in range(x + 12, x + w - 12, 24):
                        if (wx * 7 + wy * 3) % 5 < 2:
                            pygame.draw.rect(self.surface, (250, 208, 128), (wx, wy, 6, 8))
        # near silhouettes
        for i in range(6):
            x = int((i * 240 - cam * 0.55) % (W + 480) - 240)
            pygame.draw.rect(self.surface, th["mid"], (x, 508, 150, 92))
            pygame.draw.polygon(self.surface, th["near"],
                                [(x - 8, 508), (x + 75, 478), (x + 158, 508)])
            for k in range(3):
                pygame.draw.rect(self.surface, mix(th["mid"], (240, 196, 130), 0.22),
                                 (x + 22 + k * 38, 530, 12, 16))

    # ---- world ----
    def draw_pits(self, game, cam, th):
        ground = [p for p in game.platforms if p["h"] >= 40 and not p["gone"]]
        ground.sort(key=lambda p: p["x"])
        for a, b in zip(ground, ground[1:]):
            left, right = a["x"] + a["w"], b["x"]
            if right - left < 8:
                continue
            if right - cam < -40 or left - cam > W + 40:
                continue
            top = min(a["y"], b["y"])
            rect = pygame.Rect(int(left - cam), top, int(right - left), H - top)
            shade = pygame.Surface(rect.size, pygame.SRCALPHA)
            for i in range(0, rect.h, 4):
                shade.fill((6, 8, 14, min(232, 110 + i)), (0, i, rect.w, 4))
            self.surface.blit(shade, rect.topleft)
            for k in range(0, rect.w, 22):
                pygame.draw.polygon(self.surface, (150, 78, 84),
                                    [(rect.x + k, rect.bottom - 16),
                                     (rect.x + k + 10, rect.bottom - 34),
                                     (rect.x + k + 20, rect.bottom - 16)])

    def draw_platforms(self, game, cam, th, t):
        for p in game.platforms:
            rect = pygame.Rect(p["x"] - cam, p["y"], p["w"], p["h"])
            if rect.right < -30 or rect.left > W + 30:
                continue
            crumble = p["crumble"]
            if crumble and p["gone"] > 0:
                ghost = pygame.Surface((rect.w, rect.h), pygame.SRCALPHA)
                ghost.fill((120, 130, 150, 26))
                self.surface.blit(ghost, rect.topleft)
                pygame.draw.rect(self.surface, (150, 160, 180),
                                 rect, 1, border_radius=3)
                continue
            wobble = 0
            if crumble and p["timer"] > 0:
                wobble = int(2 * math.sin(t * 42))
            body = pygame.Rect(rect.x, rect.y + wobble, rect.w, rect.h)
            if p["h"] > 40:
                pygame.draw.rect(self.surface, th["ground"], body, border_radius=4)
                pygame.draw.rect(self.surface, th["dirt"],
                                 (body.x, body.y + 16, body.w, body.h - 16))
                pygame.draw.rect(self.surface, th["ground_top"], (body.x, body.y, body.w, 4))
                for bx in range(body.x + 20, body.right - 8, 34):
                    pygame.draw.line(self.surface, mix(th["ground_top"], th["ground"], 0.5),
                                     (bx, body.y + 8), (bx + 10, body.y + 5), 2)
                    pygame.draw.line(self.surface, th["dirt"], (bx + 4, body.y + 26),
                                     (bx + 4, body.bottom - 10), 1)
            else:
                slab = (126, 104, 88) if crumble else mix(th["ground"], th["mid"], 0.4)
                if crumble and p["timer"] > 0:
                    slab = mix(slab, (210, 96, 76), min(1.0, p["timer"] / 30.0) * 0.45)
                pygame.draw.rect(self.surface, slab, body, border_radius=4)
                pygame.draw.rect(self.surface, th["ground_top"],
                                 (body.x, body.y, body.w, 4), border_radius=2)
                if crumble:
                    for k in range(3):
                        cx = body.x + 14 + k * (body.w - 30) / 3
                        pygame.draw.line(self.surface, (30, 34, 44),
                                         (cx, body.y + 4), (cx + 8, body.bottom - 2), 1)

    def draw_objects(self, game, cam, th, t):
        cw = int(game.cfg["coin"]["size"] if "size" in game.cfg["coin"] else 14)
        ch = cw
        for c in game.coins:
            if c["taken"]:
                continue
            x, y = c["x"] - cam, c["y"] + math.sin(t * 3.4 + c["x"] * 0.02) * 3
            if x < -20 or x > W + 20:
                continue
            squash = abs(math.cos(t * 2.6 + c["x"] * 0.01))
            rx = max(2, int(cw / 2 * squash))
            glow = pygame.Surface((30, 30), pygame.SRCALPHA)
            pygame.draw.circle(glow, (255, 206, 110, 40), (15, 15), 13)
            self.surface.blit(glow, (x + cw / 2 - 15, y + ch / 2 - 15))
            pygame.draw.ellipse(self.surface, WARM,
                                (x + cw / 2 - rx, y, rx * 2, ch))
            pygame.draw.ellipse(self.surface, (255, 248, 206),
                                (x + cw / 2 - rx * 0.45, y + 3, rx * 0.9, ch - 6))
        for s in game.springs:
            x, y = s["x"] - cam, s["y"]
            if x < -40 or x > W + 40:
                continue
            coil = pygame.Rect(int(x), int(y + 6), int(s["w"]), 14)
            for k in range(5):
                pygame.draw.line(self.surface, (196, 204, 216),
                                 (coil.x + 6 + k * (s["w"] - 12) / 4, coil.y),
                                 (coil.x + 6 + (k + 1) * (s["w"] - 12) / 4, coil.bottom))
            pygame.draw.rect(self.surface, WARM, (coil.x, coil.y - 4, s["w"], 5),
                             border_radius=3)
        for k in game.keys:
            if k["taken"]:
                continue
            x, y = k["x"] - cam, k["y"]
            if x < -40 or x > W + 40:
                continue
            glow = pygame.Surface((60, 130), pygame.SRCALPHA)
            for i in range(8):
                alpha = 20 + i * 4
                pygame.draw.rect(glow, (250, 214, 140, alpha),
                                 (22 - i * 2, 0, 16 + i * 4, 130))
            self.surface.blit(glow, (x - 30, y - 124))
            bob = math.sin(t * 3 + k["x"]) * 4
            cx, cy = int(x), int(y + bob - 18)
            pygame.draw.circle(self.surface, WARM, (cx, cy), 8, 3)
            pygame.draw.circle(self.surface, WARM, (cx, cy), 3, 2)
            pygame.draw.rect(self.surface, WARM, (cx - 2, cy + 7, 4, 17))
            pygame.draw.line(self.surface, WARM, (cx + 2, cy + 16), (cx + 9, cy + 16), 3)
            pygame.draw.line(self.surface, WARM, (cx + 2, cy + 22), (cx + 7, cy + 22), 3)
        for d in game.doors:
            x = d["x"] - cam
            if x < -60 or x > W + 60:
                continue
            top, bottom = 304, 660
            gate = pygame.Rect(int(x), top, int(d["w"]), bottom - top)
            pygame.draw.rect(self.surface, (46, 54, 78),
                             (gate.x - 4, bottom - 6, gate.w + 8, 8), border_radius=3)
            if d["open"]:
                pygame.draw.line(self.surface, mix(th["accent"], (255, 255, 255), 0.5),
                                 (gate.x + 2, top), (gate.x + 2, bottom - 8), 2)
                pygame.draw.line(self.surface, mix(th["accent"], (255, 255, 255), 0.5),
                                 (gate.right - 2, top), (gate.right - 2, bottom - 8), 2)
                for k in range(5):
                    cy = bottom - 26 - k * 54 + int(t * 30) % 54
                    if top < cy < bottom - 10:
                        pygame.draw.polygon(self.surface, (*th["accent"],),
                                            [(gate.centerx - 6, cy), (gate.centerx + 6, cy),
                                             (gate.centerx, cy - 9)], 2)
            else:
                fill = pygame.Surface((gate.w, gate.h), pygame.SRCALPHA)
                fill.fill((110, 140, 255, 34))
                self.surface.blit(fill, gate.topleft)
                pygame.draw.line(self.surface, (150, 180, 255),
                                 (gate.x + 2, top), (gate.x + 2, bottom - 8), 2)
                pygame.draw.line(self.surface, (150, 180, 255),
                                 (gate.right - 2, top), (gate.right - 2, bottom - 8), 2)
                for k in range(-20, gate.h + 40, 26):
                    cy = top + (k + int(t * 90)) % (gate.h + 26)
                    if top + 2 < cy < bottom - 10:
                        pygame.draw.line(self.surface, (150, 180, 255),
                                         (gate.x + 4, cy), (gate.right - 4, cy), 1)
                lock_y = (top + bottom) // 2
                pygame.draw.circle(self.surface, (232, 240, 255),
                                   (gate.centerx, lock_y), 10, 2)
                pygame.draw.rect(self.surface, (232, 240, 255),
                                 (gate.centerx - 3, lock_y - 3, 6, 8), 2)

        for i, c in enumerate(game.checkpoints):
            x, y = c["x"] - cam, c["y"]
            if x < -40 or x > W + 40:
                continue
            pygame.draw.rect(self.surface, (222, 226, 236), (int(x) + 4, int(y), 4, int(c["h"])))
            colour = GOOD if i <= game.checkpoint else (150, 160, 180)
            wave = math.sin(t * 4 + i) * 3
            pygame.draw.polygon(self.surface, colour,
                                [(x + 8, y + 4), (x + 30, y + 14 + wave), (x + 8, y + 26)])

    def draw_goal(self, game, cam, th, t):
        g = game.world["goal"]
        x, y = g["x"] - cam, g["y"]
        if x < -80 or x > W + 80:
            return
        locked = game.boss_alive
        pygame.draw.rect(self.surface, (228, 232, 242), (int(x) + 2, int(y), 5, g["h"]))
        wave = math.sin(t * 3) * 7
        colour = (120, 132, 160) if locked else (232, 96, 88)
        pygame.draw.polygon(self.surface, colour,
                            [(x + 7, y + 6), (x + 52, y + 24 + wave), (x + 7, y + 42)])
        if locked:
            pygame.draw.circle(self.surface, (250, 200, 120), (int(x) - 6, int(y) + 10), 6)

    def draw_enemy(self, game, e, cam, th, t):
        x, y = e["x"] - cam, e["y"]
        if x < -90 or x > W + 90:
            return
        hp_ratio = e["hp"] / max(1, e["max_hp"])
        pygame.draw.ellipse(self.surface, (16, 18, 26),
                            (x + 2, y + e["h"] - 4, e["w"] - 4, 8))
        body = pygame.Rect(int(x), int(y), int(e["w"]), int(e["h"]))
        base = (196, 72, 64) if not e["boss"] else (138, 76, 186)
        if e["boss"]:
            for i in range(3):
                sx = body.x + 10 + i * (body.w - 20) / 2
                pygame.draw.polygon(self.surface, (250, 214, 140),
                                    [(sx, body.y + 2), (sx + 7, body.y - 12), (sx + 14, body.y + 2)])
            pygame.draw.polygon(self.surface, (96, 52, 130),
                                [(body.x - 6, body.y + 22), (body.x - 20, body.y + 34),
                                 (body.x - 4, body.y + 40)])
            pygame.draw.polygon(self.surface, (96, 52, 130),
                                [(body.right + 6, body.y + 22), (body.right + 20, body.y + 34),
                                 (body.right + 4, body.y + 40)])
        pygame.draw.rect(self.surface, base, body, border_radius=8)
        pygame.draw.rect(self.surface, mix(base, (255, 255, 255), 0.15),
                         (body.x + 2, body.y + 2, body.w - 4, 6), border_radius=4)
        eye_y = body.y + body.h // 3
        pygame.draw.circle(self.surface, TEXT, (body.x + body.w // 3, eye_y), 5)
        pygame.draw.circle(self.surface, TEXT, (body.centerx + body.w // 6, eye_y), 5)
        look = 2 if e["dir"] > 0 else -2
        pygame.draw.circle(self.surface, (28, 20, 24),
                           (body.x + body.w // 3 + look, eye_y), 2)
        pygame.draw.circle(self.surface, (28, 20, 24),
                           (body.centerx + body.w // 6 + look, eye_y), 2)
        if e["laser_interval"]:
            pygame.draw.rect(self.surface, (255, 236, 190),
                             (body.x + body.w // 2 - 3, body.y - 6, 6, 4), border_radius=2)
        if e["boss"]:
            mouth_y = body.bottom - 14
            pygame.draw.rect(self.surface, (34, 18, 40), (body.x + 8, mouth_y, body.w - 16, 8))
            for k in range(4):
                tx = body.x + 10 + k * (body.w - 24) / 4
                pygame.draw.polygon(self.surface, (250, 226, 180),
                                    [(tx, mouth_y), (tx + 5, mouth_y), (tx + 2.5, mouth_y + 6)])
            bar = pygame.Rect(body.x, body.y - 12, body.w, 5)
            pygame.draw.rect(self.surface, (44, 28, 48), bar)
            pygame.draw.rect(self.surface, (250, 214, 140),
                             (bar.x, bar.y, int(bar.w * hp_ratio), 5))
            for k in range(1, e["max_hp"]):
                px = bar.x + int(bar.w * k / e["max_hp"])
                pygame.draw.line(self.surface, (44, 28, 48), (px, bar.y), (px, bar.bottom))
        if hp_ratio < 1:
            bar = pygame.Rect(body.x, body.y - 10, body.w, 4)
            pygame.draw.rect(self.surface, (40, 30, 40), bar)
            pygame.draw.rect(self.surface, GOOD, (bar.x, bar.y, int(bar.w * hp_ratio), 4))

    def draw_player(self, game, cam, t):
        p = game.player
        if 0 < game.invuln < 120 and (game.invuln // 3) % 2 == 1:
            return
        bx, by = int(p["x"] - cam), int(p["y"])
        pygame.draw.ellipse(self.surface, (10, 12, 18), (bx + 1, by + p["h"] - 5, 26, 8))
        run = abs(p["vy"]) < 1 and (game.right or game.left)
        phase = math.sin(t * 15) if run else 0.0
        leg = 9
        for side, lift in ((-1, phase), (1, -phase)):
            lx = bx + 5 + (9 if side > 0 else 0)
            ly = by + p["h"] - leg - max(0, lift) * 5
            pygame.draw.rect(self.surface, (44, 52, 72), (lx, ly, 7, leg), border_radius=3)
            pygame.draw.rect(self.surface, (28, 32, 46), (lx - 1, ly + leg - 3, 9, 4),
                             border_radius=2)
        body = pygame.Rect(bx + 2, by + 9, 20, p["h"] - 16)
        pygame.draw.rect(self.surface, (240, 232, 214), body, border_radius=6)
        pygame.draw.rect(self.surface, (222, 88, 76),
                         (body.x + 1, body.y + 4, body.w - 2, 5), border_radius=2)
        pygame.draw.circle(self.surface, (240, 232, 214), (bx + 2, by + 17), 4)
        pygame.draw.circle(self.surface, (240, 232, 214), (bx + 22, by + 17), 4)
        scarf = [(bx + 3, by + 12),
                 (bx - 12 + math.sin(t * 9) * 3, by + 10 + math.sin(t * 7) * 4),
                 (bx - 11, by + 20)]
        pygame.draw.polygon(self.surface, (222, 88, 76), scarf)
        head = (bx + 12, by + 7)
        pygame.draw.circle(self.surface, (246, 224, 196), head, 9)
        pygame.draw.rect(self.surface, (38, 46, 70), (bx + 4, by + 4, 16, 6), border_radius=3)
        pygame.draw.circle(self.surface, (220, 240, 255), (bx + 15, by + 7), 2)
        pygame.draw.circle(self.surface, (120, 210, 255), (bx + 15, by + 7), 1)

    def draw_lasers(self, game, cam):
        for laser in game.lasers:
            x, y = laser["x"] - cam, laser["y"]
            glow = pygame.Surface((46, 26), pygame.SRCALPHA)
            pygame.draw.rect(glow, (255, 90, 80, 70), (0, 4, 46, 18), border_radius=9)
            self.surface.blit(glow, (x - 23, y - 2))
            pygame.draw.rect(self.surface, (255, 130, 110),
                             (x - 13, y, 26, 10), border_radius=5)
            pygame.draw.rect(self.surface, (255, 240, 210),
                             (x - 7, y + 3, 14, 3), border_radius=2)

    # ---- hud ----
    def draw_hud(self, game, t):
        hud = pygame.Surface((W, 66), pygame.SRCALPHA)
        hud.fill((8, 11, 20, 182))
        self.surface.blit(hud, (0, 0))
        pygame.draw.line(self.surface, (58, 68, 88), (0, 66), (W, 66), 1)

        colour = WARM if game.time_left / float(game.cfg["duration"]) > 0.25 else BAD
        clock = pygame.Rect(14, 12, 12, 12)
        pygame.draw.circle(self.surface, colour, clock.center, 6, 2)
        pygame.draw.line(self.surface, colour, clock.center, (clock.centerx, clock.y + 1), 2)
        pygame.draw.line(self.surface, colour, clock.center, (clock.right - 1, clock.centery), 2)
        label = self.mid.render("%d:%02d" % (int(game.time_left) // 60,
                                            int(game.time_left) % 60), True, TEXT)
        self.surface.blit(label, (32, 6))
        bar = pygame.Rect(14, 32, 108, 5)
        pygame.draw.rect(self.surface, (30, 36, 50), bar, border_radius=3)
        ratio = game.time_left / float(game.cfg["duration"])
        pygame.draw.rect(self.surface, colour,
                         (bar.x, bar.y, int(bar.w * ratio), bar.h), border_radius=3)

        for i in range(game.cfg["player"]["lives"]):
            full = i < game.lives
            cx, cy = 150 + i * 21, 22
            colour = (232, 96, 88) if full else (58, 66, 84)
            pygame.draw.circle(self.surface, colour, (cx - 4, cy), 6)
            pygame.draw.circle(self.surface, colour, (cx + 4, cy), 6)
            pygame.draw.polygon(self.surface, colour,
                                [(cx - 10, cy + 2), (cx + 10, cy + 2), (cx, cy + 12)])

        pygame.draw.circle(self.surface, WARM, (250, 20), 7)
        pygame.draw.circle(self.surface, (255, 248, 210), (250, 20), 3)
        self.surface.blit(self.body.render("%d" % game.collected, True, TEXT), (262, 10))

        score = self.mid.render(str(game.score), True, TEXT)
        self.surface.blit(score, (W - 14 - score.get_width(), 6))
        tag = self.tiny.render("SCORE", True, DIM)
        self.surface.blit(tag, (W - 14 - tag.get_width(), 28))

        floor = self.tiny.render("FLOOR %d/%d" % (game.floor_index + 1,
                                                  len(game.cfg["floors"])), True, DIM)
        self.surface.blit(floor, (14, 46))
        track = pygame.Rect(76, 50, 150, 4)
        pygame.draw.rect(self.surface, (34, 40, 56), track, border_radius=2)
        frac = max(0.0, min(1.0, game.player["x"] / max(1, game.level_w)))
        pygame.draw.rect(self.surface, mix(WARM, GOOD, 0.35),
                         (track.x, track.y, int(track.w * frac), 4), border_radius=2)
        for i, cp in enumerate(game.checkpoints):
            px = track.x + int(track.w * cp["x"] / max(1, game.level_w))
            pygame.draw.circle(self.surface, GOOD if i <= game.checkpoint else (86, 96, 116),
                               (px, track.y + 2), 3)
        if game.combo > 1:
            label = self.small.render("COMBO x%d" % game.combo, True, WARM)
            self.surface.blit(label, (240, 46))

    def draw_intro(self, game):
        if self.intro <= 0:
            return
        alpha = int(255 * min(1.0, self.intro / 0.5))
        panel = pygame.Surface((W, 90), pygame.SRCALPHA)
        panel.fill((10, 14, 24, int(alpha * 0.75)))
        self.surface.blit(panel, (0, 250))
        name = game.cfg["floors"][game.floor_index]["level"].get("name", "")
        title = self.title.render("FLOOR %d  %s" % (game.floor_index + 1, name), True, WARM)
        title.set_alpha(alpha)
        self.surface.blit(title, (W // 2 - title.get_width() // 2, 276))
        sub = self.small.render("reach the flag  ·  %d coins  ·  %.0fs"
                               % (len(game.coins), game.cfg["duration"]), True, DIM)
        sub.set_alpha(alpha)
        self.surface.blit(sub, (W // 2 - sub.get_width() // 2, 308))

    def draw_start(self, t):
        mask = pygame.Surface((W, H), pygame.SRCALPHA)
        mask.fill((5, 7, 13, 250))
        self.surface.blit(mask, (0, 0))
        title = self.big.render("NINE FLOORS", True, WARM)
        self.surface.blit(title, (W // 2 - title.get_width() // 2, 132))
        pygame.draw.line(self.surface, (76, 84, 104), (W // 2 - 90, 190), (W // 2 + 90, 190), 1)
        sub = self.body.render("three floors  ·  one run  ·  one checker", True, (168, 178, 198))
        self.surface.blit(sub, (W // 2 - sub.get_width() // 2, 200))
        panel = pygame.Rect(56, 268, W - 112, 196)
        sheet = pygame.Surface(panel.size, pygame.SRCALPHA)
        sheet.fill((18, 22, 34, 210))
        self.surface.blit(sheet, panel.topleft)
        pygame.draw.rect(self.surface, (58, 66, 86), panel, 1, border_radius=8)
        rows = [("move", "arrows  /  A D"),
                ("jump", "space  /  W  /  up"),
                ("gate", "collect the key to open it"),
                ("boss", "stomp it three times"),
                ("pause", "P        restart  R")]
        for i, (k, v) in enumerate(rows):
            y = panel.y + 20 + i * 34
            key = self.small.render(k.upper(), True, WARM)
            self.surface.blit(key, (panel.x + 26, y + 3))
            val = self.body.render(v, True, (206, 216, 232))
            self.surface.blit(val, (panel.x + 110, y))
        pulse = 0.55 + 0.45 * math.sin(t * 3.2)
        colour = mix((120, 130, 150), WARM, pulse)
        start = self.mid.render("press SPACE to start", True, colour)
        self.surface.blit(start, (W // 2 - start.get_width() // 2, 512))
        hint = self.tiny.render("a small game that a checker can audit", True, (110, 120, 140))
        self.surface.blit(hint, (W // 2 - hint.get_width() // 2, 556))

    def draw_end(self, game):
        mask = pygame.Surface((W, H), pygame.SRCALPHA)
        mask.fill((4, 6, 12, 236))
        self.surface.blit(mask, (0, 0))
        panel = pygame.Rect(60, 150, W - 120, 400)
        sheet = pygame.Surface((panel.w, panel.h), pygame.SRCALPHA)
        sheet.fill((16, 20, 32, 238))
        self.surface.blit(sheet, panel.topleft)
        pygame.draw.rect(self.surface, (64, 74, 96), panel, 2, border_radius=10)
        title = "LEVEL CLEAR" if game.won else "GAME OVER"
        colour = GOOD if game.won else BAD
        img = self.title.render(title, True, colour)
        self.surface.blit(img, (W // 2 - img.get_width() // 2, panel.y + 30))
        grade = "S" if game.won and game.lives == 3 else ("A" if game.won else "D")
        pygame.draw.circle(self.surface, (52, 46, 34), (panel.centerx, panel.y + 128), 28)
        pygame.draw.circle(self.surface, (120, 100, 66), (panel.centerx, panel.y + 128), 28, 2)
        g = self.title.render(grade, True, WARM)
        self.surface.blit(g, (panel.centerx - g.get_width() // 2, panel.y + 108))
        rows = [("coins", "%d" % game.collected),
                ("stomps", "%d" % game.stomp_points),
                ("best combo", "x%d" % game.combo_best),
                ("time left", "%.1fs" % game.time_left)]
        for i, (k, v) in enumerate(rows):
            label = self.body.render(k, True, (196, 206, 224))
            value = self.body.render(v, True, TEXT)
            y = panel.y + 176 + i * 26
            self.surface.blit(label, (panel.x + 60, y))
            self.surface.blit(value, (panel.right - 60 - value.get_width(), y))
        pygame.draw.line(self.surface, (64, 74, 96), (panel.x + 60, panel.y + 286),
                         (panel.right - 60, panel.y + 286), 1)
        score_label = self.body.render("score", True, DIM)
        score = self.title.render("%d" % game.score, True, WARM)
        self.surface.blit(score_label, (panel.x + 60, panel.y + 302))
        self.surface.blit(score, (panel.right - 60 - score.get_width(), panel.y + 294))
        again = self.body.render("press R to run again", True, DIM)
        self.surface.blit(again, (W // 2 - again.get_width() // 2, panel.bottom - 32))

    def draw_pause(self):
        mask = pygame.Surface((W, H), pygame.SRCALPHA)
        mask.fill((6, 8, 16, 190))
        self.surface.blit(mask, (0, 0))
        img = self.big.render("PAUSED", True, TEXT)
        self.surface.blit(img, (W // 2 - img.get_width() // 2, 300))
        hint = self.body.render("press P to resume  ·  R to restart", True, DIM)
        self.surface.blit(hint, (W // 2 - hint.get_width() // 2, 360))

    # ---- one frame ----
    def draw(self, game, started=True, paused=False, dt=1.0 / 60.0):
        th = theme(game)
        cam = camera_x(game)
        self.draw_sky(th, cam, game.floor_index)
        self.draw_clouds(th, cam, game.floor_index, game.time)
        self.draw_hills(th, cam, game.floor_index)
        ox, oy = 0, 0
        if self.shake > 0:
            ox = int(random.uniform(-self.shake, self.shake))
            oy = int(random.uniform(-self.shake, self.shake) * 0.6)
        self.draw_pits(game, cam - ox, th)
        self.draw_platforms(game, cam - ox, th, game.time)
        self.draw_objects(game, cam - ox, th, game.time)
        self.draw_goal(game, cam - ox, th, game.time)
        for e in game.enemies:
            self.draw_enemy(game, e, cam - ox, th, game.time)
        self.draw_lasers(game, cam - ox)
        self.draw_player(game, cam - ox, game.time)
        for p in self.particles:
            alpha = max(0, min(255, int(255 * p["life"] / p["max"])))
            s = pygame.Surface((p["size"] * 2, p["size"] * 2), pygame.SRCALPHA)
            pygame.draw.circle(s, (*p["color"], alpha), (p["size"], p["size"]), p["size"])
            self.surface.blit(s, (p["x"] - p["size"] - ox, p["y"] - p["size"] - oy))
        if self.flash > 0:
            cover = pygame.Surface((W, H), pygame.SRCALPHA)
            cover.fill((255, 80, 80, int(90 * self.flash)))
            self.surface.blit(cover, (0, 0))
        # vignette
        vig = pygame.Surface((W, H), pygame.SRCALPHA)
        for i in range(6):
            pygame.draw.rect(vig, (0, 0, 0, 8), (i * 5, i * 5, W - i * 10, H - i * 10), 8)
        self.surface.blit(vig, (0, 0))

        if started:
            self.draw_hud(game, game.time)
            self.draw_intro(game)
        if not started:
            self.draw_start(pygame.time.get_ticks() / 1000.0)
        elif paused:
            self.draw_pause()
        if game.over:
            self.draw_end(game)


def load_fonts():
    return True


async def main():
    pygame.init()
    pygame.display.set_mode((W, H))
    pygame.display.set_caption("Nine Floors")
    screen = pygame.display.get_surface()
    clock = pygame.time.Clock()
    renderer = Renderer(screen)
    game = Game(CFG)
    started = False
    paused = False
    accumulator = 0.0
    running = True
    while running:
        dt = clock.tick(120) / 1000.0
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            elif event.type == pygame.KEYDOWN:
                if not started and event.key != pygame.K_ESCAPE:
                    started = True
                if event.key in (pygame.K_LEFT, pygame.K_a):
                    game.set_input(True, game.right)
                elif event.key in (pygame.K_RIGHT, pygame.K_d):
                    game.set_input(game.left, True)
                elif event.key in (pygame.K_SPACE, pygame.K_UP, pygame.K_w):
                    if started and not paused:
                        game.jump()
                if event.key == pygame.K_p and started and not game.over:
                    paused = not paused
                elif event.key == pygame.K_r and game.over:
                    game.reset()
                    renderer.intro = 0.0
                elif event.key == pygame.K_ESCAPE:
                    running = False
            elif event.type == pygame.KEYUP:
                if event.key in (pygame.K_LEFT, pygame.K_a):
                    game.set_input(False, game.right)
                elif event.key in (pygame.K_RIGHT, pygame.K_d):
                    game.set_input(game.left, False)
                elif event.key in (pygame.K_SPACE, pygame.K_UP, pygame.K_w):
                    game.set_jump_held(False)
            elif event.type == pygame.WINDOWFOCUSLOST:
                game.set_input(False, False)

        if started and not paused and not game.over:
            accumulator += dt
            accumulator = min(accumulator, 0.2)
            while accumulator >= DT and not game.over:
                game.set_jump_held(pygame.key.get_pressed()[pygame.K_SPACE]
                                   or pygame.key.get_pressed()[pygame.K_UP]
                                   or pygame.key.get_pressed()[pygame.K_w])
                game.step()
                accumulator -= DT
            renderer.feed(game, dt)
        else:
            accumulator = 0.0
            renderer.feed(game, dt)

        renderer.draw(game, started=started, paused=paused, dt=dt)
        pygame.display.flip()
        await asyncio.sleep(0)
    pygame.quit()


if __name__ == "__main__":
    asyncio.run(main())
